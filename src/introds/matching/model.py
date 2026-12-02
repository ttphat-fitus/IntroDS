"""Rankers compared on the validation papers: title baseline, logistic regression, LambdaMART.
`fit(frame, y, copies)`: `copies` repeats each row's query (manual queries count more)."""

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


class Baseline:
    """Title similarity only, nothing learned."""

    name = "title-baseline"
    features = ("title_jaccard", "title_ratio")

    def fit(self, frame, y, copies):
        return self

    def score(self, frame):
        return frame["title_jaccard"].to_numpy() + frame["title_ratio"].to_numpy() / 1000


class RuleRanker:
    """The automatic labeling rules as a ranker: identifier, then exact title, then title similarity."""

    name = "rule-ranker"
    features = ("id_match", "title_ratio", "title_jaccard")

    def fit(self, frame, y, copies):
        return self

    def score(self, frame):
        return (
            frame["id_match"].to_numpy() * 1e4
            + (frame["title_ratio"].to_numpy() >= 100) * 1e3
            + frame["title_ratio"].to_numpy()
            + frame["title_jaccard"].to_numpy()
        )


class AuthorsYear:
    """Author overlap, first author and year only: what the hardest experiment can still use."""

    name = "authors-year-baseline"
    features = ("author_overlap", "first_author", "year_diff")

    def fit(self, frame, y, copies):
        return self

    def score(self, frame):
        year = frame["year_diff"].fillna(10).to_numpy()
        return (
            frame["author_overlap"].fillna(0).to_numpy()
            + frame["first_author"].fillna(0).to_numpy() * 0.1
            - year * 0.001
        )


BASELINES = (Baseline, RuleRanker, AuthorsYear)


class LogReg:
    name = "logistic-regression"

    def __init__(self, features):
        self.features = features
        self.model = make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
            StandardScaler(),
            LogisticRegression(max_iter=2000, class_weight="balanced"),
        )

    def fit(self, frame, y, copies):
        self.model.fit(frame[self.features], y, logisticregression__sample_weight=copies)
        return self

    def score(self, frame):
        return self.model.decision_function(frame[self.features])


class LambdaMART:
    name = "lambdamart"

    def __init__(self, features, num_leaves=15, n_estimators=300, seed=15):
        self.features = features
        self.params = {"num_leaves": num_leaves, "n_estimators": n_estimators}
        self.model = lgb.LGBMRanker(
            objective="lambdarank",
            num_leaves=num_leaves,
            n_estimators=n_estimators,
            learning_rate=0.05,
            min_child_samples=20,
            subsample=0.8,
            subsample_freq=1,
            colsample_bytree=0.8,
            random_state=seed,
            verbose=-1,
            n_jobs=2,
        )

    def fit(self, frame, y, copies):
        f = frame.assign(_y=y, _c=np.asarray(copies, dtype=int))
        parts = [  # each copy becomes its own query
            f[f._c > k].assign(citation_key=lambda p, k=k: p.citation_key + f"#{k}")
            for k in range(int(f._c.max()))
        ]
        f = pd.concat(parts, ignore_index=True)
        f = f.sort_values(["arxiv_id", "citation_key", "ref_arxiv_id"], kind="stable")
        groups = f.groupby(["arxiv_id", "citation_key"], sort=False).size().to_numpy()
        self.model.fit(f[self.features], f["_y"], group=groups)
        return self

    def score(self, frame):
        return self.model.predict(frame[self.features])
