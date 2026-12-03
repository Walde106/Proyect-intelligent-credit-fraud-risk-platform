"""Construye el registro usando la explicación del paso 9.1 y las salidas 9.2–9.3."""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from governance.model_registry import GOV, construir_registro, escribir_atomico


def main():
    raiz = Path(__file__).resolve().parents[1]
    cmd = [sys.executable, str(raiz / "scripts/audit_scorecard_explanation.py")]
    explicacion = json.loads(subprocess.check_output(cmd, cwd=raiz))
    registro = construir_registro(raiz, explicacion)
    contenido = (json.dumps(registro, sort_keys=True, indent=2, ensure_ascii=False,
                            allow_nan=False) + "\n").encode("utf-8")
    identificador = sha256(contenido).hexdigest()
    carpeta = raiz / GOV
    escribir_atomico(carpeta / "registros" / f"{identificador}.json", contenido)
    escribir_atomico(carpeta / "model_registry.json", contenido)
    print("Decisión 004 | scorecard_v1: referencia | xgboost_v1: challenger")
    print("Alertas por cohorte:", registro["alertas_por_periodo"])
    print("SHA-256 del registro:", identificador)
    print(carpeta / "model_registry.json")


if __name__ == "__main__":
    main()
