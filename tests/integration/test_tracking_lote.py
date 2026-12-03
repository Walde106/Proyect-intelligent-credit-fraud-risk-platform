import importlib.util
import json
import runpy
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/track_icfrm_run.py"
MOD = runpy.run_path(str(SCRIPT))
LOTE = "20260101T120000Z_12345678"


class TestTrackingLote(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dir = self.root / "outputs/runs" / LOTE
        self.fin = self.dir / MOD["CASO"]
        self.fin.parent.mkdir(parents=True)
        self.fin.write_text(json.dumps(dict(origen="sintético Fase 8", moneda="USD", meses=12,
                                            base_fiscal="before_tax", beneficio="50", raroc="0.25",
                                            tasa_minima="0.1400")), encoding="utf-8")
        etapas = {}
        for nombre in sorted(MOD["ETAPAS"]):
            ruta = self.dir / (nombre + ".log")
            ruta.write_bytes(b"resultado sintetico")
            etapas[nombre] = dict(codigo=0, estado="ok", log=ruta.name, log_sha256=MOD["sha"](ruta))
        self.doc = dict(esquema="icfrm-corrida-v1", lote=LOTE, estado="completada", etapas=etapas,
                        commit=None, python="3.11.0", inicio_utc="2026-01-01T12:00:00+00:00",
                        fin_utc="2026-01-01T12:01:00+00:00", semillas_cartera_documentadas=[7,42,2026],
                        registro_sha256="a"*64, resultados_sha256={MOD["CASO"]: MOD["sha"](self.fin)})
        self.guardar()

    def guardar(self):
        (self.dir / "manifiesto.json").write_text(json.dumps(self.doc), encoding="utf-8")

    def test_conciliacion(self):
        _, digest, raw, valores = MOD["verificar"](self.root, LOTE)
        self.assertEqual(digest, MOD["sha"](self.dir / "manifiesto.json"))
        self.assertEqual(sha256(raw).hexdigest(), self.doc["resultados_sha256"][MOD["CASO"]])
        self.assertEqual(valores, dict(beneficio=50.0, raroc=.25, tasa_minima=.14))

    def test_log_alterado(self):
        (self.dir / "credito.log").write_bytes(b"otro")
        with self.assertRaisesRegex(ValueError, "credito.log"):
            MOD["verificar"](self.root, LOTE)

    def test_resultado_alterado(self):
        self.fin.write_bytes(b"otro")
        with self.assertRaisesRegex(ValueError, "huella"):
            MOD["verificar"](self.root, LOTE)

    def test_corrida_fallida(self):
        self.doc["estado"] = "fallida"
        self.guardar()
        with self.assertRaises(ValueError):
            MOD["verificar"](self.root, LOTE)

    def test_cambio_de_origen(self):
        caso = json.loads(self.fin.read_bytes())
        caso["origen"] = "otra fuente"
        self.fin.write_text(json.dumps(caso), encoding="utf-8")
        self.doc["resultados_sha256"][MOD["CASO"]] = MOD["sha"](self.fin)
        self.guardar()
        with self.assertRaisesRegex(ValueError, "perfil"):
            MOD["verificar"](self.root, LOTE)

    @skipUnless(importlib.util.find_spec("mlflow") and importlib.util.find_spec("dvc"),
                "Requiere el entorno de tracking.")
    def test_integracion_real_y_reintento(self):
        # El CLI calcula la raíz a partir de __file__. Copiarlo hace que sus dos
        # procesos trabajen exclusivamente con el lote de esta prueba.
        script = self.root / "scripts" / SCRIPT.name
        script.parent.mkdir()
        shutil.copyfile(SCRIPT, script)
        recibo = self.root / "outputs/tracking/recibos" / (LOTE + ".json")
        registros = []
        for intento in (1, 2):
            resultado = subprocess.run(
                [sys.executable, str(script), "--lote", LOTE],
                cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, errors="replace", check=False,
            )
            self.assertEqual(resultado.returncode, 0, f"Intento {intento}:\n{resultado.stdout}")
            datos = json.loads(recibo.read_bytes())
            self.assertEqual(datos["lote"], LOTE)
            self.assertRegex(datos["mlflow_run_id"], r"^[0-9a-f]{32}$")
            self.assertIn(datos["mlflow_run_id"], resultado.stdout)
            self.assertEqual(MOD["sha"](self.root / datos["puntero_dvc"]), datos["puntero_dvc_sha256"])
            registros.append(datos)
        self.assertEqual(registros[0], registros[1], "El reintento cambió el recibo.")
