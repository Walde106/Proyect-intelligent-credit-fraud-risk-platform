import numpy as np
from sklearn.metrics import (average_precision_score, brier_score_loss, log_loss,
                             roc_auc_score, roc_curve)


def metricas(y, p):
    auc = roc_auc_score(y, p)
    fpr, tpr, _ = roc_curve(y, p)
    return dict(auc=auc, gini=2*auc-1, ks=max(tpr-fpr), ap=average_precision_score(y, p),
                brier=brier_score_loss(y, p), log_loss=log_loss(y, p),
                prestamos=len(y), castigos=int(y.sum()), observado=y.mean(), estimado=np.mean(p))


def ic_auc_por_mes(y, p, meses):
    rng = np.random.default_rng(42)
    bloques = [np.flatnonzero(meses == mes) for mes in np.unique(meses)]
    aucs = []
    for _ in range(200):
        filas = np.concatenate([bloques[i] for i in rng.integers(len(bloques), size=len(bloques))])
        if np.unique(y[filas]).size == 2:
            aucs.append(roc_auc_score(y[filas], p[filas]))
    return np.quantile(aucs, [.025, .975])
