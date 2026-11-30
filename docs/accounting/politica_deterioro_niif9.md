# Política de deterioro bajo NIIF 9 · ICFRM

Versión 0.1 · Demostración académica · Fecha de corte ilustrativa 31/12/2025

## Cartera e información disponible

La demostración considera préstamos ordinarios amortizables a tasa fija, originados sin deterioro crediticio y medidos al costo amortizado bajo el enfoque general. Usa una cartera sintética en USD, con períodos mensuales. La fecha y la moneda son supuestos del ejercicio. Cada cierre conserva el identificador de préstamo, la fecha de corte, la moneda y la versión de la política. Cada proyección agrega mes, escenario y versión de los insumos.

Solo se usa información disponible al cierre. La evidencia de LendingClub se conserva con su cohorte, cobertura y fecha de observación. Las recuperaciones acumuladas sin fechas de cobro sirven para describir montos, y el saldo contractual sirve de referencia para la exposición. Para proyectar déficits de efectivo se necesitan fechas, exposiciones y curvas de incumplimiento compatibles con el horizonte. En ausencia de esa historia se identifican los insumos como sintéticos. Un modelo de estado final requiere validación temporal antes de poder aportar una PD a doce meses o de vida.

## Asignación de etapa al cierre

| Etapa | Evidencia y decisión | Medición |
|---|---|---|
| 1 | El préstamo carece de evidencia de deterioro crediticio y la evaluación al cierre no identifica un incremento significativo del riesgo de incumplimiento desde el origen. | Pérdida atribuible a primeros incumplimientos posibles en los próximos doce meses, limitada por la vida remanente. Se incluyen los efectos de esos incumplimientos sobre cobros posteriores. |
| 2 | Se identifica un incremento significativo del riesgo de incumplimiento (SICR) desde el reconocimiento inicial y el activo sigue sin evidencia de deterioro crediticio. | Pérdida esperada de vida remanente. |
| 3 | Hay evidencia de deterioro crediticio al cierre, por ejemplo una dificultad financiera grave con efecto perjudicial sobre los cobros esperados. | Pérdida esperada de vida. Para el caso ilustrativo se mide el valor presente de los déficits de efectivo. |

Primero se examina la evidencia de deterioro crediticio. Para los demás préstamos se compara el riesgo actual de incumplimiento durante la vida remanente con el riesgo que se esperaba al origen para un horizonte comparable. Se incorporan señales cualitativas e información prospectiva disponible al cierre. Si faltan datos para decidir, se registra el expediente como pendiente de revisión.

La mora superior a 30 días activa una presunción refutable de SICR. A 30 días exactos ese indicador aún no se activa. Otros indicadores pueden sustentar SICR antes. La política de default del motor se documentará por separado, considerando la presunción refutable de que el incumplimiento ocurre a más tardar a los 90 días de mora. Para cada refutación se conserva la evidencia razonable y sustentable y el responsable de la decisión.

Una refinanciación por dificultades de pago requiere evaluar las condiciones otorgadas, la capacidad de pago y los efectos sobre los flujos futuros. La cura requiere evidencia actual de recuperación y una nueva evaluación contra el riesgo al origen. Un pago aislado resulta insuficiente por sí solo para autorizar el retorno a etapa 1. Toda modificación manual de etapa registra la etapa calculada, la etapa final, la justificación, la evidencia, el responsable, la fecha y la versión.

## Medición y trazabilidad

Para etapas 1 y 2 se proyectan, por mes y escenario, la probabilidad marginal de primer incumplimiento, la EAD al incumplimiento, la LGD y el factor de descuento al cierre. Las probabilidades marginales incorporan la supervivencia hasta el mes anterior. Para esta demostración se supone ausencia de prepago. Los escenarios base, favorable y adverso tienen pesos no negativos cuya suma es uno.

La LGD se expresa a la fecha de incumplimiento e incorpora el valor presente de los recuperos netos a esa fecha. El descuento adicional lleva la pérdida del mes de incumplimiento al cierre con la tasa de interés efectiva original. En etapa 3 se comparan los flujos contractuales pendientes con los flujos netos esperados, por fecha y escenario, descontados al cierre con esa tasa. Se documentan los costos considerados y se evita su doble cómputo.

Cada asignación registra fecha, etapa, motivo, evidencia conocida al corte y versión. Al cierre del desarrollo se conciliará la previsión inicial con la final por cartera, moneda y etapa, vinculando los movimientos al mayor simulado. La prueba numérica de la guía usa dos meses, un solo escenario con peso uno y descuento unitario. Con riesgos condicionales de 2 % y 3 %, EAD de 1.000 y 900 y LGD de 40 %, el resultado esperado es 18,584 unidades monetarias.

## Casos de aceptación para el próximo paso

| Expediente sintético | Evidencia conocida al cierre | Resultado esperado |
|---|---|---|
| A | Pagos al día, evaluación de riesgo comparable con origen y sin alertas cualitativas. | Etapa 1. |
| B | 31 días de mora, sin evidencia para refutar SICR y sin evidencia de deterioro crediticio. | Etapa 2 por presunción de SICR. |
| C | Dificultad financiera grave documentada y reducción atribuible a ella de los cobros esperados. | Etapa 3 por deterioro crediticio. |

Fuentes: Guía ICFRM, fases 4 y 5. NIIF 9, apartados 5.5.3, 5.5.5, 5.5.9, 5.5.11 y 5.5.17, apéndice A y guía de aplicación B5.5.37, B5.5.43 y B5.5.44. [IFRS Foundation, IFRS 9 Financial Instruments](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-9-financial-instruments/).
