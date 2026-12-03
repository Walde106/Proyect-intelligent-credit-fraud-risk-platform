# Memo al Comité de Riesgo de Crédito

**Borrador para revisión humana · versión 1**  
**Objeto:** seguimiento de la decisión 004 del 30 de noviembre de 2026 sobre el scorecard WoE y XGBoost.  
**Universo:** 53.367 préstamos originados por LendingClub en 2012 con desenlace final observado. La evaluación es retrospectiva.

### Decisión

Conservar el scorecard como referencia interpretable y XGBoost como candidato. En la misma cohorte, XGBoost obtuvo mejores valores en las tres métricas observadas. La cohorte ya se consultó durante el desarrollo. Para revisar la decisión, corresponde comparar ambos modelos sobre las mismas operaciones de una cohorte independiente definida de antemano, con cobertura por plazo, calibración y costos de decisión documentados.

| Modelo | AUC | Brier | Log loss |
|---|---:|---:|---:|
| Scorecard WoE | 0,651496 | 0,130908 | 0,424993 |
| XGBoost | 0,657336 | 0,130120 | 0,422510 |

### Hallazgo que requiere revisión

La subestimación del castigo fue mayor en los préstamos a 60 meses. Los intervalos son aproximados, con el modelo fijo y 2.000 remuestreos por mes de fondeo. La brecha se calcula antes del redondeo.

| Plazo | Préstamos | Probabilidad media estimada | Castigo observado | Brecha en puntos porcentuales | IC 95 % de la brecha |
|---|---:|---:|---:|---:|---:|
| 36 meses | 43.470 | 12,56 % | 13,58 % | −1,02 | −1,84 a −0,35 |
| 60 meses | 9.897 | 23,91 % | 27,70 % | −3,79 | −4,95 a −2,90 |

### Seguimiento

El monitoreo frente al desarrollo de 2010 registró cero alertas en 2011 y cinco en 2012. En 2012, las bandas con mayor cambio absoluto de participación para cada predictor fueron la banda 4 de DTI (+15,64 pp), la banda 0 del límite inferior de FICO (+9,99 pp), la banda 4 del monto del préstamo (+12,25 pp) y la categoría de antigüedad laboral de 10 años o más (+7,58 pp). El Brier de cartera aumentó 0,016696 frente al desarrollo. Estos resultados describen cambios de composición y desempeño. La contribución causal de cada cambio requiere un análisis adicional.

**Responsable funcional propuesto:** Validación de modelos. Revisar primero la calibración de los préstamos a 60 meses y su distribución por bandas. Documentar la evaluación independiente antes de proponer un cambio de modelo.

### Procedencia y control de cifras

Fuente de este borrador: salidas ejecutadas de `09_model_governance.html` (comparación de modelos, auditoría por plazo y monitoreo). El identificador mostrado en el notebook coincide con el comunicado por la ejecución del registro: `b9af1f780e1179e5b9003dea487e7bee1bb863804369ae088588f6de2cdd6245`. Los denominadores por plazo suman 53.367. Las cifras de cartera son resultados empíricos retrospectivos.

**Revisión pendiente:** registrar responsable, fecha y decisión en la copia revisada antes de su circulación.
