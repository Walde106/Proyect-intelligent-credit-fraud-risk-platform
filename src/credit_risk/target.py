"""Objetivo retrospectivo de castigo durante la vida observada."""
import pandas as pd

PREFIJO = "Does not meet the credit policy. Status:"
ETIQUETAS = {"Fully Paid": 0, "Charged Off": 1, PREFIJO + "Fully Paid": 0,
             PREFIJO + "Charged Off": 1}
ABIERTOS = {"Current", "In Grace Period", "Late (16-30 days)", "Late (31-120 days)", "Default"}


def etiquetar(estados):
    estado = estados.astype("string").str.strip()
    revisar = ~estado.isin(set(ETIQUETAS) | ABIERTOS)
    return estado.map(ETIQUETAS).astype("Int8"), revisar
