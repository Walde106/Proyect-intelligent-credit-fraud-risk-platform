# Intelligent Credit & Fraud Risk Management Platform

ICFRM reúne evaluación retrospectiva del riesgo de crédito, deterioro bajo NIIF 9, simulación de cartera, fraude transaccional y pricing ajustado por riesgo. El proyecto permite seguir una cifra desde el informe de comité hasta los datos, supuestos, versión de modelo y corrida que la produjeron.

| Dominio | Origen y alcance | Evidencia |
|---|---|---|
| Crédito | LendingClub, préstamos originados. Se estima el castigo durante la vida observada. Desarrollo 2010, selección 2011 y evaluación retrospectiva 2012. | [Ficha del scorecard WoE](docs/model_cards/002-scorecard-woe.md) · [Decisión scorecard/XGBoost](docs/decisions/004-scorecard-y-xgboost.md) |
| LGD y EAD | Auditoría empírica de saldos y recuperos. Los casos sintéticos ilustran saldos al incumplimiento y flujos que el extracto público no permite reconstruir. | [Análisis de LGD y EAD](notebooks/05_lgd_ead.ipynb) |
| NIIF 9 | Cierre sintético en USD, con asignación de etapas, ponderación de escenarios y conciliación de la previsión. | [Política contable](docs/accounting/politica_deterioro_niif9.md) · [Conciliación](docs/accounting/conciliacion_prevision_niif9.md) · [Alcance argentino](docs/regulatory/alcance_argentino_niif9.md) |
| Cartera y finanzas | Simulación de pérdidas y sensibilidad de capital, RAROC y tasa mínima bajo supuestos explícitos. | [Cartera](notebooks/07_portfolio_simulation.ipynb) · [RAROC y pricing](notebooks/10_raroc_pricing.ipynb) |
| Fraude | Experimento retrospectivo independiente sobre ULB. La política XGBoost de 45 alertas identificó 44 de los 75 fraudes en la ventana de prueba. El ahorro depende de los costos y la eficacia supuestos. | [Evaluación de fraude](notebooks/08_fraud_detection.ipynb) · [Pipeline ULB](scripts/run_fraud_pipeline.py) |
| Gobernanza | Explicabilidad, calibración por plazo, monitoreo por cohorte, registro de modelos y seguimiento por comité. | [Notebook de gobernanza](notebooks/09_model_governance.ipynb) · [Memo para revisión humana](docs/validation/ICFRM_memo_gobernanza_2012.md) |

## Instalación en Windows

Usá Python 3.11 de 64 bits y Git. Ejecutá los comandos en CMD desde la raíz de una copia del repositorio. Para el servicio PostgreSQL y los controles en contenedor se utiliza además Docker Desktop con motor Linux y Docker Compose. Power BI Desktop permite abrir el proyecto de tablero en Windows.

~~~bat
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt -r requirements-api.txt -r requirements-dashboard.txt
.venv\Scripts\python.exe -m pip install --no-deps -e .
.venv\Scripts\python.exe -m pip check
set "PYTHONPATH=%CD%\src;%CD%"
~~~

El resultado esperado de la comprobación de dependencias es `No broken requirements found.`. El lock registra el entorno base de Windows. API y tablero declaran rangos adicionales, y tracking usa un entorno separado. Si usás Spyder, seleccioná el intérprete de esta copia. En una nueva ventana de CMD, volvé a definir las variables necesarias desde la raíz.

### Ejemplo sintético que podés reproducir primero

~~~bat
.venv\Scripts\python.exe scripts\run_ifrs9_pipeline.py
.venv\Scripts\python.exe scripts\run_finance_reference.py
~~~

En el cierre sintético, la previsión final se reconcilia a **USD 488,96**. Para el ejemplo financiero anual, el margen antes de impuestos es USD 150 − 55 − 25 − 20 = **USD 50**. Con capital económico asignado de USD 200, el RAROC es **25 %**. Ambos ejemplos tienen sus propios datos y supuestos.

## Reconstrucción del lote integrado

### 1. Preparar el crédito y el registro

