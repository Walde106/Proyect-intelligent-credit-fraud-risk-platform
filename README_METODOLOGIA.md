# ICFRM | Cómo se toma una decisión de riesgo

Un comité de crédito tiene sobre la mesa dos cifras. Para los préstamos a 60 meses, el modelo estimó que el **23,91 %** terminaría en castigo. Al revisar los expedientes de esa cohorte, la proporción observada fue **27,70 %**. La pregunta para el comité es concreta: ¿conviene cambiar de modelo, revisar cómo se estiman las probabilidades para ese plazo o reunir más evidencia antes de decidir?

**Intelligent Credit & Fraud Risk Management Platform (ICFRM)** es un proyecto de portafolio que aborda preguntas como esa. Reúne análisis de crédito, contabilidad, riesgo de cartera, fraude y rentabilidad. Cada análisis identifica la decisión, los datos que la sustentan y una forma de comprobar el resultado.

[Instrucciones para ejecutar el proyecto](README.md) · [Matriz de decisiones y evidencias de las fases 0 a 9](docs/decisions/matriz_decisiones_evidencias_ICFRM.md)

## ¿De dónde salen las cifras?

| Fuente | Qué representa | Qué pregunta permite responder |
|---|---|---|
| LendingClub | Préstamos efectivamente originados, con datos al otorgamiento y un estado posterior observado. | ¿Qué señales disponibles antes del desembolso ayudaban a anticipar un castigo? |
| ULB | Transacciones con tarjeta observadas durante unas 48 horas, con fraudes identificados. | Con un cupo limitado de revisión, ¿qué transacciones habría convenido examinar? |
| Casos sintéticos del proyecto | Préstamos y carteras construidos con saldos, fechas, escenarios y costos conocidos. | ¿Se puede reconstruir una previsión contable, una pérdida de cartera o una tasa mínima cuando conocemos los supuestos? |

Estas fuentes corresponden a poblaciones diferentes. El recorrido que sigue conecta las preguntas de gestión. Cada cifra conserva la población y el horizonte del ejercicio que la produjo.

## 1. Antes de predecir, definir qué se quiere anticipar

En LendingClub se observa el estado final disponible de cada préstamo. El proyecto eligió como evento el **castigo durante la vida observada**. Asignarle un horizonte fijo de doce meses exigiría conocer cuándo ocurrió el evento y hasta qué fecha pudo observarse cada préstamo. La conclusión también se limita a quienes recibieron financiación: los solicitantes rechazados quedaron fuera de esa población.

La segunda decisión fue fijar el reloj en el momento previo al desembolso. El importe solicitado, el plazo o la relación entre deuda e ingresos podían informar la evaluación. Los pagos y recuperos posteriores se reservaron para estudiar el desenlace. Usarlos para predecir habría dado al modelo información del futuro. [Decisión sobre el momento del scoring](docs/decisions/003-momento-del-scoring.md)

## 2. Elegir un modelo y mirar dónde se equivoca

La cohorte de **2010** sirvió para desarrollar el modelo, **2011** para seleccionar su configuración y **2012** para la evaluación retrospectiva. Se compararon dos métodos sobre los mismos **53.367 préstamos** de 2012. El *scorecard* agrupa los valores de cada variable y combina sus aportes mediante una regresión logística. Esto permite explicar cuánto contribuyó, por ejemplo, la banda de historial crediticio a la estimación de un caso. XGBoost combina árboles de decisión y puede captar relaciones más complejas.

Se evaluaron dos capacidades distintas. El **AUC** mide qué tan bien el modelo ordena los préstamos según su riesgo. La **calibración** pregunta si las probabilidades estimadas concuerdan con las frecuencias observadas. XGBoost logró un AUC de **0,6573** y el scorecard, **0,6515**. Al desagregar el scorecard por plazo apareció el hallazgo del comité:

| Plazo | Préstamos | Castigo estimado | Castigo observado | Brecha estimado − observado |
|---|---:|---:|---:|---:|
| 36 meses | 43.470 | 12,56 % | 13,58 % | −1,02 puntos porcentuales |
| 60 meses | 9.897 | 23,91 % | 27,70 % | −3,79 puntos porcentuales |

**La decisión documentada fue conservar el scorecard como referencia interpretable y XGBoost como candidato.** La mayor subestimación a 60 meses señala dónde empezar la revisión. Antes de cambiar el modelo, el proyecto propone comparar ambos en una cohorte independiente elegida de antemano. [Decisión de modelos](docs/decisions/004-scorecard-y-xgboost.md) · [Memo para el Comité de Riesgo de Crédito](docs/validation/ICFRM_memo_gobernanza_2012.md)

## 3. Pasar de una probabilidad a una pérdida en dólares

