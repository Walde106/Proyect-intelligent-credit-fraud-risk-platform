"""Desde la raíz del proyecto: python -m scripts.compare_fraud_models --baseline RUTA."""

import argparse
import csv
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import catboost
import numpy as np
import sklearn
import xgboost
from sklearn.metrics import average_precision_score

from scripts.run_fraud_pipeline import CSV_SHA256, load_windows
from src.fraud.features import FEATURE_COLUMNS

K = 100
SEED = 42


def baseline_scores(folder, ids, y, amounts):
    """Alinea el score ya obtenido con el registro original, incluso si hay empates."""
    report = json.loads((folder / "resumen.json").read_text(encoding="utf-8"))
    if report["sha256_csv"] != CSV_SHA256 or report["columnas"] != list(FEATURE_COLUMNS):
        raise ValueError("La referencia y la corrida actual difieren en CSV o predictores.")
    positions = {row_id: i for i, row_id in enumerate(ids)}
    scores = np.full(len(ids), np.nan)
    with (folder / "scores_validacion.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            i = positions.pop(int(row["registro_csv"]), None)
            if i is None or int(row["Class"]) != y[i] or float(row["Amount"]) != amounts[i]:
                raise ValueError("Discrepancia en los registros de validación de la referencia.")
            scores[i] = float(row["score"])
    if positions or not np.isfinite(scores).all():
        raise ValueError("La referencia tiene scores faltantes o no finitos.")
    return scores


def evaluate(scores, ids, y, amounts, reference_ids):
    if not np.isfinite(scores).all():
        raise ValueError("Hay scores no finitos.")
    selected = np.lexsort((ids, -scores))[:K]
    detected = selected[y[selected] == 1]
    tp = len(detected)
    positives = int(y.sum())
    total_amount = amounts[y == 1].sum()
    matched = set(ids[detected])
    metrics = {
        "ap": float(average_precision_score(y, scores)),
        "fraudes": tp,
        "fp": K - tp,
        "precision": tp / K,
        "recall": tp / positives,
        "fp_por_mil_legitimas": 1000 * (K - tp) / (len(y) - positives),
        "cobertura_importe": float(amounts[detected].sum() / total_amount) if total_amount else None,
        "ganados_vs_logistica": len(matched - reference_ids),
        "perdidos_vs_logistica": len(reference_ids - matched),
    }
    return metrics, matched


def compare(csv_path, baseline, output):
    x_train, y_train, x_val, y_val, ids = load_windows(csv_path)
    amounts = x_val[:, FEATURE_COLUMNS.index("Amount")]
    scores = {"logistica": baseline_scores(baseline, ids, y_val, amounts)}
    models = {
        "xgboost": xgboost.XGBClassifier(
            n_estimators=250, max_depth=4, learning_rate=0.05, tree_method="hist",
            objective="binary:logistic", eval_metric="logloss", random_state=SEED, n_jobs=4,
        ),
        "catboost": catboost.CatBoostClassifier(
            iterations=250, depth=4, learning_rate=0.05, loss_function="Logloss",
            random_seed=SEED, thread_count=4, verbose=False, allow_writing_files=False,
        ),
    }
    metrics = {}
    ref_ids = set()
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = output / f"comparacion_{stamp}_{uuid4().hex[:8]}"
    with tempfile.TemporaryDirectory(dir=output) as temp:
        stage = Path(temp) / "corrida"
        stage.mkdir()
        for name in ("logistica", "xgboost", "catboost"):
            if name in models:
                print(f"Entrenando {name} en desarrollo...", flush=True)
                model = models[name].fit(x_train, y_train)
                scores[name] = model.predict_proba(x_val)[:, 1].astype(np.float64)
                extension = ".json" if name == "xgboost" else ".cbm"
                model.save_model(str(stage / (name + extension)))
            result, detected = evaluate(scores[name], ids, y_val, amounts, ref_ids)
            if name == "logistica":
                ref_ids = detected
                result["ganados_vs_logistica"] = 0
            metrics[name] = result
        report = {
            "sha256_csv": CSV_SHA256, "referencia": str(baseline), "cupo": K,
            "semilla": SEED, "columnas": list(FEATURE_COLUMNS),
            "versiones": {"xgboost": xgboost.__version__, "catboost": catboost.__version__,
                          "scikit-learn": sklearn.__version__},
            "validacion": metrics,
        }
        (stage / "comparacion.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        with (stage / "scores_validacion.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["registro_csv", "Class", "Amount", *scores])
            writer.writerows(zip(ids, y_val, amounts, *scores.values(), strict=True))
        stage.rename(destination)
    for name, result in metrics.items():
        print(f"{name}: {json.dumps(result, ensure_ascii=False)}")
    print(f"Resultados: {destination}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="Carpeta de salida del 7.3")
    parser.add_argument("--csv", type=Path, default=Path("data/raw/creditcard.csv"))
    parser.add_argument("--output", type=Path, default=Path("reports/fraud"))
    args = parser.parse_args()
    compare(args.csv, args.baseline, args.output)
