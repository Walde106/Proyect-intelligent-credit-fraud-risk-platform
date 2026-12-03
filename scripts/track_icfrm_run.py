"""Registrar una corrida operativa existente en MLflow y DVC locales."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from decimal import Decimal
from importlib import metadata
from pathlib import Path

CASO = "resultados/outputs/metrics/finance_v1/caso_anual.json"
ETAPAS = {"credito", "niif9", "cartera", "finanzas", "informes"}
EXPERIMENTO = "ICFRM-corridas-operativas"


def sha(ruta):
    with ruta.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verificar(raiz, lote):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z_[0-9a-f]{8}", lote):
        raise ValueError("Identificador de lote inválido.")
    carpeta = raiz / "outputs/runs" / lote
    raw = (carpeta / "manifiesto.json").read_bytes()
    doc = json.loads(raw)
    if (doc["esquema"], doc["lote"], doc["estado"]) != ("icfrm-corrida-v1", lote, "completada"):
        raise ValueError("Se requiere el manifiesto completado del lote indicado.")
    if set(doc["etapas"]) != ETAPAS:
        raise ValueError("Las etapas difieren del perfil operativo del paso 9.8.")
    for nombre, etapa in doc["etapas"].items():
        if (etapa["estado"], etapa["codigo"], etapa["log"]) != ("ok", 0, nombre + ".log"):
            raise ValueError(f"Etapa incompatible: {nombre}")
        if sha(carpeta / etapa["log"]) != etapa["log_sha256"]:
            raise ValueError(f"Huella distinta: {etapa['log']}")
    base = (carpeta / "resultados").resolve()
    for relativo, esperado in doc["resultados_sha256"].items():
        ruta = (carpeta / relativo).resolve()
        if not ruta.is_relative_to(base) or sha(ruta) != esperado:
            raise ValueError(f"Ruta o huella de resultado incompatible: {relativo}")
    # Tomar una instantánea de los bytes que se entregarán a DVC.
    caso = (carpeta / CASO).read_bytes()
    if hashlib.sha256(caso).hexdigest() != doc["resultados_sha256"][CASO]:
        raise ValueError("La huella del caso financiero cambió.")
    datos = json.loads(caso)
    if (datos["origen"], datos["moneda"], datos["meses"], datos["base_fiscal"]) != (
            "sintético Fase 8", "USD", 12, "before_tax"):
        raise ValueError("Caso financiero ajeno al perfil sintético anual.")
    valores = {k: Decimal(str(datos[k])) for k in ("beneficio", "raroc", "tasa_minima")}
    if valores != dict(beneficio=Decimal("50"), raroc=Decimal("0.25"), tasa_minima=Decimal("0.14")):
        raise ValueError("Las métricas difieren de la conciliación del paso 8.")
    return doc, hashlib.sha256(raw).hexdigest(), caso, {k: float(v) for k, v in valores.items()}


def registrar_dvc(base, lote, caso):
    proyecto = base / "dvc"
    proyecto.mkdir(exist_ok=True)
    env = dict(os.environ, DVC_NO_ANALYTICS="1")

    def dvc(*args):
        return subprocess.check_output([sys.executable, "-m", "dvc", *args], cwd=proyecto, env=env)

    if not (proyecto / ".dvc").exists():
        dvc("init", "--no-scm")
    destino = proyecto / lote / "caso_anual.json"
    destino.parent.mkdir(exist_ok=True)
    if destino.exists() and destino.read_bytes() != caso:
        raise ValueError("La copia DVC del mismo lote ya existe con contenido diferente.")
    if not destino.exists():
        tmp = destino.with_suffix(".tmp")
        tmp.write_bytes(caso)
        tmp.replace(destino)
    relativo = destino.relative_to(proyecto).as_posix()
    dvc("add", relativo)
    puntero = proyecto / (relativo + ".dvc")
    estado = json.loads(dvc("status", "--json", relativo + ".dvc"))
    if estado or not puntero.is_file():
        raise ValueError(f"DVC no confirmó la copia local: {estado}")
    return puntero


def registrar(raiz, lote):
    from filelock import FileLock
    from mlflow.tracking import MlflowClient

    doc, huella, caso, valores = verificar(raiz, lote)
    base = raiz / "outputs/tracking"
    base.mkdir(parents=True, exist_ok=True)
    with FileLock(str(base / "registro.lock"), timeout=120):
        uri = "sqlite:///" + (base / "mlflow.db").resolve().as_posix()
        cliente = MlflowClient(tracking_uri=uri)
        exp = cliente.get_experiment_by_name(EXPERIMENTO)
        eid = exp.experiment_id if exp else cliente.create_experiment(
            EXPERIMENTO, artifact_location=(base / "artifacts").resolve().as_uri())
        runs = cliente.search_runs([eid], filter_string=f"tags.lote = '{lote}'", max_results=2)
        if len(runs) > 1 or (runs and runs[0].data.tags.get("manifiesto_sha256") != huella):
            raise ValueError("El lote ya tiene una identidad MLflow incompatible.")
        puntero = registrar_dvc(base, lote, caso)
        tags = {"lote": lote, "manifiesto_sha256": huella, "tipo": "ejecucion_operativa",
                "registro_sha256": doc["registro_sha256"], "git": doc["commit"] or "sin commit"}
        run = runs[0] if runs else cliente.create_run(eid, tags=tags, run_name=lote)
        rid = run.info.run_id
        parametros = {"moneda": "USD", "origen_finanzas": "sintético Fase 8", "base_fiscal": "before_tax",
                      "python_corrida": doc["python"], "inicio_corrida_utc": doc["inicio_utc"],
                      "fin_corrida_utc": doc["fin_utc"], "semillas_cartera_documentadas":
                      json.dumps(doc["semillas_cartera_documentadas"]), "caso_sha256": doc["resultados_sha256"][CASO]}
        try:
            for k, v in parametros.items():
                if run.data.params.get(k) != v:
                    cliente.log_param(rid, k, v)
            for k, v in valores.items():
                if k in run.data.metrics and run.data.metrics[k] != v:
                    raise ValueError(f"Métrica registrada distinta para {k}.")
                if k not in run.data.metrics:
                    cliente.log_metric(rid, k, v)
            cliente.set_tag(rid, "puntero_dvc_sha256", sha(puntero))
            if run.info.status != "FINISHED":
                cliente.set_terminated(rid, status="FINISHED")
            verificado = cliente.get_run(rid)
            if verificado.info.status != "FINISHED" or any(verificado.data.metrics.get(k) != v for k, v in valores.items()):
                raise ValueError("La lectura posterior de MLflow no concilia.")
        except Exception:
            cliente.set_terminated(rid, status="FAILED")
            raise
        recibo = {"lote": lote, "mlflow_run_id": rid, "experimento": EXPERIMENTO,
                  "manifiesto_sha256": huella, "caso_sha256": doc["resultados_sha256"][CASO],
                  "puntero_dvc": puntero.relative_to(raiz).as_posix(), "puntero_dvc_sha256": sha(puntero),
                  "metricas_sinteticas": valores, "versiones_tracking": {k: metadata.version(k) for k in ("mlflow", "dvc")}}
        ruta = base / "recibos" / (lote + ".json")
        ruta.parent.mkdir(exist_ok=True)
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(recibo, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(ruta)
        return recibo


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lote", required=True)
    cli.add_argument("--verificar", action="store_true", help="Comprobar el lote sin registrar.")
    args = cli.parse_args()
    raiz = Path(__file__).resolve().parents[1]
    if args.verificar:
        doc, huella, _, _ = verificar(raiz, args.lote)
        print(f"Lote verificado: {args.lote} | {len(doc['etapas'])} etapas | manifiesto {huella}")
        return
    r = registrar(raiz, args.lote)
    print("MLflow run_id:", r["mlflow_run_id"])
    print("DVC:", r["puntero_dvc"])
    print("Recibo:", raiz / "outputs/tracking/recibos" / (args.lote + ".json"))


if __name__ == "__main__":
    main()