Para el análisis empírico necesitás una copia autorizada del extracto de préstamos aceptados. Definí la ruta de la carpeta que contiene `Créditos\accepted_2007_to_2018Q4.csv`, conservando la tilde y el CSV descomprimido. Reemplazá la ruta de ejemplo por la de tu equipo. El proyecto identifica la fuente y la muestra mediante sus manifiestos. [Fuente aceptada](docs/data_dictionary/002-fuente-lendingclub-accepted.json) · [Muestra 2010–2012](docs/data_dictionary/003-muestra-lendingclub-2010-2012.json)

~~~bat
set "ICFRM_FUENTE=D:\Datos\Datasets"
.venv\Scripts\python.exe scripts\run_credit_pipeline.py
.venv\Scripts\python.exe scripts\run_credit_challenger.py
.venv\Scripts\python.exe scripts\audit_scorecard_fairness.py
.venv\Scripts\python.exe scripts\audit_scorecard_drift.py
.venv\Scripts\python.exe scripts\register_credit_models.py
~~~

Ejecutá las líneas en orden. Si una falla, revisá su salida antes de continuar. El registro incorpora la auditoría de explicabilidad y concilia la evidencia de ambos modelos. En 2012 se evaluaron **53.367 préstamos** con **8.644 castigos**. El scorecard WoE obtuvo AUC **0,6515** y Brier **0,1309**. XGBoost obtuvo **0,6573** y **0,1301**, respectivamente. La decisión 004 mantuvo el scorecard como referencia interpretable y XGBoost como challenger. El seguimiento registró cero alertas en 2011 y cinco en 2012.

El experimento logístico inicial se puede reproducir con `.venv\Scripts\python.exe scripts\FASE_1.py`. Su AUC 2012 fue 0,6528 y su Brier fue 0,1303. En los 42 préstamos con la categoría de vivienda `NONE`, nueva respecto de 2010, todos sus indicadores de vivienda quedaron en cero. [Ficha de la logística inicial](docs/model_cards/001-logistica-castigo-lendingclub.md)

### 2. Ejecutar el lote

~~~bat
.venv\Scripts\python.exe scripts\run_all.py --plan
.venv\Scripts\python.exe scripts\run_all.py
~~~

Se espera `ok` en crédito, NIIF 9, cartera, finanzas e informes, seguido de `Estado: completada`. Cada corrida crea su propio directorio en `outputs/runs/`. Allí quedan el manifiesto, los logs por etapa y los resultados de la corrida. El paso de crédito comprueba la paridad entre API y scoring por lote. Para repetir esa comprobación por separado, ejecutá `.venv\Scripts\python.exe scripts\check_scorecard_api.py`.

El pipeline ULB de fraude utiliza su propia fuente, ventanas temporales y política de alertas. Sus resultados se interpretan dentro de las ventanas observadas. [Notebook de fraude](notebooks/08_fraud_detection.ipynb)

### 3. Registrar la corrida en MLflow y DVC

En el primer uso, prepará un entorno dedicado. Si ya existe, reutilizalo. Desde la misma raíz:

~~~bat
set "TRACK=%LOCALAPPDATA%\ICFRM\tracking-venv"
py -3.11 -m venv "%TRACK%"
"%TRACK%\Scripts\python.exe" -m pip install -r requirements-tracking.txt
"%TRACK%\Scripts\python.exe" -m pip check
~~~

Copiá el identificador que imprimió tu corrida completada y reemplazá el valor de ejemplo en la primera línea:

~~~bat
set "LOTE=IDENTIFICADOR_DE_TU_LOTE"
"%TRACK%\Scripts\python.exe" scripts\track_icfrm_run.py --lote "%LOTE%"
~~~

La consola muestra el identificador de MLflow, el puntero DVC del caso financiero anual sintético y el recibo en `outputs/tracking/recibos/`.

## Consultar la API y los tableros

Con el registro reconstruido, iniciá la API local desde la raíz:

~~~bat
.venv\Scripts\python.exe -m uvicorn api.main:crear_app --factory --host 127.0.0.1 --port 8000
~~~

En otra consola CMD, desde la misma raíz:

~~~bat
curl.exe -H "Content-Type: application/json" --data-binary "@examples\scorecard_v1_request.json" http://127.0.0.1:8000/v1/score
~~~

