"""Evaluación fuera de tiempo de la política XGBoost seleccionada en el paso 7.5."""
import argparse
import csv
import hashlib
import json
import tempfile
from decimal import Decimal
from pathlib import Path

import numpy as np
import xgboost
from sklearn.metrics import average_precision_score

from src.fraud.features import FEATURE_COLUMNS, transaction_features

START, END = 145249, 172792
OOT_ROWS, OOT_POSITIVES = 56961, 75


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_window(path):
    records, features = [], []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for record_id, row in enumerate(csv.DictReader(stream), 1):
            time = float(row["Time"])
            if START <= time <= END:
                features.append(transaction_features(row))
                label = Decimal(row["Class"])
                if label not in (0, 1):
                    raise ValueError(f"Clase inválida en el registro {record_id}.")
                records.append((record_id, time, Decimal(row["Amount"]), int(label)))
    if len(records) != OOT_ROWS or sum(r[3] for r in records) != OOT_POSITIVES:
        raise ValueError("Las filas o los positivos de prueba difieren de la auditoría 7.1.")
    return records, np.asarray(features, dtype=np.float64)


def evaluate(policy_dir, raw):
    policy_file = policy_dir / "politica.json"
    policy = json.loads(policy_file.read_text(encoding="utf-8"))
    run = policy_dir.parent
    comparison = json.loads((run / "comparacion.json").read_text(encoding="utf-8"))
    chosen = policy["seleccion"]
    k = chosen["k"]
    if policy["version_politica"] != "top_k_lote_v1" or chosen["modelo"] != "xgboost":
        raise ValueError("La evaluación requiere la política top-K de XGBoost del paso 7.5.")
    if not 1 <= k <= min(policy["capacidad_por_ventana"], OOT_ROWS):
        raise ValueError("Cupo de la política inválido para esta evaluación.")
    if list(FEATURE_COLUMNS) != comparison["columnas"]:
        raise ValueError("El orden de los predictores difiere del entrenamiento.")
    if digest(run / "scores_validacion.csv") != policy["sha256_scores"]:
        raise ValueError("La política y la corrida de validación difieren.")
    raw_hash = digest(raw)
    if raw_hash != policy["sha256_csv_original"] or raw_hash != comparison["sha256_csv"]:
        raise ValueError("El CSV difiere de la copia auditada.")
    model_path = run / "xgboost.json"
    model_hash = digest(model_path)
    model = xgboost.XGBClassifier()
    model.load_model(str(model_path))
    records, features = read_window(raw)
    scores = model.predict_proba(features)[:, 1].astype(np.float64)
    if not np.isfinite(scores).all():
        raise ValueError("Se recibieron scores no finitos.")
    rank = sorted(range(len(records)), key=lambda i: (-scores[i], records[i][0]))
    labels = np.array([r[3] for r in records])
    top = rank[:k]
    tp = int(labels[top].sum())
    fp = k - tp
    positives = int(labels.sum())
    total = sum((r[2] for r in records if r[3]), Decimal(0))
    captured = sum((records[i][2] for i in top if labels[i]), Decimal(0))
    review = Decimal(policy["costo_revision"]) * k
    friction = Decimal(policy["costo_adicional_fp"]) * fp
    loss = total - Decimal(policy["fraccion_evitable"]) * captured
    cost = loss + review + friction
    policy_hash = digest(policy_file)
    result = {
        "modelo": chosen["modelo"], "k": k, "ventana_segundos": [START, END],
        "transacciones": len(records), "fraudes": positives, "tp": tp, "fp": fp,
        "fn": positives - tp, "tn": len(records) - positives - fp,
        "average_precision": float(average_precision_score(labels, scores)),
        "precision_at_k": tp / k, "recall_at_k": tp / positives,
        "fp_por_mil_legitimas": 1000 * fp / (len(records) - positives),
        "importe_fraudulento_en_alertas": str(captured),
        "cobertura_importe": float(captured / total) if total else None,
        "costo_sin_alertas": str(total), "perdida_residual_simulada": str(loss),
        "costo_revisiones": str(review), "costo_adicional_fp": str(friction),
        "costo_politica": str(cost), "ahorro_simulado": str(total - cost),
        "version_politica": policy["version_politica"], "sha256_politica": policy_hash,
        "sha256_modelo": model_hash, "sha256_csv": raw_hash, "version_xgboost": xgboost.__version__,
    }
    dest = policy_dir / "prueba_final"
    if dest.exists():
        existing = json.loads((dest / "resumen.json").read_text(encoding="utf-8"))
        if existing != result or not (dest / "decisiones.csv").is_file():
            raise ValueError("La evaluación previa difiere o está incompleta. Revisá prueba_final.")
    else:
        with tempfile.TemporaryDirectory(dir=policy_dir) as tmp:
            stage = Path(tmp) / "salida"
            stage.mkdir()
            with (stage / "decisiones.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(("registro_csv", "Time", "Amount", "score", "prioridad", "accion",
                                 "motivo", "regla", "version_politica", "sha256_politica", "Class_observada"))
                for priority, i in enumerate(rank, 1):
                    record_id, time, amount, label = records[i]
                    flagged = priority <= k
                    writer.writerow((record_id, time, amount, scores[i], priority,
                                     "revisar" if flagged else "sin_revision",
                                     "dentro_del_cupo" if flagged else "fuera_del_cupo",
                                     f"top_{k}_por_lote", policy["version_politica"], policy_hash, label))
            (stage / "resumen.json").write_text(
                json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            stage.rename(dest)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Resultado: {dest}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--politica", type=Path, required=True, help="Carpeta con politica.json")
    parser.add_argument("--csv", type=Path, default=Path("data/raw/creditcard.csv"))
    args = parser.parse_args()
    evaluate(args.politica, args.csv)
