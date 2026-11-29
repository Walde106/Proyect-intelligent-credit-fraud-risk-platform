# 003 · Momento del scoring y disponibilidad de predictores

**Estado:** decisión de diseño propuesta para la prueba de concepto ICFRM.  
**Ámbito:** préstamos originados de LendingClub. Muestra exploratoria de 87.625 operaciones de 2010–2012.  
**Documentos relacionados:** [auditoría de préstamos](002-auditoria-lendingclub.md) y [diccionario de predictores](../data_dictionary/001-predictores-originacion.md).

## Decisión

Situar el instante de cálculo (T0) en la evaluación final de una operación: el expediente contiene los datos del solicitante y el informe de crédito, el monto y el plazo ya están fijados y el desembolso está pendiente. La aplicación prevista es estimar el riesgo del préstamo bajo esas condiciones para revisar el perfil de la cartera que se va a originar. El extracto histórico permite evaluar retrospectivamente operaciones efectivamente originadas. Extender este uso a la aprobación inicial o a solicitudes rechazadas requeriría otra población y evidencia adicional.

El desenlace es el castigo durante la vida observada del préstamo. En la muestra exploratoria se asigna 1 a las dos etiquetas de castigo y 0 a las dos de pago completo, conservando la marca de política histórica como metadato de auditoría. La fecha del primer incumplimiento y el seguimiento necesarios para una PD a 12 meses siguen pendientes de acreditación.

## Matriz de disponibilidad

| Campo | Información que debe existir en T0 | Tratamiento propuesto |
|---|---|---|
| annual_inc, emp_length, home_ownership | Información del expediente disponible antes de emitir el score | Candidatos bajo el supuesto de que el extracto conserva su valor de originación. Mantener identificables los faltantes de antigüedad laboral. |
| fico_range_low, delinq_2yrs | Informe crediticio obtenido antes de T0 | Usar los campos de originación. Conservar fico_range_high como control del intervalo. |
| dti | Razón calculada con insumos conocidos en T0 | Candidato sujeto a que la definición y las versiones de ingreso y deuda correspondan a originación. |
| loan_amnt, term | Monto y plazo de la oferta efectivamente vigentes en T0 | Incluir en la especificación con condiciones acordadas bajo ese supuesto. Conservar una especificación de sensibilidad de seis campos que omita ambos. |
| id, issue_d, etiqueta histórica | Identificación, mes de fondeo y segmento histórico | Auditoría, agrupación y evaluación. Mantener fuera de la matriz predictiva inicial. |
| loan_status | Estado observado después de la originación | Construcción del objetivo y auditoría del desenlace. |
| recoveries, total_pymnt, last_pymnt_d, last_fico_range_low, last_fico_range_high | Seguimiento posterior | Excluir de los predictores de originación. |

La definición pública de loan_amnt admite que el monto refleje una reducción de la entidad durante la evaluación. El mes de fondeo (issue_d) ubica la cohorte. Ambos hechos motivan distinguir el orden de los eventos de la fecha exacta en la que cada valor estuvo disponible. El CSV carece de una secuencia de versiones del expediente que permita demostrar ese orden para cada préstamo.

## Control de implementación

Construir la matriz predictiva con una lista explícita de columnas. Especificación básica (seis campos): annual_inc, emp_length, home_ownership, dti, delinq_2yrs y fico_range_low. Especificación con condiciones acordadas (ocho campos): los seis anteriores más loan_amnt y term. Usar los mismos préstamos y particiones al comparar ambas. La comparación cuantifica el aporte predictivo de monto y plazo bajo los supuestos declarados. La verificación de su disponibilidad real exigiría versiones históricas o registros de eventos de solicitud, revisión, oferta y fondeo.

Para la validación temporal posterior, diferenciar dos fechas: la del score y aquella en que se conoce el desenlace utilizado para entrenar. Para simular una ejecución histórica, las etiquetas utilizadas en desarrollo ya deben ser observables en la fecha de ese entrenamiento. Un corte por año de fondeo, por sí solo, no acredita esa condición.

**Referencias para el cotejo semántico.** [Descripción pública de los campos de LendingClub](https://www.kaggle.com/c/lending-club/data) y [definición reproducida de loan_amnt](https://notebook.community/kayzhou22/DSBiz_Project_LendingClub/Data_Preprocessing/LendingClub_DataExploratory).
