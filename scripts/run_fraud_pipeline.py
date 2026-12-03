"""Desde la raíz: python -m scripts.run_fraud_pipeline"""

import argparse
import csv
import hashlib
import json
import tempfile
import warnings
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import average_precision_score

from src.fraud.features import FEATURE_COLUMNS, transaction_features
from src.fraud.models import build_logistic_baseline

CSV_SHA256 = "76274b691b16a6c49d3f159c883398e03ccd6d1ee12d9d8ee38f4b4b98551a89"
DEV_END, VAL_END = 120396, 145248
DEV_ROWS, VAL_ROWS = 170888, 56958
DEV_FRAUDS, VAL_FRAUDS = 360, 57


def load_windows(path):
    """Lee la copia auditada. La ventana de prueba queda fuera de las matrices."""
    x = np.empty((DEV_ROWS + VAL_ROWS, len(FEATURE_COLUMNS)), dtype=np.float64)
    y = np.empty(len(x), dtype=np.int8)
    val_ids = np.empty(VAL_ROWS, dtype=np.int64)
    dev_count = val_count = 0
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != CSV_SHA256:
            raise ValueError("El SHA-256 difiere del archivo auditado en 7.1.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for record_id, row in enumerate(csv.DictReader(stream), start=1):
            time = float(row["Time"])
            if time > VAL_END:
                continue
            if time <= DEV_END:
                index = dev_count
                dev_count += 1
            else:
                val_ids[val_count] = record_id
                index = DEV_ROWS + val_count
                val_count += 1
            x[index] = transaction_features(row)
            y[index] = int(float(row["Class"]))
    if (dev_count, val_count) != (DEV_ROWS, VAL_ROWS):
        raise ValueError("Los tamaños de las ventanas difieren de la auditoría.")
    dev_y, val_y = y[:DEV_ROWS], y[DEV_ROWS:]
    if (int(dev_y.sum()), int(val_y.sum())) != (DEV_FRAUDS, VAL_FRAUDS):
        raise ValueError("Los fraudes por ventana difieren de la auditoría.")
    return x[:DEV_ROWS], dev_y, x[DEV_ROWS:], val_y, val_ids


def run(csv_path, out_dir, k):
    if not 1 <= k <= VAL_ROWS:
        raise ValueError(f"El cupo debe estar entre 1 y {VAL_ROWS}.")
    x_dev, y_dev, x_val, y_val, row_ids = load_windows(csv_path)
    model = build_logistic_baseline()
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        model.fit(x_dev, y_dev)
    scores = model.predict_proba(x_val)[:, 1]
    # Desempate reproducible por número de registro en el CSV auditado.
    rank = np.lexsort((row_ids, -scores))
    selected = rank[:k]
    positives = int(y_val.sum())
    tp = int(y_val[selected].sum())
    fp = k - tp
    amounts = x_val[:, FEATURE_COLUMNS.index("Amount")]
    fraud_amount = float(amounts[y_val == 1].sum())
    captured = float(amounts[selected][y_val[selected] == 1].sum())
    metrics = {
        "average_precision": float(average_precision_score(y_val, scores)),
        "prevalencia_validacion": float(y_val.mean()),
        "cupo": k,
        "fraudes_detectados": tp,
        "falsos_positivos": fp,
        "precision_at_k": tp / k,
        "recall_at_k": tp / positives,
        "fp_por_mil_legitimas": 1000 * fp / (len(y_val) - positives),
        "cobertura_importe_fraudulento": captured / fraud_amount if fraud_amount else None,
    }
    report = {
        "sha256_csv": CSV_SHA256,
        "version_sklearn": sklearn.__version__,
        "modelo": "StandardScaler + LogisticRegression(C=1, solver=lbfgs, max_iter=1000)",
        "columnas": list(FEATURE_COLUMNS),
        "desarrollo": {"time_max": DEV_END, "filas": len(y_dev), "fraudes": int(y_dev.sum())},
        "validacion": {"time_max": VAL_END, "filas": len(y_val), "fraudes": positives},
        "metricas_validacion": metrics,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = out_dir / f"logistica_{stamp}_{uuid4().hex[:8]}"
    with tempfile.TemporaryDirectory(dir=out_dir) as temporary:
        stage = Path(temporary) / "resultado"
        stage.mkdir()
        joblib.dump(model, stage / "modelo.joblib")
        (stage / "resumen.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        with (stage / "scores_validacion.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("registro_csv", "score", "Class", "Amount", "prioridad"))
            for priority, i in enumerate(rank, start=1):
                writer.writerow((row_ids[i], scores[i], y_val[i], amounts[i], priority))
        stage.rename(destination)
    print(f"Desarrollo: {len(y_dev)} transacciones, {int(y_dev.sum())} fraudes")
    print(f"Validación: {len(y_val)} transacciones, {positives} fraudes")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Resultados: {destination}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path("data/raw/creditcard.csv"))
    parser.add_argument("--output", type=Path, default=Path("reports/fraud"))
    parser.add_argument("--top-k", type=int, default=100)
    args = parser.parse_args()
    run(args.csv, args.output, args.top_k)
