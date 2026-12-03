import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from governance.model_registry import GOV
from reporting.genai_memo import generar


class TestMemo(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / GOV
        (self.folder / "registros").mkdir(parents=True)
        self.fair = dict(con_desenlace=10, grupos_evaluados={"36 months": dict(n=10, metricas={
            "prob_media": {"estimacion": 0.07}, "tasa_castigo": {"estimacion": 0.10},
            "brecha_calibracion": {"estimacion": -0.03, "ic95": None}})})
        self.drift = dict(periodos={"2011": {"alertas": []}, "2012": {
            "alertas": [], "desempeno_periodo": {"metricas": {"brier": 0.11}}}})
        metricas = dict(auc=0.6, brier=0.11, log_loss=0.4)
        self.reg = dict(esquema="registro-modelos-v1", decision="004", fecha_decision="2026-11-30",
                        prestamos_2012=10, modelos={"scorecard": {"rol": "referencia interpretable"},
                        "xgboost": {"rol": "challenger"}}, alertas_por_periodo={"2011": 0, "2012": 0},
                        validacion_2012={"scorecard": metricas, "xgboost": metricas},
                        criterio_revision="Revisión independiente.")

    def guardar(self):
        huellas = {}
        for nombre, datos in (("fairness_2012.json", self.fair), ("drift_2011_2012.json", self.drift)):
            raw = json.dumps(datos).encode()
            (self.folder / nombre).write_bytes(raw)
            huellas[(GOV / nombre).as_posix()] = sha256(raw).hexdigest()
        raw = json.dumps(dict(self.reg, huellas=huellas)).encode()
        (self.folder / "model_registry.json").write_bytes(raw)
        self.copia = self.folder / "registros" / (sha256(raw).hexdigest() + ".json")
        self.copia.write_bytes(raw)

    def test_reproducible_y_pendiente(self):
        self.guardar()
        ruta = generar(self.root)
        texto = ruta.read_text(encoding="utf-8")
        self.assertIn("-3,00 | Sin intervalo", texto)
        self.assertIn("Revisión pendiente", texto)
        self.assertEqual(generar(self.root).read_text(encoding="utf-8"), texto)

    def test_informe_modificado(self):
        self.guardar()
        (self.folder / "drift_2011_2012.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Huella"):
            generar(self.root)

    def test_copia_historica(self):
        self.guardar()
        self.copia.write_text("{}")
        with self.assertRaisesRegex(ValueError, "histórica"):
            generar(self.root)

    def test_brecha(self):
        self.fair["grupos_evaluados"]["36 months"]["metricas"]["brecha_calibracion"]["estimacion"] = 0.03
        self.guardar()
        with self.assertRaisesRegex(ValueError, "brecha"):
            generar(self.root)

    def test_alertas(self):
        self.reg["alertas_por_periodo"]["2012"] = 1
        self.guardar()
        with self.assertRaisesRegex(ValueError, "alertas"):
            generar(self.root)

    def test_poblacion(self):
        self.reg["prestamos_2012"] = 11
        self.guardar()
        with self.assertRaisesRegex(ValueError, "denominadores"):
            generar(self.root)

    def test_brier(self):
        self.drift["periodos"]["2012"]["desempeno_periodo"]["metricas"]["brier"] = 0.2
        self.guardar()
        with self.assertRaisesRegex(ValueError, "Brier"):
            generar(self.root)
