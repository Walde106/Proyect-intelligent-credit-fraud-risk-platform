# Conciliación mensual de la previsión por pérdidas crediticias

## Qué se compara

El auxiliar conserva, por préstamo, cartera, moneda y etapa, la previsión de apertura y la ECL contable calculada independientemente al cierre. El registro de movimientos explica la variación en el período abierto por la izquierda y cerrado por la derecha. El mayor simulado aporta dos saldos independientes por cartera, moneda y etapa. Las cuentas correctoras se presentan con signo positivo acreedor. En el ejemplo los importes están en USD.

La prueba tiene tres niveles. Primero se coteja apertura más movimientos contra el cierre individual. Después se agregan los préstamos por cartera, moneda y etapa y se comparan apertura y cierre con el mayor. Finalmente se informa si hubo diferencias, conservando cada importe por separado. Un grupo presente en un solo extremo requiere un saldo explícito de cero en el mayor del otro extremo. Las monedas se concilian separadamente.

## Entradas y atribución

Para la ejecución con el motor del paso 5.5, usar el valor ponderado sin redondeos intermedios y convertirlo una sola vez por préstamo y cierre.

```python
cierre_ecl[posicion] = importe_contable(resultado_ecl.total_ponderado)
```

El ejemplo adopta redondeo comercial a centavos. Antes de convertir una tabla a un diccionario de posiciones o grupos, verificar la unicidad de sus claves. Conservar la fecha, la versión del motor, la referencia de cada expediente y los comprobantes del mayor en el lote de entrada. Cada movimiento tiene una referencia de línea única dentro del período. El mayor se obtiene de una fuente distinta del auxiliar; en las pruebas los valores se declararon por separado.

La política de atribución del ejemplo aplica los cambios en el siguiente orden. Los efectos que dependen del orden se asignan al paso en el cual se introdujo el nuevo supuesto.

1. Registrar altas, bajas y castigos con su comprobante. Para un alta se usa la medición de reconocimiento inicial. Para un castigo se registra la utilización de la previsión efectivamente aplicada. Para una baja se retira la previsión residual. En un castigo seguido de baja, la baja comprende solamente el remanente.
2. Traspasar la previsión existente inmediatamente antes de la migración mediante una sola línea de traspaso. El módulo genera la salida del origen y la entrada idéntica en destino. Registrar como efecto de etapa únicamente la diferencia entre dos valuaciones que conservan los demás insumos.
3. Revaluar secuencialmente modificaciones contractuales, datos, modelo y escenario. Registrar como movimiento de cada causa la valuación posterior menos la anterior, dejando referencia a cada corrida. Para el cambio de escenario conservar fijos los demás parámetros. Estos efectos son entradas documentadas a la conciliación. Dos saldos por sí solos no identifican sus causas.
4. Usar la categoría otros únicamente para un hecho identificado y respaldado. La diferencia sin identificar queda visible para revisión.

## Ejemplo sintético de noviembre a diciembre de 2025

| Hecho | Etapa 1 | Etapa 2 | Etapa 3 | Total USD |
|---|---:|---:|---:|---:|
| Apertura al 30/11 | 100 | 40 | 60 | 200 |
| Traspaso del préstamo A | −40 | +40 | 0 | 0 |
| Cambio de horizonte de A | 0 | +12 | 0 | +12 |
| Cambio de escenario de A | 0 | +3 | 0 | +3 |
| Actualización de datos de B | −5 | 0 | 0 | −5 |
| Utilización de previsión por castigo parcial de D | 0 | 0 | −20 | −20 |
| Alta del préstamo E | +15 | 0 | 0 | +15 |
| Cierre al 31/12 | 70 | 95 | 40 | 205 |

Para A, la apertura es 40. El cambio de etapa lleva su valoración a 52 con los demás supuestos fijos. La actualización del escenario la lleva a 55. Los valores intermedios son supuestos sintéticos trazables al caso de prueba.

## Asientos ilustrativos

| Concepto | Debe | Haber | USD |
|---|---|---|---:|
| Aumentos de previsión por alta, etapa y escenario | Gasto por deterioro | Previsión correctora del activo | 30 |
| Disminución por actualización de datos | Previsión correctora del activo | Reversión del deterioro en resultados | 5 |
| Castigo parcial cubierto por previsión | Previsión correctora del activo | Créditos por préstamos, importe bruto | 20 |

El gasto neto por deterioro es 25. La variación de la previsión es 5 después del castigo de 20. El traspaso de 40 reclasifica la previsión entre etapas y tiene efecto total cero. Los saldos ilustran una cartera ordinaria al costo amortizado y un castigo totalmente cubierto por su previsión.

Referencias: NIIF 7, párrafo 35H, sobre conciliación de saldos de la corrección de valor, y NIIF 9, párrafos 5.5.8 y 5.4.4, sobre reconocimiento de deterioro y castigos. [NIIF 7](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/) · [NIIF 9](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-9-financial-instruments/).
