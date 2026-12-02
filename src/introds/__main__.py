"""CLI: python -m introds <command>. Every command can resume after an interruption."""

import argparse
import json
import threading
import time
from pathlib import Path

from . import (
    backup,
    config,
    db,
    discover,
    export,
    extras,
    label,
    parser,
    parsestats,
    publish,
    ranges,
    refs,
    s3bulk,
    sources,
    stats,
)
from .metrics import RunMetrics

MEMBERS = [a[0] for a in ranges.ASSIGNMENTS]


def _run_config(args):
    keys = ("member", "keep_bbl", "limit", "retry_not_found", "backup_dir", "s3")
    return {k: getattr(args, k, None) for k in keys} | {"s2_api_key": bool(config.S2_API_KEY)}


def _metrics(args):
    # A dedicated connection: metrics writes never share a transaction with crawl writes
    return RunMetrics(
        db.connect(config.DB_PATH),
        args.command,
        member=args.member,
        data_dir=config.DATA_DIR,
        config=_run_config(args),
    )


def cmd_init_db(args):
    db.connect(config.DB_PATH).close()
    print(f"Schema created at {config.DB_PATH}")


def cmd_spans(args):
    for span in ranges.spans(args.member):
        last = f"{span.last:05d}" if span.last is not None else "end of month"
        print(f"{span.member}  {span.yymm}  {span.first:05d} -> {last}")


def cmd_discover(args):
    conn = db.connect(config.DB_PATH)
    with _metrics(args) as rm:
        discover.run(conn, rm, args.member, limit=args.limit)
    _print_progress(conn, args.member)


def cmd_fetch_src(args):
    conn = db.connect(config.DB_PATH)
    with _metrics(args) as rm:
        sources.run(conn, rm, args.member, keep_bbl=args.keep_bbl)
    _print_progress(conn, args.member)


def cmd_fetch_s3(args):
    conn = db.connect(config.DB_PATH)
    with _metrics(args) as rm:
        s3bulk.run(conn, rm, args.member, keep_bbl=args.keep_bbl)
    _print_progress(conn, args.member)


def cmd_fetch_bbl(args):
    conn = db.connect(config.DB_PATH)
    print(f"{len(extras.pending_bbl(conn, args.member))} versions to fetch .bbl for", flush=True)
    with _metrics(args) as rm:
        extras.run_bbl(conn, rm, args.member, backup_dir=args.backup_dir)
    rows = conn.execute("SELECT status, COUNT(*) FROM extra_fetch GROUP BY 1").fetchall()
    print("bbl fetch:", dict(rows), flush=True)


def cmd_parse(args):
    conn = db.connect(config.DB_PATH)
    with _metrics(args) as rm:
        parser.run(conn, rm, args.member, workers=args.workers, force=args.force, limit=args.limit)
    rows = conn.execute("SELECT status, COUNT(*) FROM parse_versions GROUP BY 1").fetchall()
    print("parsed versions:", dict(rows), flush=True)


def cmd_verify_s3(args):
    conn = db.connect(config.DB_PATH)
    results = s3bulk.verify(conn, args.sample, keep_bbl=args.keep_bbl)
    for arxiv_id, version, outcome in results:
        print(f"{arxiv_id}v{version}: {outcome}")
    print(f"{sum(o == 'match' for *_, o in results)}/{len(results)} match")


def cmd_fetch_refs(args):
    conn = db.connect(config.DB_PATH)
    with _metrics(args) as rm:
        refs.run(conn, rm, args.member, retry_not_found=args.retry_not_found)
    _print_progress(conn, args.member)


def _worker(name, target, errors, *args, **kwargs):
    """Run one crawl stage on its own SQLite connection; remember any crash for the main thread."""
    try:
        target(db.connect(config.DB_PATH), *args, **kwargs)
    except Exception as exc:  # noqa: BLE001 - re-raised by the main thread
        errors[name] = exc


