"""Tablero local de la Fase 9."""

from pathlib import Path

import pandas as pd
import streamlit as st

from reporting.dashboard_data import preparar_vistas

st.set_page_config(page_title="ICFRM · Riesgo de crédito", layout="wide")
st.title("Riesgo de crédito")
try:
    vistas = preparar_vistas(Path(__file__).resolve().parents[1])
except (OSError, KeyError, ValueError) as error:
    st.error(f"No se pudo leer la evidencia del registro. {error}")
    st.stop()

credito, cierre = st.tabs(["Validación del scorecard", "Cierre NIIF 9 · sintético"])
with credito:
    ficha = vistas["FichaCredito"][0]
    st.header("Calibración por plazo")
    st.caption(f"{ficha['Origen']} · {ficha['Cohorte']} · Decisión del {ficha['Decisión']}")
    df = pd.DataFrame(vistas["Credito"]).set_index("Plazo")
    st.metric("Préstamos con desenlace", f"{int(df['Préstamos'].sum()):,}".replace(",", "."))
    comparacion = (df[["Estimado", "Observado"]] * 100).rename(
        columns={"Estimado": "Castigo estimado (%)", "Observado": "Castigo observado (%)"})
    st.bar_chart(comparacion, stack=False, color=["#366699", "#bf683f"])
    tabla = df.copy()
    for columna in ["Estimado", "Observado", "Selección simulada"]:
        tabla[columna] = tabla[columna].map(lambda x: f"{x:.2%}")
    st.dataframe(tabla, use_container_width=True)
    st.caption("La brecha es estimado menos observado en puntos porcentuales. "
               "Selección simulada con probabilidad de castigo inferior al 15 %.")
    st.subheader("Desempeño sobre las mismas operaciones")
    st.dataframe(pd.DataFrame(vistas["Modelos"]).set_index("Modelo"), use_container_width=True)
    st.caption(f"Registro SHA-256 · {ficha['Registro SHA256']}")
with cierre:
    ficha = vistas["FichaCierre"][0]
    st.header("Previsión al cierre")
    st.caption(f"{ficha['Tipo']} · {ficha['Corte']} · {ficha['Moneda']} · {ficha['Origen']}")
    escenario = st.radio("Pesos favorable / base / adverso",
                         ["Finales · 20 / 60 / 20 %", "Iniciales · 0 / 100 / 0 %"], horizontal=True)
    columna = "Finales USD" if escenario.startswith("Finales") else "Iniciales USD"
    df = pd.DataFrame(vistas["Cierre"]).set_index("Etapa al cierre")
    st.metric("Previsión total · USD", f"{df[columna].sum():.2f}")
    st.bar_chart(df[[columna]], color="#366699")
    st.dataframe(df[[columna]], use_container_width=True)
    st.caption("Ambas mediciones usan las etapas al 31/12/2025. Los pesos iniciales permiten "
               "aislar el efecto del cambio de escenarios al cierre.")
