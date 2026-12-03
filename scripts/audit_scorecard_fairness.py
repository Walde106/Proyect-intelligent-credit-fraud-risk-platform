"""Auditoría retrospectiva por plazo contractual del scorecard local."""

import json
import pickle
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from credit_risk.features import CAMPOS
from credit_risk.pd_model import predecir
from credit_risk.target import etiquetar
from data.ingestion import abrir_csv_verificado
from governance.fairness import auditar_grupos


def main():
    root = Path(__file__).resolve().parents[1]
    docs = root / "docs/data_dictionary"
    fuente = docs / "002-fuente-lendingclub-accepted.json"
    manifiesto = json.loads((docs / "003-muestra-lendingclub-2010-2012.json").read_bytes())
    contenido = (root / "outputs/metrics/scorecard_v1/scorecard.pkl").read_bytes()
    paquete = pickle.loads(contenido)
    if (paquete["version"] != 1 or list(paquete["campos"]) != list(CAMPOS)
            or paquete["sha256_muestra"] != manifiesto["sha256_muestra"]):
        raise ValueError("Revisá la versión, la muestra y los predictores del scorecard.")
    partes = []
    total = 0
    with abrir_csv_verificado(fuente) as archivo:
        for lote in pd.read_csv(archivo, usecols=["id", "issue_d", "loan_status", *CAMPOS],
                                dtype={"id": "string"}, chunksize=100_000):
            fecha = pd.to_datetime(lote["issue_d"], format="%b-%Y", errors="coerce")
            cohorte = lote.loc[fecha.dt.year.eq(2012)]
            total += len(cohorte)
            y, revisar = etiquetar(cohorte["loan_status"])
            if revisar.any():
                raise ValueError("Hay estados sin clasificar en la cohorte 2012.")
            filas = cohorte.loc[y.notna()]
            if filas.empty:
                continue
            ids = filas["id"].str.strip()
            if ids.isna().any() or ids.eq("").any():
                raise ValueError("Hay identificadores ausentes.")
            partes.append(pd.DataFrame(dict(
                grupo=filas["term"], mes=fecha.loc[filas.index].dt.strftime("%Y-%m"),
                p=predecir(paquete["artefacto"], filas[CAMPOS]), y=y.loc[filas.index],
            )).set_axis(ids))
    if not partes:
        raise ValueError("La fuente no contiene casos evaluables en 2012.")
    evaluados = pd.concat(partes)
    grupos = auditar_grupos(evaluados, umbral=0.15, semilla=42)
    informe = dict(
        metodo="auditoria-por-plazo-v1", cohorte=2012, origen="LendingClub; préstamos originados",
        evento="castigo durante la vida observada", regla="selección simulada si p < 0.15",
        umbral_ilustrativo=0.15, uso="evaluación retrospectiva; cohorte previamente consultada",
        grupos="plazo contractual, incluidos faltantes", atributos_protegidos="sin evaluar",
        intervalos="Percentiles 2.5 y 97.5 de 2000 remuestreos por mes (semilla 42), modelo fijo. "
                   "Sin intervalo si denominador < 30 o menos de 6 meses con soporte. "
                   "Pocos meses: incertidumbre aproximada.",
        modelo_sha256=sha256(contenido).hexdigest(), sha256_muestra=paquete["sha256_muestra"],
        fuente_sha256=json.loads(fuente.read_bytes())["archivo"]["sha256"],
        filas_cohorte=total, con_desenlace=len(evaluados), sin_desenlace=total-len(evaluados),
        grupos_evaluados=grupos,
    )
    ruta = root / "outputs/metrics/governance_v1/fairness_2012.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=ruta.parent, delete=False) as tmp:
        json.dump(informe, tmp, ensure_ascii=False, indent=2, allow_nan=False)
    Path(tmp.name).replace(ruta)
    print(f"Cohorte 2012 | {len(evaluados)} de {total} préstamos con desenlace")
    print("Plazo | N | Selección | FPR | FNR | Brecha (estimada menos observada)")
    for nombre, grupo in grupos.items():
        valores = [grupo["metricas"][m]["estimacion"]
                   for m in ("seleccion", "fpr", "fnr", "brecha_calibracion")]
        print(nombre, grupo["n"], *["s/d" if v is None else f"{v:.2%}" for v in valores], sep=" | ")
    print(f"Informe con denominadores e intervalos: {ruta}")


if __name__ == "__main__":
    main()
