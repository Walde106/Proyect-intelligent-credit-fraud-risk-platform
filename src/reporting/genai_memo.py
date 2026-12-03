"""Borrador local reproducible para revisión humana del comité de riesgo."""

import json
import math
from hashlib import sha256

from governance.model_registry import GOV, escribir_atomico

VERSION = "memo-gobernanza-v1"


def cargar_evidencia(raiz):
    carpeta = raiz / GOV
    raw = (carpeta / "model_registry.json").read_bytes()
    key = sha256(raw).hexdigest()
    if (carpeta / "registros" / f"{key}.json").read_bytes() != raw:
        raise ValueError("El registro difiere de su copia histórica.")
    reg = json.loads(raw)
    if reg["esquema"] != "registro-modelos-v1":
        raise ValueError("Esquema de registro desconocido.")
    informes = []
    for nombre in ("fairness_2012.json", "drift_2011_2012.json"):
        ruta = GOV / nombre
        contenido = (raiz / ruta).read_bytes()
        if sha256(contenido).hexdigest() != reg["huellas"][ruta.as_posix()]:
            raise ValueError(f"Huella distinta de la registrada para {nombre}.")
        informes.append(json.loads(contenido))
    return key, reg, *informes


def numero(valor, decimales=2):
    if not math.isfinite(valor):
        raise ValueError("La cifra debe ser finita.")
    return f"{valor:.{decimales}f}".replace(".", ",")


def redactar(key, reg, equidad, deriva):
    grupos = equidad["grupos_evaluados"]
    n = reg["prestamos_2012"]
    if sum(g["n"] for g in grupos.values()) != n or equidad["con_desenlace"] != n:
        raise ValueError("Los denominadores de 2012 no concilian.")
    alertas = {a: len(r["alertas"]) for a, r in deriva["periodos"].items()}
    if alertas != reg["alertas_por_periodo"]:
        raise ValueError("El recuento de alertas difiere del registro.")
    validacion = reg["validacion_2012"]
    brier = deriva["periodos"]["2012"]["desempeno_periodo"]["metricas"]["brier"]
    if not math.isclose(brier, validacion["scorecard"]["brier"], abs_tol=1e-8, rel_tol=0):
        raise ValueError("El Brier de las dos fuentes difiere.")
    cantidad = f"{n:,}".replace(",", ".")
    lineas = [
        "# Memo al Comité de Riesgo de Crédito", "",
        "**Borrador para revisión humana**", "",
        f"Decisión {reg['decision']} del {reg['fecha_decision']}. "
        f"Evaluación retrospectiva sobre {cantidad} préstamos originados en 2012.",
        "", "## Decisión y validación", "",
        f"El scorecard WoE se mantiene como {reg['modelos']['scorecard']['rol']} y "
        f"XGBoost como {reg['modelos']['xgboost']['rol']}. "
        "El evento es el castigo durante la vida observada. La cohorte de 2012 ya fue consultada.",
        "", "| Modelo | AUC | Brier | Log loss |", "|---|---:|---:|---:|",
    ]
    for modelo in ("scorecard", "xgboost"):
        valores = [numero(validacion[modelo][k], 6) for k in ("auc", "brier", "log_loss")]
        lineas.append("| " + " | ".join([modelo, *valores]) + " |")
    lineas += ["", "## Calibración del scorecard por plazo", "",
               "| Plazo | Préstamos | Estimado | Observado | Brecha (pp) | IC 95 % de la brecha (pp) |",
               "|---|---:|---:|---:|---:|---:|"]
    for grupo, detalle in sorted(grupos.items()):
        m = detalle["metricas"]
        p, y, gap = (m[k]["estimacion"] for k in ("prob_media", "tasa_castigo", "brecha_calibracion"))
        if not math.isclose(p - y, gap, abs_tol=1e-10, rel_tol=0):
            raise ValueError(f"La brecha estimada menos observada no concilia para {grupo}.")
        ic = m["brecha_calibracion"]["ic95"]
        intervalo = "Sin intervalo" if ic is None else " a ".join(numero(v*100) for v in ic)
        lineas.append(f"| {grupo} | {detalle['n']} | {numero(p*100)} % | {numero(y*100)} % "
                      f"| {numero(gap*100)} | {intervalo} |")
    lineas += ["", "Una brecha negativa indica subestimación. Los intervalos se obtuvieron "
               "remuestreando meses de fondeo, con el modelo fijo.", "",
               "## Monitoreo y decisión de seguimiento", "",
               f"Contra la referencia de 2010 se registraron {alertas['2011']} alertas en 2011 "
               f"y {alertas['2012']} en 2012.", ""]
    for a in deriva["periodos"]["2012"]["alertas"]:
        lineas.append(f"- {a['tipo']} · {a['campo']}. Valor {numero(a['valor'], 4)} "
                      f"con límite {numero(a['limite'], 4)}. {a['decision']}")
    lineas += ["", reg["criterio_revision"], "", "## Trazabilidad y revisión", "",
               f"Versión del generador: `{VERSION}`. Registro: `{key}`.",
               "Fuentes locales en `outputs/metrics/governance_v1/`: "
               "`model_registry.json` (decisión y comparación), `fairness_2012.json` (plazos) "
               "y `drift_2011_2012.json` (monitoreo).",
               "", "Revisión pendiente. Registrar responsable, fecha y decisión en la copia "
               "revisada antes de circularla.", ""]
    return "\n".join(lineas)


def generar(raiz):
    evidencia = cargar_evidencia(raiz)
    ruta = raiz / "outputs/reports" / f"{VERSION}_{evidencia[0]}.md"
    contenido = redactar(*evidencia).encode("utf-8")
    escribir_atomico(ruta, contenido)
    return ruta
