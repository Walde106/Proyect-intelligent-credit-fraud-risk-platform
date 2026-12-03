# ICFRM · Acta de reproducción del commit c4adf26

**Fecha:** 3 de diciembre de 2026  
**Copia de trabajo:** `ICFRM-repro-9` en Windows, Python 3.11  
**Lote reproducido:** `20261203T223509Z_3f94530b`

## Resultado

El checkout reprodujo el lote operativo de cinco etapas y las predicciones del scorecard para los 53.367 préstamos con desenlace de la cohorte 2012. Las pruebas de la suite integral y de la integración de tracking se ejecutaron desde ese checkout. La evidencia procede de las salidas de consola de la ejecución local.

| Control | Resultado |
|---|---|
| Suite integral en el entorno de reproducción | 201 pruebas aprobadas, 43 subtests aprobados y 1 prueba omitida por requerir el entorno de tracking. Tiempo de 8,37 s. |
| Suite de tracking en el entorno dedicado | 6 de 6 pruebas aprobadas en 24,348 s, incluida la integración real con reintento que se omitió en la suite integral. |
| Orquestación | Crédito, NIIF 9, cartera, finanzas e informes terminaron con estado `ok`. El manifiesto informó `completada`. Fraude ULB tiene su propio pipeline. |
| Comparación individual | 53.367 probabilidades iguales, diferencia absoluta máxima de 0 y 0 cambios de selección al aplicar la regla `p < 0,15`. |
| Parámetros de scoring | Coincidieron el orden de predictores, las reglas WoE, los coeficientes y el intercepto. |
| Monitoreo | Se reprodujeron 0 alertas en 2011 y 5 en 2012. En los JSON de equidad y deriva, el único campo con distinto valor fue `modelo_sha256`. |

## Identidad de los artefactos

| Archivo | SHA-256 original | SHA-256 del checkout reproducido |
|---|---|---|
| `scorecard.pkl` | `e9be2b0f9d67511092851e52a5575fb8ac665364557a357ae61fb0c61cd71b1f` | `10f24e9890565e2e62da62e7aea043e2e3a14a6d239334fe66fa3001dc94d97c` |
| `model_registry.json` | `b9af1f780e1179e5b9003dea487e7bee1bb863804369ae088588f6de2cdd6245` | `68dd79de4758cbdb390b387470e793305a890ccdd55deaddf01ae5fcb617df2a` |

El manifiesto de la muestra y el documento de decisión 004 coincidieron al normalizar los finales de línea. Las dos copias del scorecard tienen representaciones binarias distintas. La equivalencia predictiva exacta quedó comprobada para la cohorte 2012 bajo el mismo código de scoring.

## Evidencia en el checkout

- Resultado de pytest en `outputs/validation/pytest_integral.xml`.
- Manifiesto del lote en `outputs/runs/20261203T223509Z_3f94530b/manifiesto.json`.
- Registro de modelos en `outputs/metrics/governance_v1/model_registry.json`.

## Cierre de trazabilidad

El 3 de diciembre de 2026 se registró el lote reproducido `20261203T223509Z_3f94530b` con el entorno dedicado de tracking. La consola informó los siguientes identificadores y rutas relativas a `ICFRM-repro-9`.

| Evidencia | Identificador o ruta |
|---|---|
| Ejecución de MLflow | `677151cf944f4178a3030e5cf3222db7` |
| Puntero DVC del caso financiero anual sintético | `outputs/tracking/dvc/20261203T223509Z_3f94530b/caso_anual.json.dvc` |
| Recibo de tracking del lote | `outputs/tracking/recibos/20261203T223509Z_3f94530b.json` |
