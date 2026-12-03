"""Ejecutar desde el repositorio ICFRM con su artefacto y su fuente verificada."""

import json
import pickle
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from credit_risk.features import CAMPOS
from data.ingestion import abrir_csv_verificado
from governance.drift import LIMITES, RESPUESTAS, monitorear


def main():
    root = Path(__file__).resolve().parents[1]
    docs = root / "docs/data_dictionary"
    fuente = docs / "002-fuente-lendingclub-accepted.json"
    muestra = json.loads((docs / "003-muestra-lendingclub-2010-2012.json").read_bytes())
    contenido = (root / "outputs/metrics/scorecard_v1/scorecard.pkl").read_bytes()
    paquete = pickle.loads(contenido)
    if (paquete["version"] != 1 or list(paquete["campos"]) != list(CAMPOS)
            or paquete["sha256_muestra"] != muestra["sha256_muestra"]):
        raise ValueError("El artefacto no coincide con los campos, la versión o el manifiesto.")
    partes = []
    with abrir_csv_verificado(fuente) as archivo:
        for lote in pd.read_csv(archivo, usecols=["id", "issue_d", "loan_status", *CAMPOS],
                                dtype={"id": "string"}, chunksize=100_000):
            fecha = pd.to_datetime(lote["issue_d"], format="%b-%Y", errors="coerce")
            seleccion = fecha.dt.year.isin([2010, 2011, 2012])
            if seleccion.any():
                partes.append(lote.loc[seleccion].assign(anio=fecha.loc[seleccion].dt.year))
    if not partes:
        raise ValueError("No se encontraron las cohortes solicitadas.")
    datos = pd.concat(partes, ignore_index=True)
    ids = datos["id"].str.strip()
    if ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError("Identificadores faltantes o duplicados en las cohortes.")
    base = datos.loc[datos.anio.eq(2010)]
    informe = dict(metodo="deriva-scorecard-v1", referencia=2010, periodicidad="cohorte anual",
                   uso="retrospectivo, con estados finales del extracto", evento="castigo en vida observada",
                   maduracion="Desempeño solo si todos los desenlaces del período constan en el extracto. "
                             "La disponibilidad a la fecha histórica no está acreditada.",
                   modelo_sha256=sha256(contenido).hexdigest(), muestra_sha256=paquete["sha256_muestra"],
                   fuente_sha256=json.loads(fuente.read_bytes())["archivo"]["sha256"],
                   politica="Límites ilustrativos inclusivos. Revisión humana; modelo fijo.",
                   limites=LIMITES, respuestas=RESPUESTAS, periodos={})
    for anio in (2011, 2012):
        actual = datos.loc[datos.anio.eq(anio)]
        resultado = monitorear(paquete["artefacto"], base, actual)
        informe["periodos"][str(anio)] = resultado
        perf = resultado["desempeno_periodo"]
        print(f"2010 ({len(base)}) -> {anio} ({len(actual)}) | desenlaces {perf['con_desenlace']} "
              f"| alertas {len(resultado['alertas'])}")
        for alerta in resultado["alertas"]:
            print(f"  {alerta['tipo']} | {alerta['campo']} | {alerta['valor']:.4f} "
                  f"| {alerta['responsable']}")
    ruta = root / "outputs/metrics/governance_v1/drift_2011_2012.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=ruta.parent, delete=False) as temp:
        json.dump(informe, temp, ensure_ascii=False, indent=2, allow_nan=False)
    Path(temp.name).replace(ruta)
    print(f"Informe: {ruta}")


if __name__ == "__main__":
    main()
