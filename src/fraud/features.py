"""Predictores ULB v1. El orden es idéntico en entrenamiento e inferencia."""

import argparse
import csv
from collections.abc import Mapping
from math import isfinite
from pathlib import Path

FEATURE_COLUMNS = (*(f"V{i}" for i in range(1, 29)), "Amount")


def transaction_features(row: Mapping[str, float | str]) -> tuple[float, ...]:
    """Usa los componentes PCA publicados y el importe disponible en la operación."""
    values = []
    for column in FEATURE_COLUMNS:
        try:
            value = float(row[column])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{column}: se requiere un valor numérico") from exc
        if not isfinite(value):
            raise ValueError(f"{column}: se requiere un valor finito")
        if column == "Amount" and value < 0:
            raise ValueError("Amount: el importe debe ser mayor o igual a cero")
        values.append(value)
    return tuple(values)


def check_csv(path: Path) -> int:
    """Verifica los predictores fila por fila sin almacenar una matriz en memoria."""
    count = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames or []
        missing = [name for name in FEATURE_COLUMNS if name not in columns]
        if missing:
            raise ValueError(f"Faltan columnas: {', '.join(missing)}")
        if len(set(columns)) != len(columns):
            raise ValueError("El encabezado contiene nombres duplicados")
        for row in reader:
            try:
                if None in row:
                    raise ValueError("Hay más campos que columnas en el encabezado")
                transaction_features(row)
            except ValueError as exc:
                raise ValueError(f"Línea {reader.line_num}: {exc}") from exc
            count += 1
    if count == 0:
        raise ValueError("El CSV no contiene transacciones")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    args = parser.parse_args()
    try:
        rows = check_csv(args.csv_path)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Transacciones verificadas: {rows}")
    print(f"Predictores por transacción: {len(FEATURE_COLUMNS)} (V1 a V28 y Amount)")
