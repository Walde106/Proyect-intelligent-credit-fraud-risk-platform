# 004 · Mantener el scorecard como referencia y XGBoost como challenger

**Fecha:** 30 de noviembre de 2026. **Ámbito:** préstamos originados por LendingClub en las cohortes 2010–2012 con pago completo o castigo observado.

## Decisión

Conservar el scorecard WoE como referencia interpretable y XGBoost como modelo candidato para futuras comparaciones. El objetivo es el castigo durante la vida observada del préstamo. La evaluación es retrospectiva y la cohorte 2012 ya fue consultada.

## Evidencia

Ambos modelos usaron los mismos ocho predictores y los mismos 87.625 préstamos, con 13.698 castigos. La huella de identificadores, años, etiquetas y particiones es `c658097498d4e80e0de0bc3c3353e73af447609bfcc59be11786825126e4b0b0`. El ajuste utilizó 2010. En 2011 se eligió profundidad 3 por log loss de 0,39773557 frente a 0,39774830 con profundidad 2. La diferencia fue pequeña y la profundidad 2 obtuvo mayor AUC en esa cohorte.

| Evaluación 2012 · 53.367 préstamos y 8.644 castigos | Scorecard | XGBoost |
|---|---:|---:|
| AUC ROC | 0,6515 | 0,6573 |
| Precisión promedio | 0,2551 | 0,2619 |
| Brier | 0,1309 | 0,1301 |
| Log loss | 0,4250 | 0,4225 |
| Sesgo, estimado menos observado (pp) | −1,5340 | −1,3194 |

XGBoost mejoró el ordenamiento y redujo la subestimación agregada. En sus bandas 7 a 10 se concentró aproximadamente el 77 % de la brecha neta entre castigos observados y esperados. Las mejoras se informan como diferencias descriptivas.

En una muestra reproducible de 1.000 préstamos de validación de 2011 se reconstruyeron el margen y la probabilidad de cada préstamo mediante las contribuciones SHAP. El límite inferior del rango FICO y el plazo reunieron el 63,8 % de la suma de las contribuciones absolutas medias de los ocho campos. Esa proporción describe las predicciones del modelo en esa muestra.

## Condición para revisar la decisión

Evaluar el candidato sobre una cohorte independiente, elegida antes de ajustar o recalibrar el modelo, con cobertura documentada de desenlaces por plazo. Comparar ambos modelos sobre las mismas operaciones, incluyendo calibración por bandas y el costo de los errores en el uso previsto.

## Trazabilidad

- Comparación y entorno: commit `f09e306`. Resultados en `outputs/sample_results/xgboost_v1/`.
- Explicabilidad: commit `25269d2`. Resumen agregado y controles de reconstrucción en `outputs/sample_results/xgboost_v1/explicacion_2011/`.
