"""Auditar un caso ficticio con el scorecard local generado por ICFRM."""

import json
import pickle
from hashlib import sha256
from pathlib import Path

import pandas as pd

from credit_risk.features import CAMPOS
from credit_risk.target import etiquetar
from data.ingestion import abrir_csv_verificado
from governance.explainability import explicar_scorecard


def main():
    root = Path(__file__).resolve().parents[1]
    docs = root / "docs/data_dictionary"
    ruta = root / "outputs/metrics/scorecard_v1/scorecard.pkl"
    # Artefacto propio generado por scripts/run_credit_pipeline.py.
    contenido = ruta.read_bytes()
    paquete = pickle.loads(contenido)
    manifiesto = json.loads((docs / "003-muestra-lendingclub-2010-2012.json").read_bytes())
    if (paquete["version"] != 1 or list(paquete["campos"]) != list(CAMPOS)
            or paquete["sha256_muestra"] != manifiesto["sha256_muestra"]):
        raise ValueError("El paquete difiere de la versión, campos o muestra esperados.")
    partes = []
    with abrir_csv_verificado(docs / "002-fuente-lendingclub-accepted.json") as archivo:
        for lote in pd.read_csv(archivo, usecols=["id", "issue_d", "loan_status", *CAMPOS],
                                dtype={"id": "string"}, chunksize=100_000):
            fechas = pd.to_datetime(lote["issue_d"], format="%b-%Y", errors="coerce")
            cohorte = lote.loc[fechas.dt.year.eq(2010)]
            if cohorte.empty:
                continue
            etiquetas, revisar = etiquetar(cohorte["loan_status"])
            if revisar.any() or etiquetas.isna().any():
                raise ValueError("Revisá los desenlaces de la cohorte de desarrollo 2010.")
            partes.append(cohorte.set_index(cohorte["id"].str.strip())[CAMPOS])
    if not partes:
        raise ValueError("La fuente no contiene la referencia 2010.")
    referencia = pd.concat(partes)
    caso = pd.DataFrame([dict(annual_inc=60000, dti=15, delinq_2yrs=0, fico_range_low=700,
                              loan_amnt=10000, emp_length="5 years", home_ownership="RENT",
                              term="36 months")])
    evidencia = explicar_scorecard(
        paquete["artefacto"], caso, referencia,
        version_modelo=f"scorecard_v1:sha256:{sha256(contenido).hexdigest()}",
        version_referencia="desarrollo-2010-con-desenlace-v1",
    )
    evidencia.update(caso="ficticio-001", entradas_sinteticas=caso.iloc[0].to_dict(),
                     evento="castigo durante la vida observada", sha256_muestra=paquete["sha256_muestra"])
    print(json.dumps(evidencia, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
