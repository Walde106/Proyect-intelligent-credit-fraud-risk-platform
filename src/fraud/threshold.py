"""Selección en validación de una política top-K por lote de la Fase 7."""

import argparse
import csv
import hashlib
import json
import math
import tempfile
from decimal import Decimal
from itertools import combinations
from pathlib import Path
from uuid import uuid4

MODELS = ("logistica", "xgboost", "catboost")
ZERO = Decimal(0)


def read_scores(path):
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            key = int(row["registro_csv"])
            label = int(row["Class"])
            amount = Decimal(row["Amount"])
            scores = {name: float(row[name]) for name in MODELS}
            if key in seen or label not in (0, 1):
                raise ValueError(f"Registro duplicado o clase inválida: {key}")
            if not amount.is_finite() or amount < 0 or not all(map(math.isfinite, scores.values())):
                raise ValueError(f"Importe o score inválido en el registro {key}")
            seen.add(key)
            rows.append((key, label, amount, scores))
    return rows


def cost_curve(model, ranked, cap, total, positives, review, friction, avoidable):
    captured = ZERO
    tp = 0
    for k in range(cap + 1):
        if k:
            _, label, amount, _ = ranked[k - 1]
            tp += label
            captured += label * amount
        fp = k - tp
        # Incluso un fraude revisado conserva la fracción de pérdida no evitable.
        yield {
            "modelo": model, "k": k, "fraudes": tp, "fp": fp, "omitidos": positives - tp,
            "importe_fraudulento_en_alertas": str(captured),
            "costo": str(total - avoidable * captured + review * k + friction * fp),
        }


def select(folder, cap, review, friction, avoidable):
    if any(not x.is_finite() or x < 0 for x in (review, friction, avoidable)) or avoidable > 1:
        raise ValueError("Revisá los costos y la fracción evitable (entre 0 y 1).")
    source = folder / "scores_validacion.csv"
    rows = read_scores(source)
    positives = sum(row[1] for row in rows)
    if (len(rows), positives) != (56958, 57):
        raise ValueError("Los recuentos de validación difieren de la auditoría 7.1.")
    if not 0 <= cap <= len(rows):
        raise ValueError("Capacidad fuera de rango.")
    total = sum((amount for _, label, amount, _ in rows if label), ZERO)
    compare = json.loads((folder / "comparacion.json").read_text(encoding="utf-8"))
    k_prev = compare["cupo"]
    if not 0 <= k_prev <= len(rows):
        raise ValueError("Cupo de la comparación previa fuera de rango.")
    all_costs, best, detected = [], {}, {}
    for name in MODELS:
        ranked = sorted(rows, key=lambda r: (-r[3][name], r[0]))
        detected[name] = {r[0] for r in ranked[:k_prev] if r[1]}
        if len(detected[name]) != compare["validacion"][name]["fraudes"]:
            raise ValueError(f"{name}: el top-{k_prev} difiere de la corrida anterior.")
        curve = list(cost_curve(name, ranked, cap, total, positives, review, friction, avoidable))
        best[name] = min(curve, key=lambda r: (Decimal(r["costo"]), r["k"]))
        all_costs.extend(curve)
    # Para igual costo y cupo conserva el primer modelo según MODELS.
    winner = min(best.values(), key=lambda r: (Decimal(r["costo"]), r["k"]))
    overlap = {f"{a}/{b}": len(detected[a] & detected[b]) for a, b in combinations(MODELS, 2)}
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {
        "version_politica": "top_k_lote_v1", "origen": str(folder), "sha256_scores": digest,
        "sha256_csv_original": compare["sha256_csv"], "capacidad_por_ventana": cap,
        "costo_revision": str(review), "costo_adicional_fp": str(friction),
        "fraccion_evitable": str(avoidable), "costo_sin_alertas": str(total),
        "orden_alertas": "score descendente, registro_csv ascendente",
        "regla_seleccion": "menor costo, menor K, orden logistica/xgboost/catboost",
        "optimo_por_modelo": best, "seleccion": winner,
        "cupo_comparacion_previa": k_prev, "fraudes_comunes_al_cupo_previo": overlap,
    }
    dest = folder / f"politica_{uuid4().hex[:12]}"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "salida"
        stage.mkdir()
        with (stage / "curva_costos.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(all_costs[0]))
            writer.writeheader()
            writer.writerows(all_costs)
        (stage / "politica.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        stage.rename(dest)
    print(f"Fraudes comunes al cupo {k_prev}: {overlap}")
    print(f"Costo sin alertas: {total:.2f}")
    for name, result in best.items():
        print(f"{name}: K={result['k']} | fraudes={result['fraudes']} | FP={result['fp']} "
              f"| costo={Decimal(result['costo']):.2f}")
    print(f"Política seleccionada en validación: {winner['modelo']}, K={winner['k']}")
    print(f"Resultado: {dest}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparacion", type=Path, required=True)
    parser.add_argument("--capacidad", type=int, default=100)
    parser.add_argument("--revision", type=Decimal, default=Decimal("1"))
    parser.add_argument("--adicional-fp", type=Decimal, default=Decimal("2"))
    parser.add_argument("--fraccion-evitable", type=Decimal, default=Decimal("1"))
    args = parser.parse_args()
    select(args.comparacion, args.capacidad, args.revision, args.adicional_fp, args.fraccion_evitable)
