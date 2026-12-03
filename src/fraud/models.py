"""Modelos para la comparación temporal de fraude ULB."""

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def build_logistic_baseline() -> Pipeline:
    """Referencia sin remuestreo y con igual peso por observación."""
    return Pipeline([
        ("scale", StandardScaler()),
        ("logit", LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000)),
    ])
