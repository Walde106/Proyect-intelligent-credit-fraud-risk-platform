# Intelligent Credit & Fraud Risk Management Platform

Proyecto de gestión de riesgos financieros orientado a estimar riesgo de crédito, medir pérdidas crediticias esperadas bajo NIIF 9 y detectar fraude transaccional. La versión 0.1.0 establece la infraestructura para desarrollar y evaluar esos modelos.

## Estado del proyecto

En esta versión se verificaron la instalación reproducible en Windows, la conexión desde Python a PostgreSQL y la ejecución de la prueba de configuración y de Ruff en un contenedor Linux. El análisis de LendingClub estima el castigo durante la vida observada de un préstamo. La regresión logística se ajustó con la cohorte 2010, se seleccionó en 2011 y se evaluó retrospectivamente en 2012.

## Reproducir la instalación en Windows

Requisitos: Python 3.11 de 64 bits, Git y Docker Desktop con el motor Linux en marcha y Docker Compose disponible. Ejecutá los comandos desde CMD, en la raíz de una copia del repositorio, donde están `pyproject.toml` y `docker-compose.yml`.

### 1. Crear el entorno de Python

Para una copia nueva, ejecutá los siguientes comandos. Si el lanzador `py` no encuentra la versión 3.11, en la primera línea reemplazá `py -3.11` por la ruta completa al `python.exe` de esa versión, entre comillas.

```bat
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.venv\Scripts\python.exe -m pip install --no-deps -e .
.venv\Scripts\python.exe -m pip check
```

El resultado esperado es `No broken requirements found.`. El archivo `requirements-lock.txt` registra las versiones instaladas en Windows. Si usás Spyder, seleccioná como intérprete el archivo `.venv\Scripts\python.exe` de esta copia del proyecto.

### 2. Configurar PostgreSQL en el primer arranque

La plantilla `.env.example` contiene los nombres de las variables de conexión. Antes de iniciar PostgreSQL por primera vez, creá un archivo local `.env` con una contraseña aleatoria. El siguiente comando se ejecuta en una sola línea y usa creación exclusiva para proteger un archivo existente. Si ya configuraste esta copia, conservá su `.env` y continuá con el arranque.

```bat
.venv\Scripts\python.exe -c "import secrets; f=open('.env','x',encoding='utf-8'); f.write('ICFRM_POSTGRES_PASSWORD='+secrets.token_hex(24)+'\nICFRM_POSTGRES_PORT=5432\n'); f.close()"
```

La base se llama `icfrm`, el usuario de desarrollo es `icfrm_admin` y el servicio se publica en `127.0.0.1:5432`. Si el puerto está ocupado, elegí uno libre en `ICFRM_POSTGRES_PORT` dentro de `.env`. Compose y el script de conexión leen ese valor. Git excluye `.env`. Conservá la contraseña asociada al volumen inicializado.

```bat
docker compose config --quiet
docker compose up -d --wait postgres
docker compose ps
```

Comprobá que `postgres` muestra el estado `healthy`. La imagen `postgres:17-bookworm` usa el volumen nombrado `postgres_data`. Para pausar el servicio entre sesiones, ejecutá `docker compose stop postgres`. Para reanudarlo, usá nuevamente `docker compose up -d --wait postgres`.

### 3. Verificar la conexión desde Windows

```bat
.venv\Scripts\python.exe scripts\check_postgres.py
```

Salida esperada:

```text
Base: icfrm | Usuario: icfrm_admin | Prueba: 1
```

Si falla la conexión, consultá primero `docker compose ps`. Para comprobar que la base acepta consultas dentro del contenedor, ejecutá:

```bat
docker compose exec postgres psql -U icfrm_admin -d icfrm -c "SELECT current_database(), current_user, 1;"
```

### 4. Ejecutar los controles en Windows y Linux

En Windows:

```bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check .
```

En un contenedor Linux:

```bat
docker build -t icfrm-tests:0.1.0 .
docker run --rm icfrm-tests:0.1.0
docker run --rm icfrm-tests:0.1.0 python -m ruff check .
```

En la versión 0.1.0, los resultados esperados son `1 passed` y `All checks passed!`. La prueba comprueba que el YAML se lee correctamente y que el nombre del proyecto, la semilla y las rutas coinciden con los valores acordados. Puede ejecutarse con PostgreSQL detenido. La conexión a la base se comprueba en el paso 3.

El Dockerfile parte de una imagen de Python 3.11 sobre Debian y usa las versiones de `requirements-lock.txt` como restricciones al resolver las dependencias de desarrollo en Linux. Reconstruí la imagen después de modificar el código o las pruebas para que la siguiente ejecución incluya los cambios.

## Reproducir el análisis de crédito de LendingClub

El script lee el extracto de préstamos aceptados desde una carpeta externa al repositorio. Para la ejecución desde CMD, definí `ICFRM_FUENTE` con la ruta de la carpeta que contiene la subcarpeta `Créditos`. El script busca el archivo `Créditos\accepted_2007_to_2018Q4.csv` dentro de esa ruta. Conservá la tilde de `Créditos` y usá el CSV descomprimido.

Desde la raíz del repositorio, reemplazá la carpeta de ejemplo por la de tu equipo y ejecutá las dos líneas en la misma ventana de CMD. El comando usa el entorno creado en el paso 1.

```bat
set "ICFRM_FUENTE=D:\Datos\Datasets"
.venv\Scripts\python.exe scripts\FASE_1.py
```

Para repetir la verificación con el segundo entorno ya preparado, usá, en la misma ventana:

```bat
.venv-repro\Scripts\python.exe scripts\FASE_1.py
```

La salida de referencia en 2012 comprende 53.367 préstamos y 8.644 castigos. El AUC-ROC fue 0,6528 y el Brier fue 0,1303. En los 42 préstamos con la categoría de vivienda `NONE`, nueva respecto de 2010, todos los indicadores de vivienda quedaron en cero. Las métricas por cohorte y por banda están en la [ficha del modelo](docs/model_cards/001-logistica-castigo-lendingclub.md).

## Archivos de referencia

| Archivo | Función |
|---|---|
| `pyproject.toml` y `requirements-lock.txt` | Dependencias declaradas y versiones del entorno de referencia |
| `configs/config.yaml` | Nombre del proyecto, semilla y rutas relativas |
| `docker-compose.yml` y `.env.example` | Servicio PostgreSQL y plantilla de configuración local |
| `scripts/check_postgres.py` | Consulta de verificación desde Python |
| `tests/unit/test_bootstrap.py` | Prueba de la configuración inicial |
| `Dockerfile` y `.dockerignore` | Construcción de la imagen de pruebas y selección de archivos |
| `docs/decisions/001-entorno-reproducible.md` | Registro de la verificación del entorno en Windows |
