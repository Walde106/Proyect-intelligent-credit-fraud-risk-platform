# Regresión logística de castigo de préstamos · LendingClub

**Corte documental:** 29 de noviembre de 2026. **Uso:** referencia exploratoria del proyecto ICFRM. **Evidencia:** salidas de Spyder de los pasos 1.16–1.20, incluidas las ejecuciones posteriores a la corrección del tratamiento de categorías nuevas.

## Población, objetivo y momento del score

87.625 préstamos originados en 2010–2012, con desenlace observado de pago completo o castigo. La etiqueta positiva corresponde a castigo durante la vida observada, incluidas las etiquetas históricas con ese desenlace. El horizonte depende del préstamo. No se ha fechado el primer incumplimiento para estimar una PD a doce meses. Las solicitudes rechazadas están fuera del universo evaluado.

Se supone que la entidad calcula el score tras consultar la información crediticia y fijar monto y plazo, antes del fondeo. El extracto aporta el mes de fondeo y el estado observado. La disponibilidad histórica exacta de los predictores y la maduración de las etiquetas en cada fecha de entrenamiento siguen pendientes de acreditación.

## Diseño del experimento

| Cohorte | Uso | Préstamos | Castigos |
|---|---|---:|---:|
| 2010 | Ajuste de transformaciones, modelo y cortes de bandas | 12.537 | 1.757 |
| 2011 | Comparación de especificaciones y selección | 21.721 | 3.297 |
| 2012 | Evaluación retrospectiva de la especificación seleccionada | 53.367 | 8.644 |

La especificación básica usa `annual_inc`, `emp_length`, `home_ownership`, `dti`, `delinq_2yrs` y `fico_range_low`. La seleccionada agrega `loan_amnt` y `term`. Se estandarizaron las numéricas con parámetros de 2010 y se crearon indicadores de categorías con el vocabulario de desarrollo. El marcador «(sin dato)» tiene indicador propio. Un nivel nuevo produce ceros en el bloque de su variable. Las matrices tienen 21 y 25 columnas respectivamente.

Estimador: `LogisticRegression(solver="lbfgs", C=1.0, max_iter=2000)`, con scikit-learn 1.9.1. La referencia constante utiliza la frecuencia observada de castigo de 2010. La selección utilizó 2011. Las tasas agregadas de la cohorte 2012 ya se habían explorado antes de la evaluación. Los resultados miden transporte retrospectivo entre cosechas.

## Resultados registrados

| Cohorte / modelo | AUC-ROC | AP | Brier | Log loss | Estimado (%) | Observado (%) | Sesgo (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2011 · Constante | 0,5000 | 0,1518 | 0,1289 | 0,4263 | 14,0145 | 15,1789 | −1,1643 |
| 2011 · Básica | 0,6225 | 0,2160 | 0,1259 | 0,4146 | 13,8568 | 15,1789 | −1,3221 |
| 2011 · Con condiciones | 0,6836 | 0,2670 | 0,1218 | 0,3986 | 14,8429 | 15,1789 | −0,3360 |
| 2012 · Con condiciones | 0,6528 | 0,2599 | 0,1303 | 0,4234 | 15,1216 | 16,1973 | −1,0756 |

AP designa la precisión promedio. El sesgo es la tasa estimada menos la observada. Las cifras están redondeadas de forma independiente.

## Calibración con puntos de corte fijos

Los cortes se estimaron sobre las probabilidades del conjunto de desarrollo. Las tasas de castigo observadas aumentaron con la banda en ambas cohortes. En 2012, las diez bandas subestimaron la tasa observada. La mayor brecha se concentró en la banda 8, mientras que la banda 10 quedó a 0,21 pp de la tasa observada.

### 2011

| Banda | Préstamos | Castigos | Estimado (%) | Observado (%) | Sesgo (pp) |
|---:|---:|---:|---:|---:|---:|
| 1 | 2.023 | 69 | 4,37 | 3,41 | 0,96 |
| 2 | 2.015 | 132 | 6,54 | 6,55 | -0,01 |
| 3 | 1.945 | 158 | 8,23 | 8,12 | 0,10 |
| 4 | 2.063 | 208 | 9,86 | 10,08 | -0,22 |
| 5 | 2.031 | 237 | 11,60 | 11,67 | -0,07 |
| 6 | 2.060 | 271 | 13,32 | 13,16 | 0,17 |
| 7 | 2.124 | 356 | 15,19 | 16,76 | -1,57 |
| 8 | 2.064 | 413 | 17,54 | 20,01 | -2,47 |
| 9 | 2.651 | 617 | 22,06 | 23,27 | -1,21 |
| 10 | 2.745 | 836 | 31,36 | 30,46 | 0,90 |

### 2012

| Banda | Préstamos | Castigos | Estimado (%) | Observado (%) | Sesgo (pp) |
|---:|---:|---:|---:|---:|---:|
| 1 | 3.056 | 158 | 4,19 | 5,17 | -0,98 |
| 2 | 3.233 | 228 | 6,55 | 7,05 | -0,50 |
| 3 | 4.022 | 363 | 8,26 | 9,03 | -0,77 |
| 4 | 5.246 | 559 | 9,90 | 10,66 | -0,76 |
| 5 | 6.277 | 810 | 11,61 | 12,90 | -1,29 |
| 6 | 6.570 | 920 | 13,33 | 14,00 | -0,67 |
| 7 | 7.131 | 1.172 | 15,20 | 16,44 | -1,24 |
| 8 | 6.845 | 1.340 | 17,52 | 19,58 | -2,05 |
| 9 | 5.201 | 1.223 | 21,77 | 23,51 | -1,75 |
| 10 | 5.786 | 1.871 | 32,13 | 32,34 | -0,21 |

## Reproducción y límites de uso

La corrida posterior al cambio de pandas reprodujo las dimensiones, los conteos, las diez bandas y las métricas a la precisión publicada. En Spyder se compararon los indicadores de vivienda con los valores de home_ownership para los 53.367 préstamos de 2012, manteniendo el índice de cada fila. En los 53.325 préstamos con un nivel conocido se activó el indicador correspondiente. Los 42 casos con valor literal NONE eran nuevos respecto de 2010 y todos sus indicadores del bloque de vivienda quedaron en cero, conforme a la regla de transformación. El control se completó sobre la misma cohorte y el modelo ya evaluado. La igualdad histórica de todas las probabilidades individuales requeriría disponer de la salida individual anterior al cambio.

### Ejecución desde CMD en Windows

Con las dependencias registradas en el commit `1dcd65f`, la copia versionada del script se ejecutó desde la raíz del repositorio en un proceso de Python iniciado desde CMD:

```bat
.venv-repro\Scripts\python.exe scripts\FASE_1.py
```

En el mismo equipo y con el mismo extracto, la ejecución reprodujo las siete métricas publicadas de 2012 y los conteos y tasas de sus diez bandas, a la precisión mostrada en consola. AUC-ROC fue 0,6528 y Brier fue 0,1303. El control de vivienda se completó para los 53.367 préstamos, incluidos los 42 registros NONE. Esta verificación cubre la reconstrucción del análisis en un proceso nuevo, independiente de las variables en memoria de Spyder.

La especificación queda documentada como referencia para comparaciones posteriores. La evaluación de 2012 ya fue consultada. Una versión recalibrada a partir de sus resultados requiere una muestra independiente para evaluar su generalización.
