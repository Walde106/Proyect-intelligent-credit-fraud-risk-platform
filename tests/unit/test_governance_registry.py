import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from governance.model_registry import GOV, MUESTRA, SCORE, SHA_DECISION, XGB, construir_registro


class TestRegistry(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for ruta in (GOV, SCORE.parent, MUESTRA.parent, XGB):
            (self.root / ruta).mkdir(parents=True)
        (self.root / SCORE).write_bytes(b"artefacto de prueba")
        digest = sha256((self.root / SCORE).read_bytes()).hexdigest()
        sample = SHA_DECISION
        self.put(MUESTRA, dict(sha256_muestra=sample))
        self.put(XGB / "ejecucion.json", dict(sha256_muestra=sample))
        self.fair = dict(sha256_muestra=sample, modelo_sha256=digest, fuente_sha256="fuente",
                         cohorte=2012, con_desenlace=10, grupos_evaluados={"36": {"n": 10}},
                         regla="selección ficticia", intervalos="prueba")
        self.put(GOV / "fairness_2012.json", self.fair)
        periodo = dict(alertas=[], desempeno_periodo={"con_desenlace": 10, "metricas": {"brier": 0.12}},
                       desempeno_referencia={"n": 4})
        self.drift = dict(muestra_sha256=sample, modelo_sha256=digest, fuente_sha256="fuente",
                          referencia=2010, periodos={"2011": periodo, "2012": periodo})
        self.put(GOV / "drift_2011_2012.json", self.drift)
        self.exp = dict(sha256_muestra=sample, modelo=f"scorecard_v1:sha256:{digest}",
                        probabilidad_scorecard=.2, probabilidad_reconstruida=.2, filas_referencia=4)
        self.metrics = ("anio,modelo,prestamos,auc,brier,log_loss\n"
                        "2012,scorecard,10,0.65,0.12,0.42\n2012,xgboost,10,0.66,0.11,0.41\n")
        (self.root / XGB / "metricas.csv").write_text(self.metrics)

    def put(self, ruta, datos):
        (self.root / ruta).write_text(json.dumps(datos), encoding="utf-8")

    def run_registry(self):
        return construir_registro(self.root, self.exp)

    def test_roles_y_validacion(self):
        reg = self.run_registry()
        self.assertEqual(reg["modelos"]["xgboost"]["rol"], "challenger")
        self.assertEqual(reg["validacion_2012"]["scorecard"]["brier"], 0.12)
        self.assertEqual(reg, self.run_registry())

    def test_artefacto_modificado(self):
        (self.root / SCORE).write_bytes(b"otro")
        with self.assertRaises(ValueError):
            self.run_registry()

    def test_muestra_distinta(self):
        self.exp["sha256_muestra"] = "otra"
        with self.assertRaises(ValueError):
            self.run_registry()

    def test_poblacion_incompatible(self):
        self.fair["con_desenlace"] = 11
        self.put(GOV / "fairness_2012.json", self.fair)
        with self.assertRaises(ValueError):
            self.run_registry()

    def test_brier_distinto(self):
        (self.root / XGB / "metricas.csv").write_text(self.metrics.replace("0.12", "0.18"))
        with self.assertRaises(ValueError):
            self.run_registry()

    def test_modelo_duplicado(self):
        (self.root / XGB / "metricas.csv").write_text(self.metrics + "2012,xgboost,10,0.66,0.11,0.41\n")
        with self.assertRaises(ValueError):
            self.run_registry()
