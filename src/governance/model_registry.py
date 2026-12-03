"""Registro local reproducible de la decisión retrospectiva ICFRM 004."""

import csv
import json
import math
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

GOV = Path("outputs/metrics/governance_v1")
SCORE = Path("outputs/metrics/scorecard_v1/scorecard.pkl")
XGB = Path("outputs/metrics/xgboost_v1")
MUESTRA = Path("docs/data_dictionary/003-muestra-lendingclub-2010-2012.json")
DECISION = Path("docs/decisions/004-scorecard-y-xgboost.md")
SHA_DECISION = "c658097498d4e80e0de0bc3c3353e73af447609bfcc59be11786825126e4b0b0"


def escribir_atomico(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=ruta.parent, delete=False) as temp:
        temporal = Path(temp.name)
        try:
            temp.write(contenido)
        except BaseException:
            temp.close()
            temporal.unlink(missing_ok=True)
            raise
    try:
        temporal.replace(ruta)
    finally:
        temporal.unlink(missing_ok=True)


def construir_registro(raiz, explicacion):
    """Vincula archivos locales y comprueba identidades antes de registrar la decisión."""
    huellas = {}

    def leer(ruta):
        datos = (raiz / ruta).read_bytes()
        huellas[ruta.as_posix()] = sha256(datos).hexdigest()
        return datos

    leer(SCORE)
    modelo = huellas[SCORE.as_posix()]
    muestra = json.loads(leer(MUESTRA))["sha256_muestra"]
    equidad = json.loads(leer(GOV / "fairness_2012.json"))
    deriva = json.loads(leer(GOV / "drift_2011_2012.json"))
    ejecucion = json.loads(leer(XGB / "ejecucion.json"))
    if (raiz / DECISION).is_file():
        leer(DECISION)
    if not (SHA_DECISION == muestra == equidad["sha256_muestra"] == deriva["muestra_sha256"]
            == ejecucion["sha256_muestra"] == explicacion["sha256_muestra"]):
        raise ValueError("Las muestras difieren de la decisión 004.")
    if not (equidad["modelo_sha256"] == deriva["modelo_sha256"] == modelo
            and explicacion["modelo"] == f"scorecard_v1:sha256:{modelo}"):
        raise ValueError("La versión local del scorecard difiere de la evidencia.")
    if equidad["fuente_sha256"] != deriva["fuente_sha256"]:
        raise ValueError("Los informes usan fuentes diferentes.")
    if not math.isclose(explicacion["probabilidad_scorecard"], explicacion["probabilidad_reconstruida"],
                        rel_tol=0, abs_tol=1e-12):
        raise ValueError("La explicación no reconstruye la predicción.")
    periodos = deriva["periodos"]
    n = equidad["con_desenlace"]
    if (equidad["cohorte"] != 2012 or deriva["referencia"] != 2010
            or n != sum(g["n"] for g in equidad["grupos_evaluados"].values())
            or n != periodos["2012"]["desempeno_periodo"]["con_desenlace"]
            or explicacion["filas_referencia"] != periodos["2012"]["desempeno_referencia"]["n"]):
        raise ValueError("Las poblaciones de los controles no concilian.")

    filas = csv.DictReader(leer(XGB / "metricas.csv").decode("utf-8-sig").splitlines())
    validacion = {}
    for fila in filas:
        nombre = fila["modelo"]
        if fila["anio"] != "2012" or nombre not in ("scorecard", "xgboost"):
            continue
        if nombre in validacion or int(fila["prestamos"]) != n:
            raise ValueError("Comparación 2012 duplicada o universo incompatible.")
        valores = {k: float(fila[k]) for k in ("auc", "brier", "log_loss")}
        if not all(math.isfinite(v) for v in valores.values()):
            raise ValueError("Métrica de validación no finita.")
        validacion[nombre] = valores
    if set(validacion) != {"scorecard", "xgboost"}:
        raise ValueError("Falta una evaluación 2012 en metricas.csv.")
    brier = periodos["2012"]["desempeno_periodo"]["metricas"]["brier"]
    if not math.isclose(validacion["scorecard"]["brier"], brier, rel_tol=0, abs_tol=1e-8):
        raise ValueError("El Brier del scorecard difiere entre comparación y monitoreo.")

    return dict(
        esquema="registro-modelos-v1", decision="004", fecha_decision="2026-11-30",
        responsable_funcional_propuesto="Validación de modelos",
        alcance="Referencia del proyecto para préstamos originados. Evaluación retrospectiva.",
        evento="Castigo durante la vida observada", muestra_sha256=muestra,
        modelos={
            "scorecard": dict(version="scorecard_v1", rol="referencia interpretable",
                             artefacto=SCORE.as_posix()),
            "xgboost": dict(version="xgboost_v1", rol="challenger",
                            evidencia=(XGB / "ejecucion.json").as_posix(), ejecucion=ejecucion),
        },
        validacion_2012=validacion, prestamos_2012=n,
        decision_de_seguimiento="Revisar alertas por banda y calibración por plazo.",
        criterio_revision="Evaluar ambos modelos en las mismas operaciones de una cohorte "
                          "independiente predefinida; revisar cobertura, calibración y costos.",
        criterio_revocacion_propuesto="Suspender el uso de la versión como referencia si se "
                                      "confirma una falla de integridad o de reproducción de sus "
                                      "predicciones. Requerir revisión documentada para reactivarla.",
        huellas=huellas, explicacion=explicacion,
        alertas_por_periodo={a: len(v["alertas"]) for a, v in periodos.items()},
    )
