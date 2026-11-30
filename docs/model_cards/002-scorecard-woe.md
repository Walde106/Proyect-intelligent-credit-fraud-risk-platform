# Scorecard de castigo observado · versión 1
La unidad es el préstamo originado con desenlace final en las cohortes de 2010–2012. El score se calcula con monto y plazo definidos antes del fondeo. El evento es castigo durante la vida observada y se incluyen ambas etiquetas históricas. La fecha de primer incumplimiento y la madurez de cada etiqueta a la fecha histórica de entrenamiento siguen pendientes de acreditación.

El ajuste usa los ocho predictores de la especificación con condiciones. Los cuantiles numéricos y niveles categóricos se estiman en 2010. Los intervalos incluyen el límite superior. Se agrupan niveles con frecuencia inferior al 0,5 % o a dos casos. Faltantes y otros tienen grupos separados. Un grupo sin observaciones de desarrollo recibe WoE cero. Se añade 0,5 a cada conteo por clase y grupo observado. WoE positivo indica mayor representación relativa de pagos completos. Un coeficiente negativo reduce el logaritmo de las odds de castigo al aumentar el WoE, condicionado al resto de predictores. Los coeficientes son asociaciones y pueden reflejar correlación entre campos.

La versión principal usa cinco bandas nominales por predictor numérico y regresión logística L2 con C=1. Los cuantiles repetidos reducen la cantidad efectiva de bandas. El artefacto produce probabilidades. La cohorte 2011 permite comparar sensibilidad a tres y diez bandas, plazo y disponibilidad de antigüedad laboral. La evaluación de 2012 es retrospectiva y sus resultados ya fueron consultados durante la fase exploratoria.

Al ejecutar scripts/run_credit_pipeline.py se generan métricas, calibración con cortes de desarrollo, coeficientes, IV, sensibilidad y artefacto en outputs/metrics/scorecard_v1/. Las tasas se expresan como proporciones. Los intervalos de AUC son percentiles de 200 remuestreos de meses de fondeo dentro del año, condicionados al modelo fijo. Hay solo doce meses por año. La ejecución verifica la huella de la muestra y la identidad de las probabilidades tras recargar el artefacto. La aprobación para comparación con el challenger requiere revisar los resultados locales y registrar los límites de uso.

## Resultado de la ejecución de referencia en Windows

Huella de la muestra: c658097498d4e80e0de0bc3c3353e73af447609bfcc59be11786825126e4b0b0.
El artefacto recargado reprodujo las probabilidades individuales. Las cifras se transcriben a la precisión mostrada en consola.

| Cohorte | Préstamos | Castigos | AUC | AP | Brier | Log loss | Observado | Estimado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 12.537 | 1.757 | 0,6808 | 0,2545 | 0,1142 | 0,3799 | 14,01 % | 14,02 % |
| 2011 | 21.721 | 3.297 | 0,6846 | 0,2657 | 0,1218 | 0,3984 | 15,18 % | 14,57 % |
| 2012 | 53.367 | 8.644 | 0,6515 | 0,2551 | 0,1309 | 0,4250 | 16,20 % | 14,66 % |

La referencia constante obtuvo Brier de 0,1289 en 2011 y 0,1362 en 2012. En 2012 la logística anterior con condiciones obtuvo AUC de 0,6528 y Brier de 0,1303. Se conserva el scorecard como comparador interpretable. La subestimación agregada de aproximadamente 1,54 puntos porcentuales en 2012 motiva evaluar la calibración del challenger junto con su discriminación.