def _sources(conn, rm, args, stop):
    """S3 bulk first (when enabled), then export.arxiv.org for every version still pending."""
    if args.s3:
        s3bulk.run(conn, rm, args.member, keep_bbl=args.keep_bbl, stop=stop)
    sources.run(conn, rm, args.member, args.keep_bbl, stop)


def _backup_loop(stop, dest, every):
    while not stop.wait(every):
        n = backup.backup(config.DB_PATH, dest)
        print(f"[backup] {time.strftime('%H:%M:%S')} +{n} versions -> {dest}", flush=True)


def cmd_crawl(args):
    """discover, then download sources (arXiv) and references (Semantic Scholar) concurrently."""
    conn = db.connect(config.DB_PATH)
    stop, errors = threading.Event(), {}
    with _metrics(args) as rm:
        discover.run(conn, rm, args.member, limit=args.limit)
        _print_progress(conn, args.member)
        workers = [
            threading.Thread(
                target=_worker,
                args=(
                    "src",
                    lambda c: _sources(c, rm, args, stop),
                    errors,
                ),
            ),
            threading.Thread(
                target=_worker,
                args=(
                    "refs",
                    lambda c: refs.run(c, rm, args.member, args.retry_not_found, stop),
                    errors,
                ),
            ),
        ]
        if args.backup_dir:
            workers.append(
                threading.Thread(
                    target=_backup_loop,
                    args=(stop, args.backup_dir, args.backup_every * 60),
                    daemon=True,
                )
            )
        for w in workers:
            w.start()
        try:
            while alive := [w for w in workers[:2] if w.is_alive()]:
                alive[0].join(timeout=args.progress_every * 60)
                _print_progress(conn, args.member)
        except KeyboardInterrupt:
            print("Stopping after the current item...", flush=True)
        stop.set()
        for w in workers[:2]:
            w.join()
    if args.backup_dir:
        backup.backup(config.DB_PATH, args.backup_dir)
    _print_progress(conn, args.member)
    if errors:
        raise SystemExit(f"Crawl stage failed: {errors}")


def cmd_stats(args):
    conn = db.connect(config.DB_PATH)
    if args.milestone == 3:
        from .matching import m3stats

        if not args.labels:
            raise SystemExit("--labels is required with --milestone 3")
        summary = m3stats.write(args.m3, args.labels, args.out, args.src)
        print(json.dumps(summary["labels"] | {"pairs": summary["split"]["pairs"]}, indent=2))
        return
    if args.milestone == 2:
        summary = parsestats.write(conn, args.out, example_id=args.example)
    else:
        summary = stats.write(conn, args.out, member=args.member)
    print(json.dumps(summary, indent=2, default=str))


def cmd_export(args):
    conn = db.connect(config.DB_PATH)
    results = {}
    if args.tables in ("m1", "all"):
        results |= export.run(conn, args.out)
    if args.tables in ("m2", "all"):
        results |= export.run_parsed(parser.parsed_dir(), args.out)
    for table, (rows, shards) in results.items():
        print(f"{table}: {rows} rows in {shards} shard(s)")


def cmd_validate(args):
    from . import validate

    problems = validate.check(args.src, args.member)
    for line in problems:
        print("PROBLEM", line)
    if problems:
        raise SystemExit(f"{len(problems)} problem(s) found")
    print("validate: all checks passed")


def cmd_publish(args):
    from . import validate

    publish.build(args.src, args.member, args.out, args.repo or "<user>/<dataset>")
    problems = validate.check(args.out, args.member)  # the slice that would be uploaded
    if problems:
        raise SystemExit("Not uploaded, fix first:\n  " + "\n  ".join(problems))
    print("validate: all checks passed")
    if args.repo:
        publish.upload(args.out, args.repo, private=not args.public)
        print(f"Uploaded to https://huggingface.co/datasets/{args.repo}")


