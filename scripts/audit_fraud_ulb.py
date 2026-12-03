"""Audita el CSV ULB desde la raíz del proyecto. Solo requiere Python 3.11."""
import argparse
import csv
import gzip
import hashlib
import io
import math
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from zipfile import BadZipFile, ZipFile

FIELDS = ["Time", *(f"V{i}" for i in range(1, 29)), "Amount", "Class"]
WINDOWS = ("Desarrollo", "Validación", "Prueba")


@contextmanager
def open_source(path, member):
    if member is not None:
        with ZipFile(path) as archive, archive.open(member) as stream:
            yield stream
    else:
        opener = gzip.open if path.suffix.lower() == ".gz" else open
        with opener(path, "rb") as stream:
            yield stream


def candidates(path):
    paths = sorted(path.rglob("*")) if path.is_dir() else [path]
    for item in paths:
        if not item.is_file():
            continue
        if item.suffix.lower() == ".zip":
            with ZipFile(item) as archive:
                for entry in archive.infolist():
                    if entry.filename.lower().endswith(".csv") and not entry.is_dir():
                        yield item, entry.filename
        elif item.name.lower().endswith((".csv", ".csv.gz")):
            yield item, None


def identifier(source):
    path, member = source
    return str(path) if member is None else f"{path} [{member}]"


def locate(path, member):
    if not path.exists():
        raise ValueError(f"No existe la ruta {path}")
    matches = []
    for source in candidates(path):
        if member is not None and source[1] != member:
            continue
        with open_source(*source) as stream:
            first = stream.readline(16384)
        try:
            header = next(csv.reader([first.decode("utf-8-sig")]))
        except (UnicodeDecodeError, csv.Error, StopIteration):
            continue
        if len(header) == len(FIELDS) and set(header) == set(FIELDS):
            matches.append(source)
    if not matches:
        raise ValueError("No se encontró el esquema ULB en CSV, CSV.GZ o ZIP. "
                         "Revisá los nombres y el encabezado del dataset.")
    if len(matches) > 1:
        names = "\n".join(map(identifier, matches))
        raise ValueError(f"Hay varias copias:\n{names}\nIndicá el archivo como argumento "
                         "y, si es necesario, --member con el nombre interno del CSV.")
    return matches[0]


def counts_by_time(source):
    observations = Counter()
    positives = Counter()
    with open_source(*source) as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with open_source(*source) as stream, io.TextIOWrapper(stream, encoding="utf-8-sig", newline="") as txt:
        reader = csv.reader(txt, strict=True)
        header = next(reader)
        indices = [header.index(field) for field in FIELDS]
        for row in reader:
            try:
                if len(row) != len(FIELDS):
                    raise ValueError("cantidad de campos incorrecta")
                values = [float(row[i]) for i in indices]
                if not all(map(math.isfinite, values)):
                    raise ValueError("valor no finito")
                time, amount, label = values[0], values[-2], values[-1]
                if time < 0 or amount < 0 or label not in (0, 1):
                    raise ValueError("Time, Amount o Class fuera de dominio")
            except ValueError as exc:
                raise ValueError(f"Línea {reader.line_num}: {exc}") from exc
            observations[time] += 1
            positives[time] += int(label)
    return observations, positives, digest


def report(source):
    observations, positives, digest = counts_by_time(source)
    total = observations.total()
    if not total:
        raise ValueError("CSV sin transacciones.")
    fraud = positives.total()
    print(f"Origen: {identifier(source)}\nSHA-256 del CSV descomprimido: {digest}")
    print(f"Transacciones: {total} | Fraudes: {fraud} | Prevalencia: {100 * fraud / total:.4f}%")
    print(f"Tiempo observado: {min(observations):g} a {max(observations):g} segundos "
          f"({(max(observations) - min(observations)) / 3600:.2f} horas entre extremos)")
    print("Referencia ULB (284807 filas, 492 fraudes):",
          "coincide" if (total, fraud) == (284807, 492) else "difiere; revisar la procedencia")
    print("\nVentana | Time desde..hasta (s) | Transacciones | Fraudes | Prevalencia")
    groups = [[] for _ in WINDOWS]
    seen = 0
    for time in sorted(observations):
        # El bloque empatado pertenece a la ventana donde cae su primera fila.
        group = 0 if seen * 100 < total * 60 else 1 if seen * 100 < total * 80 else 2
        groups[group].append(time)
        seen += observations[time]
    for name, times in zip(WINDOWS, groups, strict=True):
        if not times:
            print(f"{name} | vacía | 0 | 0 | sin estimación")
            continue
        n = sum(observations[t] for t in times)
        k = sum(positives[t] for t in times)
        print(f"{name} | {times[0]:g}..{times[-1]:g} | {n} | {k} | {100 * k / n:.4f}%")
        if k == 0:
            print(f"  {name}: sin fraudes observados para evaluar la detección.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="data/raw", type=Path)
    parser.add_argument("--member", help="Nombre interno exacto del CSV en un ZIP.")
    args = parser.parse_args()
    try:
        report(locate(args.path, args.member))
    except (OSError, ValueError, csv.Error, BadZipFile, RuntimeError, EOFError) as exc:
        sys.exit(f"Auditoría interrumpida: {exc}")


if __name__ == "__main__":
    main()