La respuesta identifica el modelo, el registro y el evento. El caso ficticio de ejemplo obtuvo una probabilidad aproximada de **0,13386**. [Solicitud de ejemplo](examples/scorecard_v1_request.json)

Para abrir Streamlit desde la consola con el entorno configurado:

~~~bat
.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py
~~~

La vista de crédito presenta la validación retrospectiva de 2012. En **Cierre NIIF 9 · sintético**, al pasar de los pesos iniciales 0/100/0 a los finales 20/60/20, la previsión pasa de USD 465,78 a USD 488,96. Se mantienen las etapas al cierre para aislar el efecto de los pesos.

Para ver las dos páginas en Power BI Desktop, abrí el [proyecto ICFRM](dashboards/powerbi/ICFRM.pbip) y seleccioná **Actualizar**. Si querés reconstruir su modelo de importación con los agregados de tu registro local, cerrá Desktop, ejecutá `.venv\Scripts\python.exe scripts\prepare_powerbi_dashboard.py` y volvé a abrir el proyecto. Ese comando escribe `ICFRM.SemanticModel/model.bim`.

## Pruebas y evidencia de reproducción

Desde la raíz, con las variables del entorno configuradas:

~~~bat
.venv\Scripts\python.exe -m pytest -q -ra --junitxml=outputs\validation\pytest_integral.xml
"%TRACK%\Scripts\python.exe" -m unittest discover -s tests\integration -p test_tracking_lote.py -v
~~~

En el checkout de referencia `c4adf26`, pytest registró **201 pruebas aprobadas, 1 omitida y 43 subtests aprobados**. La prueba omitida requería tracking y pasó al ejecutar las **6 pruebas** de ese entorno. Se reprodujeron exactamente las probabilidades individuales de los 53.367 préstamos de 2012, con diferencia máxima cero y cero cambios de selección al umbral de 0,15. Los archivos serializados tuvieron huellas distintas. El acta conserva las dos identidades y el recibo del lote. [Acta de reproducción](docs/validation/ICFRM_acta_reproduccion_c4adf26.md)

## PostgreSQL y controles de infraestructura

Para el primer arranque de esta copia, creá el archivo local `.env` desde la raíz si todavía no existe. El modo de creación exclusiva protege el archivo existente.

~~~bat
.venv\Scripts\python.exe -c "import secrets; f=open('.env','x',encoding='utf-8'); f.write('ICFRM_POSTGRES_PASSWORD='+secrets.token_hex(24)+'\nICFRM_POSTGRES_PORT=5432\n'); f.close()"
docker compose config --quiet
docker compose up -d --wait postgres
docker compose ps
.venv\Scripts\python.exe scripts\check_postgres.py
~~~

Se espera un servicio `healthy` y la consulta de conexión a la base `icfrm` como `icfrm_admin`, con resultado 1. La configuración original usa `postgres:17-bookworm`, volumen `postgres_data` y puerto local 5432. Si cambiás el puerto, actualizá `ICFRM_POSTGRES_PORT` en `.env`. Conservá la contraseña asociada al volumen. Podés pausar el servicio con `docker compose stop postgres` y reanudarlo con el comando de arranque anterior. La consulta equivalente dentro del contenedor es:

~~~bat
docker compose exec postgres psql -U icfrm_admin -d icfrm -c "SELECT current_database(), current_user, 1;"
~~~

La comprobación inicial de infraestructura de la versión 0.1.0 registró una prueba del YAML y el control de Ruff en Linux. La reproducción integral documentada arriba corresponde a Windows. Para comprobar el estado de la imagen en tu revisión del repositorio:

~~~bat
.venv\Scripts\python.exe -m ruff check .
docker build -t icfrm-tests:0.1.0 .
docker run --rm icfrm-tests:0.1.0
docker run --rm icfrm-tests:0.1.0 python -m ruff check .
~~~

[Decisión de entorno](docs/decisions/001-entorno-reproducible.md) · [Auditoría de LendingClub](docs/decisions/002-auditoria-lendingclub.md) · [Momento del scoring](docs/decisions/003-momento-del-scoring.md)
