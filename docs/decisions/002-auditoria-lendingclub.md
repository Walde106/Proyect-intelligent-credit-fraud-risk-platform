# Auditoría inicial de los préstamos aceptados de LendingClub

**Fuente:** `Créditos/accepted_2007_to_2018Q4.csv`.  
**Evidencia:** salidas de Spyder sobre el extracto analizado, 29 de noviembre de 2026.  
**Unidad de análisis:** un préstamo por identificador numérico de la fuente.

## Conciliación y decisión de limpieza

De las 2.260.701 filas y 151 columnas del CSV, 2.260.668 filas tienen un identificador numérico único y un monto informado. En las otras 33, solo contiene información el campo `id`. Hay 32 líneas «Total amount funded in policy code …» (16 del código 1 y 16 del código 2) y una línea «Loans that do not meet the credit policy».

Excluir del universo de préstamos las líneas cuyo único campo informado es `id` y cuyo texto coincide con uno de esos patrones documentados. Conservar los registros originales en la fuente. Retener para revisión cualquier patrón inesperado en futuras versiones. Esta decisión sobre filas administrativas es independiente de la política de inclusión de los 2.749 préstamos con identificador válido y estado histórico de política crediticia.

## Distribución original de estados

| Estado del préstamo al corte | Préstamos |
|---|---:|
| `Fully Paid` | 1.076.751 |
| `Current` | 878.317 |
| `Charged Off` | 268.559 |
| `Late (31-120 days)` | 21.467 |
| `In Grace Period` | 8.436 |
| `Late (16-30 days)` | 4.349 |
| `Does not meet the credit policy. Status:Fully Paid` | 1.988 |
| `Does not meet the credit policy. Status:Charged Off` | 761 |
| `Default` | 40 |
| **Total** | **2.260.668** |

Para evaluar la cobertura de desenlaces, definir como pago completo o castigo explícito las dos etiquetas ordinarias y sus dos variantes históricas. Esto comprende 1.348.059 préstamos. Los 912.609 restantes incluyen 40 con estado literal `Default`. Su tratamiento para un eventual modelo depende de cómo se defina el evento. Conservar las nueve etiquetas y mantener identificable el segmento histórico.

## Estado Current por cohorte de fondeo

`issue_d` presenta cobertura completa, desde junio de 2007 hasta diciembre de 2018. Los porcentajes usan el total de préstamos de cada año como denominador. La columna de castigos cuenta solo el estado exacto `Charged Off`.

| Año | Préstamos | Current | Current (%) | Charged Off exacto |
|---|---:|---:|---:|---:|
| 2007 | 603 | 0 | 0,00 | 45 |
| 2008 | 2.393 | 0 | 0,00 | 247 |
| 2009 | 5.281 | 0 | 0,00 | 594 |
| 2010 | 12.537 | 0 | 0,00 | 1.487 |
| 2011 | 21.721 | 0 | 0,00 | 3.297 |
| 2012 | 53.367 | 0 | 0,00 | 8.644 |
| 2013 | 134.814 | 6 | 0,00 | 21.024 |
| 2014 | 235.629 | 11.919 | 5,06 | 41.161 |
| 2015 | 421.095 | 43.299 | 10,28 | 75.803 |
| 2016 | 434.407 | 134.061 | 30,86 | 68.242 |
| 2017 | 443.579 | 261.851 | 59,03 | 39.148 |
| 2018 | 495.242 | 427.181 | 86,26 | 8.867 |

En 2013 hay seis préstamos corrientes, aunque el porcentaje redondeado a dos decimales es 0,00 %. En 2018 el 86,26 % figura como corriente. La proporción de resultados finales observables varía por cohorte y puede depender del plazo contractual.

## Alcance de la evidencia

La proporción de castigos observada en el extracto describe el estado registrado al corte. El mes de último fondeo identifica el final del período de originación. Quedan por acreditar la fecha de observación del extracto y la fecha o historia del primer incumplimiento según la definición elegida. Para una PD a 12 meses también debe establecerse el seguimiento que permite clasificar cada operación durante ese horizonte.

El siguiente control compara el porcentaje de pagos completos o castigos explícitos por año de fondeo y plazo contractual. La selección de cohortes, la política para préstamos históricos y la definición del objetivo se documentarán después de ese control.