def cmd_label_prepare(args):
    tasks, new = label.prepare(
        args.src,
        args.member,
        args.out,
        args.papers,
        args.per_paper,
        args.seed,
        args.labels,
        args.include,
    )
    entries = sum(len(p["entries"]) for p in tasks["papers"])
    print(
        f"{len(tasks['papers'])} papers ({len(new)} new: {', '.join(new) or '-'}), {entries} entries"
    )
    print(f"Open {args.out / 'label.html'} in a browser")


def cmd_label_check(args):
    problems, warnings, summary = label.check(args.labels, args.tasks)
    print(json.dumps(summary, indent=2))
    for w in warnings:
        print("warning:", w)
    if problems:
        raise SystemExit("Problems:\n" + "\n".join(problems))
    print("Labels are valid")


def cmd_auto_label(args):
    from .matching import autolabel, split

    report = autolabel.run(
        args.src, args.labels, args.out, args.seed, args.limit or autolabel.PER_MEMBER
    )
    quality = report["manual_pool_quality"]
    print(f"{report['papers']} papers, {report['pairs']} pairs {report['pairs_per_rule']}")
    print(
        f"rules on the manual pool: precision {quality['precision']:.3f}, recall {quality['recall']:.3f}"
    )
    parts = split.run(args.labels, args.out, args.seed)
    print(f"split: {sum(v['partition'] == 'train' for v in parts.values())} training papers")


def cmd_audit_prepare(args):
    from .matching import audit

    report = audit.prepare(args.auto_labels, args.src, args.out, args.auditors, args.seed)
    print(json.dumps(report, indent=2))


def cmd_audit_check(args):
    from .matching import audit

    report = audit.check(args.key, args.auditor_a, args.auditor_b, args.reviewer_type)
    if args.rules:
        audit.integrate(report, args.rules)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


def cmd_train(args):
    from .matching import train

    metrics = train.run(args.src, args.labels, args.out, args.limit)
    for variant, result in metrics["results"].items():
        scores = result["scores"][result["chosen"]["model"]]
        print(variant, result["chosen"], {k: round(v["mrr@5"], 4) for k, v in scores.items()})
    print(
        f"{metrics['timings_s']['total_s']:.0f} s, peak RAM {metrics['peak_rss_bytes'] / 2**30:.2f} GiB"
    )


def cmd_predict(args):
    from .matching import predict

    table = predict.run(args.src, args.labels, args.out)
    print(f"predictions: {table.num_rows:,} rows -> {args.src / 'data' / 'predictions'}")


def cmd_figures(args):
    from .matching import figures

    print("figures:", ", ".join(figures.run(args.labels, args.out)))


def cmd_poster(args):
    from .matching import poster

    if args.check:
        width, height = poster.check(args.check)
        print(
            f"{args.check}: one slide, {width:.1f} x {height:.1f} mm (A2 portrait), text sizes ok"
        )
        return
    if not args.labels:
        raise SystemExit("--labels is required to build the poster")
    target = args.out / "poster.pptx"
    if target.exists() and not args.force:  # the delivered poster may have been edited by hand
        target = args.out / "poster-generated.pptx"
        print(f"poster.pptx exists, writing {target.name} instead (use --force to replace it)")
    print("poster:", poster.run(args.labels, args.out, target))


def cmd_backup(args):
    print(f"{backup.backup(config.DB_PATH, args.dest)} versions added to {args.dest}")


def cmd_restore(args):
    missing = backup.restore(args.src)
    print(f"Restored {args.src} into {config.DATA_DIR} ({missing} versions reset to pending)")


def cmd_merge(args):
    conn = db.connect(config.DB_PATH)
    for path in args.sources:
        db.merge(conn, path)
        print(f"Merged {path}")


def _print_progress(conn, member):
    q = "SELECT t.status, COUNT(*) FROM {} t JOIN papers p USING (arxiv_id) WHERE p.member = ? GROUP BY 1"
    versions = dict(conn.execute(q.format("versions"), (member,)).fetchall())
    s2 = dict(conn.execute(q.format("s2_papers"), (member,)).fetchall())
    print(f"[{time.strftime('%H:%M:%S')}] versions {versions} | s2 {s2}", flush=True)


