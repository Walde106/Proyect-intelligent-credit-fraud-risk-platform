from pathlib import Path

import psycopg
from dotenv import dotenv_values


def main():
    root = Path(__file__).resolve().parents[1]
    config = dotenv_values(root / ".env")
    password = config.get("ICFRM_POSTGRES_PASSWORD")
    if not password:
        raise SystemExit("Falta ICFRM_POSTGRES_PASSWORD en el archivo .env del proyecto.")

    with psycopg.connect(
        host="127.0.0.1",
        port=int(config.get("ICFRM_POSTGRES_PORT") or 5432),
        dbname="icfrm",
        user="icfrm_admin",
        password=password,
        connect_timeout=5,
    ) as connection:
        row = connection.execute(
            "SELECT current_database(), current_user, 1"
        ).fetchone()
        print(f"Base: {row[0]} | Usuario: {row[1]} | Prueba: {row[2]}")


if __name__ == "__main__":
    main()