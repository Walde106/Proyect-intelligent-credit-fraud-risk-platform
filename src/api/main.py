"""API de demostración del scorecard registrado. Iniciar con Uvicorn --factory."""

import json
import pickle
from hashlib import sha256
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.schemas import Respuesta, Solicitud
from credit_risk.features import CAMPOS
from credit_risk.pd_model import predecir
from governance.model_registry import GOV, SCORE


def cargar_scorecard(raiz):
    carpeta = raiz / GOV
    raw = (carpeta / "model_registry.json").read_bytes()
    key = sha256(raw).hexdigest()
    if (carpeta / "registros" / f"{key}.json").read_bytes() != raw:
        raise ValueError("La copia histórica del registro difiere.")
    reg = json.loads(raw)
    modelo = reg["modelos"]["scorecard"]
    if (reg["esquema"] != "registro-modelos-v1" or modelo["version"] != "scorecard_v1"
            or modelo["artefacto"] != SCORE.as_posix()):
        raise ValueError("El registro no identifica el scorecard esperado.")
    # Leer solo el artefacto local del proyecto cuya huella coincide con la del registro.
    datos = (raiz / SCORE).read_bytes()
    digest = sha256(datos).hexdigest()
    if digest != reg["huellas"][SCORE.as_posix()]:
        raise ValueError("La huella del scorecard difiere del registro.")
    paquete = pickle.loads(datos)
    if (paquete["version"] != 1 or list(paquete["campos"]) != list(CAMPOS)
            or paquete["sha256_muestra"] != reg["muestra_sha256"]):
        raise ValueError("La versión, los campos o la muestra del paquete no coinciden.")
    return paquete["artefacto"], digest, key


def crear_app(raiz=None):
    raiz = Path(raiz) if raiz is not None else Path(__file__).resolve().parents[2]
    artefacto, digest, key = cargar_scorecard(raiz)
    app = FastAPI(title="ICFRM · Scorecard de crédito", version="1.0")
    identidad = dict(version_modelo="scorecard_v1", modelo_sha256=digest, registro_sha256=key)

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(request: Request, exc: RequestValidationError):
        errores = [{"campo": list(e["loc"]), "motivo": e["msg"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"errores": errores})

    @app.get("/health")
    def estado():
        return {"estado": "listo", **identidad}

    @app.post("/v1/score", response_model=Respuesta)
    def score(solicitud: Solicitud):
        fila = pd.DataFrame([solicitud.prestamo.model_dump()], columns=CAMPOS)
        p = float(predecir(artefacto, fila)[0])
        return Respuesta(**identidad, evento="castigo durante la vida observada", probabilidad=p)

    return app
