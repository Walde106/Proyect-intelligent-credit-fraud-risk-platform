import json
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

RUN = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/run_all.py"))


class TestRunAll(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.work, self.run_dir = base / "trabajo", base / "lote"
        self.work.mkdir()
        self.run_dir.mkdir()
        (self.work / "ok.py").write_text('print("ok")', encoding="utf-8")
        (self.work / "falla.py").write_text("raise SystemExit(3)", encoding="utf-8")
        self.doc = dict(etapas={}, insumos_sha256={}, resultados_sha256={})

    def test_orden_y_logs(self):
        pasos = dict(uno=("ok.py", (), ()), dos=("ok.py", (), ("uno",)))
        self.assertTrue(RUN["ejecutar_pasos"](self.work, self.run_dir, self.doc, pasos))
        self.assertEqual(list(self.doc["etapas"]), ["uno", "dos"])
        self.assertEqual(self.doc["etapas"]["dos"]["log_sha256"],
                         RUN["hash_archivo"](self.run_dir / "dos.log"))

    def test_fallo_bloquea_solo_dependientes(self):
        pasos = dict(uno=("falla.py", (), ()), dos=("ok.py", (), ()), tres=("ok.py", (), ("uno",)))
        self.assertFalse(RUN["ejecutar_pasos"](self.work, self.run_dir, self.doc, pasos))
        self.assertEqual(self.doc["etapas"]["uno"]["codigo"], 3)
        self.assertEqual(self.doc["etapas"]["dos"]["estado"], "ok")
        self.assertEqual(self.doc["etapas"]["tres"]["estado"], "bloqueada")
        self.assertFalse((self.run_dir / "tres.log").exists())

    def test_archivo_de_resultados(self):
        carpeta = self.work / "outputs"
        carpeta.mkdir()
        for n in ("origen", "generado"):
            (carpeta / n).write_text(n)
        self.doc["insumos_sha256"]["outputs/origen"] = RUN["hash_archivo"](carpeta / "origen")
        RUN["archivar"](self.work, self.run_dir, self.doc)
        self.assertEqual(list(self.doc["resultados_sha256"]), ["resultados/outputs/generado"])
        self.assertEqual((self.run_dir / "resultados/outputs/generado").read_text(), "generado")

    def test_falta_registro_queda_manifiesto(self):
        self.assertEqual(RUN["correr"](self.work), 1)
        [ruta] = list((self.work / "outputs/runs").glob("*/manifiesto.json"))
        doc = json.loads(ruta.read_bytes())
        self.assertEqual(doc["estado"], "fallida")
        self.assertIn("model_registry.json", doc["error"])
        self.assertIn("fin_utc", doc)