def main():
    parser = argparse.ArgumentParser(prog="introds")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, func, help_, member=False):
        p = sub.add_parser(name, help=help_)
        if member:
            p.add_argument("--member", required=True, choices=MEMBERS)
        p.set_defaults(func=func)
        return p

    add("init-db", cmd_init_db, "create the SQLite schema")
    p = add("spans", cmd_spans, "print the assigned ID spans")
    p.add_argument("--member", choices=MEMBERS)

    p = add("discover", cmd_discover, "resolve versions + metadata via the arXiv API", True)
    p.add_argument("--limit", type=int, help="max IDs per span (for tests)")
    p = add("fetch-src", cmd_fetch_src, "download sources, keep only .tex/.bib", True)
    p.add_argument("--keep-bbl", action="store_true", help="also keep .bbl files")
    p = add("fetch-s3", cmd_fetch_s3, "fill latest versions from the S3 bulk archive", True)
    p.add_argument("--keep-bbl", action="store_true", help="also keep .bbl files")
    p = add("fetch-bbl", cmd_fetch_bbl, "add .bbl files to crawled versions that lack a .bib")
    p.add_argument("--member", choices=MEMBERS)
    p.add_argument("--backup-dir", type=Path, help="write .bbl tar shards + DB snapshots here")
    p = add("parse", cmd_parse, "Milestone 2: parse, standardize and deduplicate every version")
    p.add_argument("--member", choices=MEMBERS)
    p.add_argument("--workers", type=int, help="processes (default: CPU count)")
    p.add_argument("--force", action="store_true", help="re-parse papers already parsed")
    p.add_argument("--limit", type=int, help="first N papers only (for tests)")
    p = add("verify-s3", cmd_verify_s3, "compare S3-filled versions with export.arxiv.org")
    p.add_argument("--sample", type=int, default=20)
    p.add_argument("--keep-bbl", action="store_true")
    p = add("fetch-refs", cmd_fetch_refs, "fetch references from Semantic Scholar", True)
    p.add_argument("--retry-not-found", action="store_true")

    p = add("crawl", cmd_crawl, "discover + fetch-src + fetch-refs (concurrently)", True)
    p.add_argument("--limit", type=int, help="max IDs per span (for tests)")
    p.add_argument("--keep-bbl", action="store_true", help="also keep .bbl files")
    p.add_argument("--retry-not-found", action="store_true")
    p.add_argument("--s3", action="store_true", help="fill latest versions from S3 bulk first")
    p.add_argument("--backup-dir", type=Path, help="write incremental backups here")
    p.add_argument("--backup-every", type=float, default=20, help="minutes between backups")
    p.add_argument("--progress-every", type=float, default=5, help="minutes between reports")

    p = add("stats", cmd_stats, "write report statistics for the Jupyter Book")
    p.add_argument("--milestone", type=int, choices=[1, 2, 3], default=1)
    p.add_argument("--labels", type=Path, help="milestone 3: folder of labels-<member>.jsonl")
    p.add_argument(
        "--m3", type=Path, default=config.DATA_DIR / "m3", help="milestone 3 work folder"
    )
    p.add_argument("--src", type=Path, default=config.EXPORT_DIR, help="milestone 3: group tables")
    p.add_argument("--example", help="arXiv ID of the example tree shown in the M2 report")
    p.add_argument("--member", choices=MEMBERS)
    p.add_argument("--out", type=Path, default=config.DATA_DIR / "stats")
    p = add("export", cmd_export, "write Parquet tables + per-paper metadata files")
    p.add_argument(
        "--tables",
        choices=["m1", "m2", "all"],
        default="m1",
        help="m1: papers/references, m2: elements/hierarchy/bibtex",
    )
    p.add_argument("--out", type=Path, default=config.EXPORT_DIR)
    p = add(
        "publish",
        cmd_publish,
        "slice the final tables to one member's range, optionally upload",
        True,
    )
    p.add_argument("--src", type=Path, required=True, help="folder with data/<table>/*.parquet")
    p.add_argument("--out", type=Path, required=True, help="folder for the sliced dataset")
    p.add_argument("--repo", help="Hugging Face dataset to upload to, e.g. <user>/introds-m5")
    p.add_argument("--public", action="store_true", help="make the dataset repository public")
    p = add("label-prepare", cmd_label_prepare, "pick papers and build the labelling page", True)
    p.add_argument("--src", type=Path, required=True, help="folder with data/<table>/*.parquet")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--papers", type=int, default=10, help="papers to draw (likely to hold 20 pairs)"
    )
    p.add_argument(
        "--labels", type=Path, help="earlier labels file: its papers and answers are kept"
    )
    p.add_argument("--include", nargs="*", default=[], help="extra papers to label first")
    p.add_argument("--per-paper", type=int, help="offer only N entries per paper (default: all)")
    p.add_argument("--seed", type=int, default=15)
    p = add("label-check", cmd_label_check, "validate a labels file")
    p.add_argument("labels", type=Path)
    p.add_argument("--tasks", type=Path, required=True, help="tasks.json from label-prepare")
    p = add("validate", cmd_validate, "check the final tables (schema, keys, ID range)")
    p.add_argument("--src", type=Path, required=True, help="folder with data/<table>/*.parquet")
    p.add_argument("--member", help="also check that every arxiv_id is in this member's range")
    p = add("audit-prepare", cmd_audit_prepare, "draw a blinded audit sample and pages")
    p.add_argument("--src", type=Path, required=True, help="group tables with data/<table>/")
    p.add_argument("--auto-labels", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--auditors", nargs=2, required=True, metavar=("A", "B"))
    p.add_argument("--seed", type=int, default=15)
    p = add("audit-check", cmd_audit_check, "compute precision and inter-auditor agreement")
    p.add_argument("key", type=Path, help="audit-key.json kept by the lead")
    p.add_argument("auditor_a", type=Path)
    p.add_argument("auditor_b", type=Path)
    p.add_argument(
        "--reviewer-type",
        choices=["member", "ai"],
        required=True,
        help="who gave the verdicts; an AI audit is reported as provisional",
    )
    p.add_argument("--out", type=Path, help="save the JSON report")
    p.add_argument("--rules", type=Path, help="merge the result into rules.json")
    for name, func, help_ in (
        (
            "auto-label",
            cmd_auto_label,
            "Milestone 3: automatic labels and the train/valid/test split",
        ),
        ("train", cmd_train, "Milestone 3: features, model selection, MRR@5, experiments"),
        ("predict", cmd_predict, "Milestone 3: write the predictions table into --src"),
        ("figures", cmd_figures, "Milestone 3: figures and result table for the poster"),
        (
            "poster",
            cmd_poster,
            "Milestone 3: the A2 portrait poster (.pptx); --check FILE verifies a file",
        ),
    ):
        p = add(name, func, help_)
        p.add_argument(
            "--src", type=Path, default=config.EXPORT_DIR, help="folder with data/<table>/"
        )
        p.add_argument(
            "--labels",
            type=Path,
            required=name != "poster",
            help="folder of labels-<member>.jsonl",
        )
        p.add_argument("--out", type=Path, default=config.DATA_DIR / "m3", help="work folder")
        p.add_argument("--seed", type=int, default=15)
        if name in ("auto-label", "train"):
            p.add_argument(
                "--limit",
                type=int,
                help="quick check: papers per member (auto-label) or partition (train)",
            )
        if name == "poster":
            p.add_argument("--check", type=Path, help="verify this .pptx and stop")
            p.add_argument("--force", action="store_true", help="replace an existing poster.pptx")
    p = add("backup", cmd_backup, "write an incremental backup")
    p.add_argument("dest", type=Path)
    p = add("restore", cmd_restore, "rebuild the data directory from a backup")
    p.add_argument("src", type=Path)
    p = add("merge", cmd_merge, "merge other members' databases into this one")
    p.add_argument("sources", type=Path, nargs="+")

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
