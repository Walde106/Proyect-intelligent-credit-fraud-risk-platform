import json
import pickle
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

import httpx
import pandas as pd

from api.main import crear_app
from credit_risk.features import CAMPOS
from credit_risk.pd_model import ajustar, predecir
from governance.model_registry import GOV, SCORE


def preparar_demo(raiz):
    caso = dict(annual_inc=60000, dti=15, delinq_2yrs=0, fico_range_low=700, loan_amnt=10000,
                emp_length="5 years", home_ownership="RENT", term="36 months")
    filas = pd.DataFrame([dict(caso, dti=10+i, term="36 months" if i%2 else "60 months")
                          for i in range(40)])
    art = ajustar(filas, pd.Series([0, 1]*20))
    paquete = pickle.dumps(dict(version=1, campos=CAMPOS, sha256_muestra="demo", artefacto=art))
    (raiz / SCORE).parent.mkdir(parents=True)
    (raiz / SCORE).write_bytes(paquete)
    digest = sha256(paquete).hexdigest()
    p = float(predecir(art, pd.DataFrame([caso]))[0])
    reg = dict(esquema="registro-modelos-v1", muestra_sha256="demo",
               modelos={"scorecard": {"version": "scorecard_v1", "artefacto": SCORE.as_posix()}},
               explicacion=dict(entradas_sinteticas=caso, probabilidad_scorecard=p),
               huellas={SCORE.as_posix(): digest})
    raw = json.dumps(reg).encode()
    carpeta = raiz / GOV
    (carpeta / "registros").mkdir(parents=True)
    (carpeta / "model_registry.json").write_bytes(raw)
    (carpeta / "registros" / f"{sha256(raw).hexdigest()}.json").write_bytes(raw)
    return caso, art, digest


class TestCreditAPI(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.caso, self.art, self.digest = preparar_demo(self.raiz)
        self.request = dict(version_modelo="scorecard_v1", moneda="USD", unidad_dti="porcentaje",
                            prestamo=self.caso)
        self.cliente = httpx.AsyncClient(transport=httpx.ASGITransport(app=crear_app(self.raiz)),
                                         base_url="http://test")
        self.addAsyncCleanup(self.cliente.aclose)

    async def test_salud(self):
        r = await self.cliente.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["modelo_sha256"], self.digest)

    async def test_paridad_lote_con_faltantes_y_categoria_nueva(self):
        casos = [self.caso, dict(self.caso, dti=None, emp_length=None, home_ownership="NUEVA")]
        esperado = predecir(self.art, pd.DataFrame(casos, columns=CAMPOS))
        for fila, valor in zip(casos, esperado, strict=True):
            r = await self.cliente.post("/v1/score", json=dict(self.request, prestamo=fila))
            self.assertEqual(r.status_code, 200)
            self.assertAlmostEqual(r.json()["probabilidad"], valor, delta=1e-12)

    async def test_unidades_y_version(self):
        for cambio in ({"moneda": "ARS"}, {"unidad_dti": "fraccion"}, {"version_modelo": "xgboost_v1"}):
            r = await self.cliente.post("/v1/score", json=self.request | cambio)
            self.assertEqual(r.status_code, 422)

    async def test_dominios_y_tipos(self):
        for cambio in ({"loan_amnt": -1}, {"term": "48 months"}, {"delinq_2yrs": True},
                       {"annual_inc": "60000"}, {"fico_range_low": 900}):
            r = await self.cliente.post("/v1/score", json=dict(self.request, prestamo=self.caso | cambio))
            self.assertEqual(r.status_code, 422)

    async def test_campos(self):
        for fila in (dict(self.caso, loan_status="Fully Paid"), {k:v for k,v in self.caso.items() if k!="dti"}):
            r = await self.cliente.post("/v1/score", json=dict(self.request, prestamo=fila))
            self.assertEqual(r.status_code, 422)

    async def test_rutas(self):
        self.assertEqual((await self.cliente.get("/v1/score")).status_code, 405)
        self.assertEqual((await self.cliente.get("/otro")).status_code, 404)

    async def test_huella_incompatible(self):
        (self.raiz / SCORE).write_bytes(b"modificado")
        with self.assertRaisesRegex(ValueError, "huella"):
            crear_app(self.raiz)
