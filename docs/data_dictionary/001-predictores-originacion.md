# Diccionario preliminar de predictores de originación · LendingClub

**Ámbito.** Extracto local `Créditos/accepted_2007_to_2018Q4.csv`. Resultados del perfilado realizado en Spyder sobre 87.625 préstamos con identificador único, originados entre 2010 y 2012, con pago completo o castigo observado. Los conteos incluyen 1.001 préstamos de 2010 con etiquetas históricas de política crediticia. Fecha de la auditoría: 29 de noviembre de 2026.

**Uso previsto.** Modelar el castigo durante la vida observada del préstamo. La unidad es el préstamo originado. Las cuatro etiquetas de desenlace consideradas son `Fully Paid`, `Charged Off` y sus dos variantes históricas. La estimación de una PD a 12 meses requiere historia de desempeño o fecha de evento y seguimiento suficientes. Los rangos siguientes describen exclusivamente estas cohortes.

## Campos y decisiones

| Campo | Significado y representación | Evidencia en las cohortes 2010–2012 | Decisión preliminar |
|---|---|---|---|
| `loan_amnt` | Monto del préstamo registrado en la solicitud/listado. Numérico monetario. | 1.000 a 35.000, mediana 10.625, cero faltantes. | Conservar el valor bruto. Confirmar si el monto registrado ya incorporaba ajustes de evaluación al momento de uso previsto. |
| `term` | Plazo contractual en meses. | Dos valores observados: 36 y 60 meses. Cero faltantes. | Conservar el plazo explícito y reportar resultados por plazo. Verificar que el plazo utilizado ya estuviera definido al calcular el score. |
| `annual_inc` | Ingreso anual declarado. Numérico monetario. | Mediana 60.000, p99 de 230.000, máximo 7.141.778, con cero faltantes y cero valores no positivos. | Conservar el dato original. Evaluar cualquier transformación en la muestra de desarrollo. |
| `dti` | Pagos mensuales de deuda en relación con el ingreso mensual declarado, expresados en puntos porcentuales. La descripción de referencia excluye hipoteca y préstamo solicitado. | 0 a 34,99, mediana 15,33, con 159 ceros y cero faltantes. | Preservar la escala. Validar la interpretación de cero y las inclusiones del numerador contra la documentación de esta versión. |
| `emp_length` | Antigüedad laboral declarada, expresada en intervalos de años. | Once categorías informadas desde `< 1 year` hasta `10+ years`, con 3.037 faltantes (3,47 %). | Conservar el texto de origen y representar explícitamente «Sin dato». Mantener la distinción entre un extremo abierto y un valor exacto. |
| `home_ownership` | Situación de vivienda registrada. Categórica nominal. | Cinco categorías observadas, cero faltantes. Véase la distribución por cohorte. | Conservar los cinco rótulos en el dato de origen. Documentar el tratamiento de niveles ausentes en entrenamiento antes de evaluar el modelo. |
| `fico_range_low` | Límite inferior del intervalo FICO registrado en originación. | Límites inferiores observados entre 660 y 845, con cero faltantes. | Candidato para representar FICO en el modelo de referencia. Controlar cobertura, correspondencia y disponibilidad temporal al cambiar de cohorte. |
| `fico_range_high` | Límite superior del mismo intervalo. | Cero faltantes. Cada límite inferior determina un único superior. En 87.617 préstamos la amplitud es 4 y en 8 es 5 (845–850). | Conservar para control de calidad. Omitir del conjunto inicial de predictores cuando ya se use `fico_range_low`. |
| `delinq_2yrs` | Recuento de incidencias de mora de 30 días o más en el historial crediticio durante los dos años previos, según la definición de referencia. | Enteros de 0 a 18, con 76.568 ceros, p99 de 3 y cero faltantes. | Conservar ceros y enteros positivos. Verificar que el informe crediticio usado fuera el disponible al decidir. |

## Distribución de vivienda y máximo de monto observado

| Indicador | 2010 | 2011 | 2012 | Conjunto |
|---|---:|---:|---:|---:|
| Préstamos | 12.537 | 21.721 | 53.367 | 87.625 |
| MORTGAGE | 5.617 | 10.157 | 24.947 | 40.721 |
| RENT | 5.954 | 9.947 | 24.129 | 40.030 |
| OWN | 963 | 1.616 | 4.203 | 6.782 |
| OTHER | 3 | 1 | 46 | 50 |
| NONE | 0 | 0 | 42 | 42 |
| Máximo observado de loan_amnt | 25.000 | 35.000 | 35.000 | 35.000 |
| Préstamos con loan_amnt de 35.000 | 0 | 685 | 1.604 | 2.289 |

`NONE` es un literal observado y su semántica específica está pendiente de respaldo documental. Si el entrenamiento se corta antes de 2012, los 42 casos son un nivel nuevo para ese entrenamiento. `OTHER` sí aparece antes de 2012, con solo cuatro observaciones. El codificador debe prever niveles nuevos y la decisión sobre agrupamiento debe ajustarse usando únicamente los datos de entrenamiento. Los máximos anuales del monto describen la muestra. Una conclusión sobre cambios en las políticas de otorgamiento requiere documentación adicional.

## Controles para el diseño del modelo

- Registrar por predictor el instante en que se conoce la información. Para cada decisión distinguir solicitud, consulta de buró, condiciones aprobadas y seguimiento. Preservar la trazabilidad hasta el diccionario de la versión utilizada.
- Reservar `loan_status` para construir el desenlace. Los pagos, las recuperaciones y las actualizaciones de FICO posteriores a la originación pertenecen al seguimiento.
- Conservar las nueve columnas en la fuente y considerar ocho predictores para la línea base tras la revisión temporal. La selección definitiva, los cortes y las transformaciones se fijan dentro del desarrollo.
- Repetir estos controles al ampliar la población o incorporar otra cosecha. Los hallazgos descriptivos de 2010–2012 no validan automáticamente su extrapolación.

**Referencias de trabajo.** Los conteos y rangos provienen de las celdas 1.8–1.13 ejecutadas sobre el extracto local. Las definiciones públicas sirven como referencia para el cotejo con la documentación de la versión descargada. [Diccionario de variables de LendingClub reproducido para análisis](https://github.com/michelkana/lendingclub/blob/master/CS109aLendingClub_Data.md) · [Apéndice académico de definiciones de variables](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2024-Lisbon/papers/Fangetal.2023P2PLending_Fullpaper.pdf)