Para estimar una pérdida hacen falta, además de la probabilidad de incumplimiento, dos magnitudes: **cuánto se adeudaría al incumplir** (EAD) y **qué proporción se perdería después de los recuperos** (LGD). Una cuota impaga deja un saldo distinto del previsto en el cronograma. Y dos recuperos de igual importe pueden tener distinto valor presente si llegan en fechas diferentes. El proyecto audita los recuperos históricos y usa ejemplos sintéticos para examinar los flujos que el extracto de LendingClub no permite reconstruir. [Análisis de LGD y EAD](notebooks/05_lgd_ead.ipynb)

En el **cierre sintético bajo NIIF 9**, cada exposición recibe una etapa según su situación de riesgo. Se estima la pérdida esperada en escenarios favorable, base y adverso, se ponderan esos resultados y se concilian los importes por etapa. Con las mismas exposiciones y etapas al 31/12/2025, dar todo el peso al escenario base produce **USD 465,78**. Con pesos de 20 %, 60 % y 20 %, la previsión sube a **USD 488,96**. La diferencia de **USD 23,18** aísla el efecto del cambio de ponderaciones en este caso. [Política de deterioro](docs/accounting/politica_deterioro_niif9.md) · [Conciliación de la previsión](docs/accounting/conciliacion_prevision_niif9.md)

## 4. Preguntar cuánto puede perder la cartera en un mal año

Dos carteras pueden tener la misma pérdida esperada y experimentar años muy distintos si varios deudores incumplen al mismo tiempo. Para explorar esa concentración de pérdidas, se simularon **100.000 trayectorias** de una cartera sintética bajo dos supuestos: incumplimientos independientes y exposición a un factor común.

La pérdida media simulada fue **USD 582,02** con independencia y **USD 582,29** con el factor común, cerca de los **USD 580** calculados analíticamente. Esa comparación controla el promedio. Para entender los años más costosos, se estudia también el **VaR**, que sitúa un umbral de pérdida para un nivel de confianza elegido, y el **Expected Shortfall**, que estima la pérdida media en la fracción más adversa de escenarios. La dependencia entre deudores es un supuesto que se somete a sensibilidad. [Simulación de cartera, estrés y capital](notebooks/07_portfolio_simulation.ipynb)

## 5. Tomar dos decisiones con recursos limitados

**¿Qué transacciones revisar?** En el experimento independiente con ULB, la capacidad de revisión y los costos supuestos determinaron cuántas alertas emitir. La política se eligió en validación y se mantuvo fija para la ventana final. Allí, **44 de las 45 alertas** correspondieron a fraude. En total hubo **75 fraudes**, de modo que **31 quedaron fuera del cupo**. Las dos cifras importan: una describe qué encontró el equipo al revisar las alertas y la otra, cuánto fraude dejó pasar. [Experimento de fraude y política de alertas](notebooks/08_fraud_detection.ipynb)

**¿Qué tasa compensa el riesgo de prestar?** En el caso financiero anual sintético, de USD 150 de ingresos se descuentan USD 55 de fondeo, USD 25 de operación y USD 20 de pérdida esperada. Quedan **USD 50 antes de impuestos**. Sobre USD 200 de capital asignado, el retorno ajustado por riesgo (**RAROC**) es **25 %**. Al resolver el precio en el ejercicio de plazos, la tasa mínima para el segmento A es **14,00 % efectiva anual a doce meses** y **15,93 % a seis meses**. Una oferta al 15 % alcanza el objetivo solo en el primero de esos dos contratos. El cálculo supone que el perfil de quienes aceptan se mantiene fijo; si el precio cambia esa composición, también puede cambiar la pérdida esperada. [Caso de RAROC y pricing](notebooks/10_raroc_pricing.ipynb)

## 6. Volver al comité con resultados que se puedan comprobar

El tablero permite pasar de una cifra al detalle por plazo o etapa. El registro identifica qué versión del modelo la produjo. El memo reúne el hallazgo, las limitaciones y la decisión pendiente de revisión humana. Por ejemplo, frente a la cohorte de desarrollo, el monitoreo detectó **cinco alertas en 2012**: cuatro por cambios en la distribución de variables y una por deterioro del error probabilístico de la cartera. Son motivos para investigar qué cambió entre cohortes. [Tablero de Power BI](dashboards/powerbi/ICFRM.pbip) · [Seguimiento del modelo](notebooks/09_model_governance.ipynb)

La comprobación final consistió en reconstruir el proyecto desde una copia limpia de Git. El scorecard reconstruido produjo **exactamente la misma probabilidad para cada uno de los 53.367 préstamos** de la cohorte 2012. La API se contrastó con el cálculo por lote, y la ejecución quedó identificada en MLflow con un puntero DVC para el caso financiero sintético. Así, quien revise la recomendación del comité puede volver a la población, al modelo y a la corrida que la sustentan. [Acta de reproducción](docs/validation/ICFRM_acta_reproduccion_c4adf26.md)
