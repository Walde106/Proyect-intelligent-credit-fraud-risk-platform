"""Vistas agregadas para Streamlit y Power BI, en las unidades de presentación."""

from decimal import Decimal

from reporting.genai_memo import cargar_evidencia


def preparar_vistas(raiz):
    clave, registro, equidad, deriva = cargar_evidencia(raiz)
    grupos = equidad["grupos_evaluados"]
    total = sum(v["n"] for v in grupos.values())
    if total != registro["prestamos_2012"] or total != equidad["con_desenlace"]:
        raise ValueError("No concilian los denominadores del tablero.")
    credito = []
    for plazo, grupo in sorted(grupos.items()):
        m = grupo["metricas"]
        p, y, brecha = (m[k]["estimacion"] for k in ("prob_media", "tasa_castigo", "brecha_calibracion"))
        if abs(p-y-brecha) > 1e-10:
            raise ValueError("No concilia la brecha de calibración.")
        credito.append({"Plazo": plazo, "Préstamos": grupo["n"], "Estimado": p, "Observado": y,
                        "Brecha pp": 100*brecha, "Selección simulada": m["seleccion"]["estimacion"]})
    # Instantánea de la memoria de Fase 5, página 5, paso 5.7. Etapas al cierre.
    cierre = [
        {"Etapa al cierre": f"Etapa {etapa}", "Iniciales USD": float(inicial), "Finales USD": float(final)}
        for etapa, inicial, final in [(1, "18.58", "19.49"), (2, "47.20", "49.47"), (3, "400.00", "420.00")]
    ]
    if sum(Decimal(str(r["Finales USD"])) for r in cierre) != Decimal("488.96"):
        raise ValueError("No concilia el cierre sintético de Fase 5.")
    modelos = [{"Modelo": k, "AUC": v["auc"], "Brier": v["brier"], "Log loss": v["log_loss"]}
               for k, v in sorted(registro["validacion_2012"].items())]
    return {"Credito": credito, "Modelos": modelos, "Cierre": cierre,
            "FichaCredito": [{"Cohorte": "Originación 2012; desenlaces finales del extracto",
                              "Decisión": registro["fecha_decision"], "Origen": "LendingClub · retrospectivo",
                              "Registro SHA256": clave}],
            "FichaCierre": [{"Corte": "2025-12-31", "Moneda": "USD", "Tipo": "Simulación sintética",
                             "Pesos iniciales F/B/A": "0 / 100 / 0 %", "Pesos finales F/B/A": "20 / 60 / 20 %",
                             "Origen": "Memoria ICFRM Fase 5, §5.7, p. 5 · ae00aba"}]}
