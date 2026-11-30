from sklearn.linear_model import LogisticRegression

from credit_risk.woe import ajustar_woe, transformar


def ajustar(x, y, bandas=5):
    reglas = ajustar_woe(x, y, bandas)
    modelo = LogisticRegression(C=1, solver="lbfgs", max_iter=2000)
    modelo.fit(transformar(x, reglas), y.astype(int))
    return reglas, modelo


def predecir(artefacto, x):
    reglas, modelo = artefacto
    return modelo.predict_proba(transformar(x, reglas))[:, 1]
