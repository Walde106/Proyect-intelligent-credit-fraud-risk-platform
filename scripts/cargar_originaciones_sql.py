"""Inicializar las tablas o cargar un lote de originaciones desde un CSV UTF-8."""

import argparse
from pathlib import Path

from check_postgres import conectar
from data.originaciones_sql import cargar, inicializar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    acciones = parser.add_subparsers(dest="accion", required=True)
    acciones.add_parser("inicializar")
    ingreso = acciones.add_parser("cargar")
    ingreso.add_argument("--lote", required=True)
    ingreso.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()

    with conectar() as conexion:
        if args.accion == "inicializar":
            inicializar(conexion)
            print("Esquema de originaciones listo.")
            return
        nuevo = cargar(conexion, args.lote, args.csv.read_bytes())
    estado = "insertado" if nuevo else "ya registrado con el mismo contenido"
    print(f"Lote {args.lote}: {estado}.")


if __name__ == "__main__":
    main()
