import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from reporting.dashboard_data import preparar_vistas


class TestRiskDashboard(TestCase):
    def setUp(self):
        grupo = {"n": 4, "metricas": {k: {"estimacion": v} for k, v in
                 (("prob_media", .20), ("tasa_castigo", .25), ("brecha_calibracion", -.05), ("seleccion", .5))}}
        reg = {"prestamos_2012": 4, "fecha_decision": "2026-11-30",
               "validacion_2012": {k: {"auc": .6, "brier": .18, "log_loss": .5} for k in ("scorecard","xgboost")}}
        self.fair = {"con_desenlace": 4, "grupos_evaluados": {"36 months": grupo}}
        self.enterContext(patch("reporting.dashboard_data.cargar_evidencia",
                                return_value=("demo", reg, self.fair, {})))
        self.root = Path(__file__).resolve().parents[2]

    def test_unidades(self):
        fila = preparar_vistas(self.root)["Credito"][0]
        self.assertEqual(fila["Brecha pp"], -5)
        self.assertEqual(fila["Selección simulada"], .5)

    def test_cierre_por_etapa(self):
        v = preparar_vistas(self.root)
        self.assertEqual(round(sum(r["Finales USD"] for r in v["Cierre"]), 2), 488.96)
        self.assertEqual(round(sum(r["Iniciales USD"] for r in v["Cierre"]), 2), 465.78)
        self.assertEqual(v["FichaCierre"][0]["Tipo"], "Simulación sintética")

    def test_denominadores(self):
        self.fair["con_desenlace"] += 1
        with self.assertRaisesRegex(ValueError,"denominadores"):
            preparar_vistas(self.root)

    def test_vinculos_powerbi(self):
        import runpy
        preparar = runpy.run_path(str(self.root / "scripts/prepare_powerbi_dashboard.py"))["preparar"]
        with TemporaryDirectory() as d:
            pbip = preparar(Path(d))
            bim = json.loads((pbip.parent / "ICFRM.SemanticModel/model.bim").read_bytes())
        columnas = {t["name"]: {c["name"] for c in t["columns"]} for t in bim["model"]["tables"]}
        carpeta = self.root / "dashboards/powerbi/ICFRM.Report/definition/pages"
        archivos = list(carpeta.glob("*/visuals/*/visual.json"))
        self.assertEqual(len(archivos), 7)
        for ruta in archivos:
            roles = json.loads(ruta.read_bytes())["visual"]["query"]["queryState"]
            for rol in roles.values():
                for p in rol["projections"]:
                    field = p["field"]
                    if "Aggregation" in field:
                        field = field["Aggregation"]["Expression"]
                    c = field["Column"]
                    self.assertIn(c["Property"], columnas[c["Expression"]["SourceRef"]["Entity"]])
