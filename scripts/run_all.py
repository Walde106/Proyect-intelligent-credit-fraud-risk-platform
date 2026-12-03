"""Corrida operativa local del proyecto ICFRM. Usar --plan para ver las etapas."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

GOV = Path("outputs/metrics/governance_v1")
REG = GOV / "model_registry.json"
SCORE = Path("outputs/metrics/scorecard_v1/scorecard.pkl")
# Los casos sintéticos fueron definidos independientemente de LendingClub.
# Informes actúa como punto de cierre una vez completados los cuatro dominios.
PASOS = {
    "credito": ("scripts/check_scorecard_api.py", (), ()),
    "niif9": ("scripts/run_ifrs9_pipeline.py", (), ()),
    "cartera": ("scripts/run_portfolio_pipeline.py", ("--estabilidad", "--estres", "--segmentos"), ()),
    "finanzas": ("scripts/run_finance_reference.py", (), ()),
    "informes": ("scripts/generate_governance_memo.py", (), ("credito", "niif9", "cartera", "finanzas")),
}


def ahora():
    return datetime.now(timezone.utc).isoformat()


def hash_archivo(ruta):
    with ruta.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def guardar(ruta, datos):
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, indent=2, ensure_ascii=False, allow_nan=False),
                        encoding="utf-8")
    temporal.replace(ruta)


def git(raiz, *args):
    try:
        salida = subprocess.run(["git", *args], cwd=raiz, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return salida.stdout.decode("utf-8", errors="replace").strip()


def preparar(raiz, trabajo, manifiesto):
    archivos = {Path("scripts/run_all.py"), *(Path(x[0]) for x in PASOS.values())}
    for carpeta, patron in (("src", "*.py"), ("scripts", "*.py"), ("data/synthetic", "*"),
                            ("configs", "*"), ("", "requirements*.txt"),
                            ("", "pyproject.toml")):
        base = raiz / carpeta
        encontrados = base.rglob(patron) if carpeta else base.glob(patron)
        for p in encontrados:
            if p.is_file() and (carpeta != "configs" or p.suffix.lower() in {".yaml", ".yml", ".json"}):
                archivos.add(p.relative_to(raiz))
    archivos.update([SCORE, REG, GOV / "fairness_2012.json", GOV / "drift_2011_2012.json"])
    clave = hash_archivo(raiz / REG)
    archivos.add(GOV / "registros" / (clave + ".json"))
    for rel in sorted(archivos):
        dst = trabajo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(raiz / rel, dst)
        manifiesto["insumos_sha256"][rel.as_posix()] = hash_archivo(dst)
    if hash_archivo(trabajo / REG) != clave:
        raise ValueError("El registro cambió durante la preparación. Repetí la corrida.")
    registro = json.loads((trabajo / REG).read_bytes())
    manifiesto["registro_sha256"] = clave
    manifiesto["muestra_sha256_declarada"] = registro["muestra_sha256"]
    manifiesto["fecha_decision_credito"] = registro["fecha_decision"]


def ejecutar_pasos(trabajo, lote, doc, pasos):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (trabajo / "src", trabajo))),
               PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    for nombre, (script, argumentos, depende) in pasos.items():
        paso = {"script": script, "argumentos": list(argumentos), "depende_de": list(depende)}
        doc["etapas"][nombre] = paso
        bloqueantes = [k for k in depende if doc["etapas"][k]["estado"] != "ok"]
        if bloqueantes:
            paso.update(estado="bloqueada", bloqueantes=bloqueantes)
        else:
            paso.update(estado="en_curso", inicio_utc=ahora())
            guardar(lote / "manifiesto.json", doc)
            log = lote / (nombre + ".log")
            with log.open("wb") as f:
                p = subprocess.run([sys.executable, script, *argumentos], cwd=trabajo,
                                   env=env, stdout=f, stderr=subprocess.STDOUT, check=False)
            paso.update(estado="ok" if p.returncode == 0 else "fallida", codigo=p.returncode,
                        fin_utc=ahora(), log=log.name, log_sha256=hash_archivo(log))
        print(f"{nombre}: {paso['estado']}", flush=True)
        guardar(lote / "manifiesto.json", doc)
    return all(v["estado"] == "ok" for v in doc["etapas"].values())


def archivar(trabajo, lote, doc):
    for carpeta in ("outputs", "reports"):
        for p in sorted((trabajo / carpeta).rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(trabajo)
            digest = hash_archivo(p)
            if doc["insumos_sha256"].get(rel.as_posix()) == digest:
                continue
            dst = lote / "resultados" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
            doc["resultados_sha256"][dst.relative_to(lote).as_posix()] = digest


def correr(raiz):
    identificador = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8]
    lote = raiz / "outputs/runs" / identificador
    estado_git = git(raiz, "status", "--porcelain")
    lote.mkdir(parents=True)
    doc = dict(esquema="icfrm-corrida-v1", lote=identificador, inicio_utc=ahora(),
               estado="en_curso", perfil="operativo con crédito registrado; fraude independiente",
               commit=git(raiz, "rev-parse", "HEAD"),
               git_con_cambios=None if estado_git is None else bool(estado_git),
               python=platform.python_version(), plataforma=platform.platform(),
               versiones={p.metadata["Name"]: p.version for p in metadata.distributions() if p.metadata["Name"]},
               semillas_cartera_documentadas=[7, 42, 2026],
               insumos_sha256={}, resultados_sha256={}, etapas={})
    guardar(lote / "manifiesto.json", doc)
    print(f"Lote: {lote}", flush=True)
    try:
        with TemporaryDirectory(prefix="icfrm_") as tmp:
            trabajo = Path(tmp)
            preparar(raiz, trabajo, doc)
            ok = ejecutar_pasos(trabajo, lote, doc, PASOS)
            archivar(trabajo, lote, doc)
            doc["estado"] = "completada" if ok else "fallida"
    except (OSError, ValueError, KeyError) as e:
        doc.update(estado="fallida", error=str(e))
        print(e, file=sys.stderr)
    except KeyboardInterrupt:
        doc.update(estado="interrumpida")
    finally:
        if doc["estado"] == "en_curso":
            doc.update(estado="fallida", error="Excepción inesperada. Revisar la traza de consola.")
        doc["fin_utc"] = ahora()
        guardar(lote / "manifiesto.json", doc)
    print(f"Estado: {doc['estado']} | {lote / 'manifiesto.json'}")
    return 0 if doc["estado"] == "completada" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="store_true", help="Mostrar dependencias y comandos.")
    if parser.parse_args().plan:
        for nombre, (script, args, deps) in PASOS.items():
            print(f"{nombre}: {script} {' '.join(args)} | depende de: {', '.join(deps) or 'ninguna'}")
        print("Fraude ULB: pipeline separado de la Fase 7.")
        return 0
    return correr(Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    raise SystemExit(main())
