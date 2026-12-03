"""Ejercita las rutas ASGI localmente y contrasta dos operaciones con scoring por lote."""

import asyncio
import json
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

from api.main import cargar_scorecard, crear_app
from credit_risk.features import CAMPOS
from credit_risk.pd_model import predecir
from governance.model_registry import GOV


async def verificar(raiz):
    reg = json.loads((raiz / GOV / "model_registry.json").read_bytes())
    ex = reg["explicacion"]
    ejemplo = ex["entradas_sinteticas"]
    alternativo = dict(ejemplo, term="60 months" if ejemplo["term"] == "36 months" else "36 months")
    filas = [ejemplo, alternativo]
    artefacto, digest, key = cargar_scorecard(raiz)
    lote = predecir(artefacto, pd.DataFrame(filas, columns=CAMPOS))
    cabecera = dict(version_modelo="scorecard_v1", moneda="USD", unidad_dti="porcentaje")
    transport = httpx.ASGITransport(app=crear_app(raiz))
    async with httpx.AsyncClient(transport=transport, base_url="http://icfrm.local") as cliente:
        estado = (await cliente.get("/health")).raise_for_status().json()
        if estado["registro_sha256"] != key or estado["modelo_sha256"] != digest:
            raise ValueError("La identidad del servicio no coincide con el registro local.")
        respuestas = []
        for fila in filas:
            r = await cliente.post("/v1/score", json=dict(**cabecera, prestamo=fila))
            salida = r.raise_for_status().json()
            if (salida["registro_sha256"], salida["modelo_sha256"]) != (key, digest):
                raise ValueError("La predicción pertenece a otro modelo o registro.")
            respuestas.append(salida["probabilidad"])
    np.testing.assert_allclose(respuestas, lote, atol=1e-12, rtol=0)
    np.testing.assert_allclose(respuestas[0], ex["probabilidad_scorecard"], atol=1e-12, rtol=0)
    print(f"Registro {key}")
    for i, fila in enumerate(filas):
        print(f"Caso {i+1} | {fila['term']} | API {respuestas[i]:.12f} | lote {lote[i]:.12f}")
    print("Paridad API/lote verificada en 2 operaciones sintéticas.")


if __name__ == "__main__":
    asyncio.run(verificar(Path(__file__).resolve().parents[1]))
