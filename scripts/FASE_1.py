from pathlib import Path

import pandas as pd

from data.ingestion import abrir_csv_verificado
from data.sample_manifest import construir_manifiesto, guardar_manifiesto
from data.validation import conciliar_filas

raiz_proyecto = Path(__file__).resolve().parents[1]
manifiesto = raiz_proyecto / "docs/data_dictionary/002-fuente-lendingclub-accepted.json"
with abrir_csv_verificado(manifiesto) as archivo_creditos:
    print("Fuente verificada (tamaño y SHA-256).")
    df = pd.read_csv(archivo_creditos, dtype={"id": "string"})

ids, id_numerico = conciliar_filas(df, manifiesto)
cantidad_prestamos = int(id_numerico.sum())
print(
    f"Conciliación verificada: {len(df)} filas = {cantidad_prestamos} préstamos"
    f" + {len(df) - cantidad_prestamos} filas administrativas."
)

df.info()
df.describe()
df.describe().T

#%%
print(pd.crosstab(
    id_numerico.rename("ID con formato numérico"),
    df["loan_amnt"].isna().rename("Monto ausente"),
    margins=True
))

ids_validos = ids[id_numerico]
print("Filas con ID numérico:", len(ids_validos))
print("IDs numéricos distintos:", ids_validos.nunique())
print("Repeticiones adicionales:", ids_validos.duplicated().sum())

#%%
estados = (
    df.loc[id_numerico, "loan_status"]
    .astype("string").str.strip().replace("", pd.NA)
)
conteo = estados.value_counts(dropna=False)
print(pd.DataFrame({
    "registros": conteo,
    "porcentaje": (100 * conteo / len(estados)).round(2)
}))

mes_original = df.loc[id_numerico, "issue_d"].astype("string").str.strip()
mes_original = mes_original.replace("", pd.NA)
mes_fondeo = pd.to_datetime(mes_original, format="%b-%Y", errors="coerce")

print("issue_d ausente:", mes_original.isna().sum())
print("issue_d presente con formato no reconocido:",
      (mes_original.notna() & mes_fondeo.isna()).sum())
print("Primer mes observado:", mes_fondeo.min())
print("Último mes observado:", mes_fondeo.max())
print(mes_fondeo.dt.year.value_counts().sort_index().rename("registros"))

#%%
revision = df.loc[~id_numerico]
campos_presentes = revision.notna().sum()

print("Columnas con algún valor en las 33 filas:")
print(campos_presentes[campos_presentes.gt(0)].to_string())

print("\nContenido de id y cantidad de apariciones:")
print(revision["id"].astype("string").value_counts(dropna=False).to_string())

print("\nEtiquetas completas de loan_status:")
print(estados.value_counts(dropna=False).to_string())

#%%
por_anio = pd.crosstab(mes_fondeo.dt.year, estados)

resumen = pd.DataFrame({
    "prestamos": por_anio.sum(axis=1),
    "current": por_anio["Current"],
    "charged_off_exacto": por_anio["Charged Off"],
})
resumen["current_pct"] = (
    100 * resumen["current"] / resumen["prestamos"]
).round(2)

print(resumen.to_string())

#%%
estados_con_desenlace = {
    "Fully Paid",
    "Charged Off",
    "Does not meet the credit policy. Status:Fully Paid",
    "Does not meet the credit policy. Status:Charged Off",
}

plazo = (
    df.loc[id_numerico, "term"]
    .astype("string")
    .str.strip()
    .replace("", pd.NA)
    .fillna("(sin plazo)")
)

auditoria = pd.DataFrame({
    "anio": mes_fondeo.dt.year,
    "plazo": plazo,
    "desenlace_observado": estados.isin(estados_con_desenlace),
})

por_plazo = (
    auditoria.groupby(["anio", "plazo"])["desenlace_observado"]
    .agg(prestamos="size", con_desenlace="sum")
)

por_plazo["cobertura_pct"] = (
    100 * por_plazo["con_desenlace"] / por_plazo["prestamos"]
).round(2)

assert por_plazo["prestamos"].sum() == 2_260_668
assert por_plazo["con_desenlace"].sum() == 1_348_059

print(por_plazo.to_string())

#%%
muestra = auditoria.loc[
    auditoria["anio"].between(2010, 2012), ["anio", "plazo"]
].copy()

estado = estados.loc[muestra.index]

mapa_castigo = {
    "Fully Paid": 0,
    "Charged Off": 1,
    "Does not meet the credit policy. Status:Fully Paid": 0,
    "Does not meet the credit policy. Status:Charged Off": 1,
}

muestra["castigado"] = estado.map(mapa_castigo)
assert len(muestra) == 87_625
assert muestra["castigado"].notna().all()

muestra["etiqueta_historica"] = estado.str.startswith(
    "Does not meet the credit policy."
)

resumen = (
    muestra.groupby(["anio", "plazo"])["castigado"]
    .agg(prestamos="size", castigos="sum")
)
resumen["castigos_pct"] = (
    100 * resumen["castigos"] / resumen["prestamos"]
).round(2)

print("Proporción observada de castigos por cohorte y plazo")
print(resumen.to_string())

print("\nCantidad de préstamos por tipo de etiqueta")
print(pd.crosstab(
    [muestra["anio"], muestra["plazo"]],
    muestra["etiqueta_historica"],
    margins=True,
).to_string())

#%% Paso 1.7 · Medir la sensibilidad de 2010 por plazo
cohorte_2010 = muestra.loc[muestra["anio"].eq(2010)]

tasas_2010 = (
    cohorte_2010.groupby(["plazo", "etiqueta_historica"])["castigado"]
    .mean()
    .unstack()
    .mul(100)
    .rename(columns={False: "estandar_pct", True: "historica_pct"})
)

tasas_2010["todos_pct"] = (
    cohorte_2010.groupby("plazo")["castigado"].mean().mul(100)
)
tasas_2010["cambio_al_incluir_historicos_pp"] = (
    tasas_2010["todos_pct"] - tasas_2010["estandar_pct"]
)

print(tasas_2010.round(2).to_string())

brecha_estandar = (
    tasas_2010.loc["60 months", "estandar_pct"]
    - tasas_2010.loc["36 months", "estandar_pct"]
)
print(f"\nBrecha 60 menos 36 meses, solo etiqueta estándar: {brecha_estandar:.2f} pp")

#%% Paso 1.8 · Definir el objetivo y auditar las variables de originación
campos_candidatos = [
    "loan_amnt", "term", "annual_inc", "dti", "emp_length",
    "home_ownership", "fico_range_low", "fico_range_high",
    "delinq_2yrs",
]

datos_origen = df.loc[muestra.index, campos_candidatos]

faltantes_pct = (
    datos_origen.isna()
    .groupby(muestra["anio"])
    .mean()
    .mul(100)
    .T
)
faltantes_pct.index.name = "variable"

print("Porcentaje de valores faltantes por año de fondeo")
print(faltantes_pct.round(2).to_string())

print("\nNiveles observados de emp_length, incluidos los faltantes")
print(datos_origen["emp_length"].value_counts(dropna=False).to_string())

#%% Paso 1.9 · Comparar el castigo según disponibilidad de emp_length
print("Cantidad exacta de faltantes por variable")
print(datos_origen.isna().sum().to_string())

control_emp = muestra[["anio", "plazo", "castigado"]].copy()
control_emp["antiguedad"] = (
    datos_origen["emp_length"].isna()
    .map({True: "Sin dato", False: "Con dato"})
)

comparacion = (
    control_emp.groupby(["anio", "plazo", "antiguedad"])["castigado"]
    .agg(prestamos="size", castigos="sum")
)

assert comparacion["prestamos"].sum() == 87_625
assert comparacion["castigos"].sum() == 13_698

comparacion["castigos_pct"] = (
    100 * comparacion["castigos"] / comparacion["prestamos"]
)

print("\nCastigos según disponibilidad de antigüedad laboral")
print(comparacion.round(2).to_string())

tasas = comparacion["castigos_pct"].unstack("antiguedad")
brecha = tasas["Sin dato"] - tasas["Con dato"]

print("\nDiferencia en puntos porcentuales: sin dato menos con dato")
print(brecha.round(2).to_string())

#%% Paso 1.10 · Comprobar si los extremos del rango FICO aportan información distinta
fico = datos_origen[["fico_range_low", "fico_range_high"]].apply(
    pd.to_numeric, errors="raise"
)

pares = fico.value_counts().rename("prestamos").reset_index()
pares["amplitud"] = pares["fico_range_high"] - pares["fico_range_low"]

assert pares["prestamos"].sum() == len(datos_origen)

print("Préstamos por amplitud del rango FICO:")
print(pares.groupby("amplitud")["prestamos"].sum().to_string())

superiores_por_inferior = pares.groupby("fico_range_low")["fico_range_high"].nunique()
ambiguos = superiores_por_inferior[superiores_por_inferior.gt(1)]

print("\nLímites inferiores con más de un límite superior:", len(ambiguos))
if not ambiguos.empty:
    print(pares[pares["fico_range_low"].isin(ambiguos.index)].to_string(index=False))

print("\nPrimeros y últimos tres intervalos observados:")
ordenados = pares.sort_values(["fico_range_low", "fico_range_high"])
print(pd.concat([ordenados.head(3), ordenados.tail(3)]).drop_duplicates().to_string(index=False))

#%% Paso 1.11 · Auditar montos, ingresos, endeudamiento y antecedentes de mora
campos = ["loan_amnt", "annual_inc", "dti", "delinq_2yrs"]
numericas = datos_origen[campos].apply(pd.to_numeric, errors="raise")

infinitos = numericas.isin([float("inf"), float("-inf")])
finitas = numericas.mask(infinitos)

resumen = finitas.quantile([0, 0.01, 0.50, 0.99, 1]).T
resumen.columns = ["min", "p01", "mediana", "p99", "max"]
resumen["ceros"] = finitas.eq(0).sum()
resumen["negativos"] = finitas.lt(0).sum()
resumen["infinitos"] = infinitos.sum()

print(resumen.round(2).to_string())

moras = finitas["delinq_2yrs"].dropna()
print("\nRecuentos de mora con parte decimal:", moras.mod(1).ne(0).sum())

#%% Paso 1.12 · Localizar los extremos por cohorte
p99_ingreso = numericas["annual_inc"].quantile(0.99)
max_ingreso = numericas["annual_inc"].max()
max_monto = numericas["loan_amnt"].max()

control = pd.DataFrame({
    "anio": muestra["anio"],
    "ingreso": numericas["annual_inc"],
    "sobre_p99_ingreso": numericas["annual_inc"].gt(p99_ingreso),
    "en_max_ingreso": numericas["annual_inc"].eq(max_ingreso),
    "en_max_monto": numericas["loan_amnt"].eq(max_monto),
})

extremos = control.groupby("anio").agg(
    prestamos=("ingreso", "size"),
    ingreso_maximo=("ingreso", "max"),
    n_sobre_p99_ingreso=("sobre_p99_ingreso", "sum"),
    n_en_max_ingreso=("en_max_ingreso", "sum"),
    n_en_max_monto=("en_max_monto", "sum"),
)

extremos["pct_sobre_p99_ingreso"] = (
    100 * extremos["n_sobre_p99_ingreso"] / extremos["prestamos"]
)
extremos["pct_en_max_monto"] = (
    100 * extremos["n_en_max_monto"] / extremos["prestamos"]
)

print(extremos.round(2).to_string())

#%% 
print(numericas["loan_amnt"].groupby(muestra["anio"]).max().to_string())

#%% Paso 1.13 · Auditar las categorías de home_ownership
vivienda = datos_origen["home_ownership"].astype("string").str.strip()
vivienda = vivienda.replace("", pd.NA).fillna("(sin dato)")

vivienda_por_anio = pd.crosstab(vivienda, muestra["anio"])
vivienda_por_anio["total"] = vivienda_por_anio.sum(axis=1)
vivienda_por_anio["pct_muestra"] = (
    100 * vivienda_por_anio["total"] / vivienda_por_anio["total"].sum()
)

assert vivienda_por_anio["total"].sum() == 87_625

print(
    vivienda_por_anio
    .sort_values("total", ascending=False)
    .round({"pct_muestra": 3})
    .to_string()
)

#%% Paso 1.15 · Fijar el momento del scoring
campos_base = [
    "annual_inc", "emp_length", "home_ownership",
    "dti", "delinq_2yrs", "fico_range_low",
]
campos_con_condiciones = campos_base + ["loan_amnt", "term"]

X_base = datos_origen.loc[:, campos_base]
X_condiciones = datos_origen.loc[:, campos_con_condiciones]
y_castigo = muestra["castigado"].astype("int8")

assert X_base.index.equals(y_castigo.index)
assert X_condiciones.index.equals(y_castigo.index)

print("Matriz básica:", X_base.shape)
print("Matriz con condiciones:", X_condiciones.shape)
print("Objetivo — conteos de 0 y 1:")
print(y_castigo.value_counts().sort_index().to_string())

#%% Paso 1.16 · Definir las particiones por año de fondeo
particiones = pd.DataFrame({
    "id": ids.loc[muestra.index],
    "anio_fondeo": muestra["anio"],
    "castigado": y_castigo,
})

uso_por_anio = {
    2010: "desarrollo",
    2011: "validacion",
    2012: "evaluacion_retrospectiva",
}
particiones["uso"] = particiones["anio_fondeo"].map(uso_por_anio)

assert particiones["id"].notna().all()
assert particiones["id"].is_unique
assert particiones["uso"].notna().all()
assert particiones.index.equals(X_base.index)
assert particiones.index.equals(X_condiciones.index)

control = (
    particiones.groupby(["anio_fondeo", "uso"])
    .agg(prestamos=("id", "size"), castigos=("castigado", "sum"))
)
control["castigos_pct"] = (100 * control["castigos"] / control["prestamos"]).round(2)

print(control.to_string())

registro_muestra = construir_manifiesto(particiones, manifiesto)
nombre_muestra = "003-muestra-lendingclub-2010-2012.json"
guardar_manifiesto(
    registro_muestra,
    raiz_proyecto / "data/processed" / nombre_muestra,
    raiz_proyecto / "docs/data_dictionary" / nombre_muestra,
)
print("SHA-256 de la muestra:", registro_muestra["sha256_muestra"])

# %% Paso 1.17 · Preprocesamiento ajustado en 2010

dev = X_condiciones.loc[particiones["uso"].eq("desarrollo")].copy()
val = X_condiciones.loc[particiones["uso"].eq("validacion")].copy()

assert len(dev) == 12_537 and len(val) == 21_721
assert dev.index.intersection(val.index).empty

numeros = ["annual_inc", "dti", "delinq_2yrs", "fico_range_low", "loan_amnt"]
categorias = ["emp_length", "home_ownership", "term"]

# Limpieza idéntica para ambas cohortes; conserva el dato original en X_condiciones.
for campo in categorias:
    for tabla in (dev, val):
        texto = tabla[campo].astype("string").str.strip().replace("", pd.NA)
        tabla[campo] = texto.fillna("(sin dato)")

# Todos los parámetros se estiman exclusivamente con desarrollo.
medias = dev[numeros].mean()
escalas = dev[numeros].std(ddof=0).replace(0, 1)
niveles = {c: sorted(set(dev[c]) | {"(sin dato)"}) for c in categorias}


def transformar(tabla):
    bloques = [(tabla[numeros] - medias) / escalas]

    for c in categorias:
        niveles_fijos = pd.CategoricalDtype(categories=niveles[c])
        conocidas = tabla[c].where(tabla[c].isin(niveles[c]), pd.NA)
        serie = conocidas.astype(niveles_fijos)
        indicadores = pd.get_dummies(serie, prefix=c, prefix_sep="=", dtype=float)
        bloques.append(indicadores)

    return pd.concat(bloques, axis=1)


Z_dev = transformar(dev)
Z_val = transformar(val)

assert Z_dev.columns.equals(Z_val.columns)
assert Z_dev.notna().all().all() and Z_val.notna().all().all()

cols_base = [c for c in Z_dev if c != "loan_amnt" and not c.startswith("term=")]
Z_dev_base, Z_val_base = Z_dev[cols_base], Z_val[cols_base]

print("Con condiciones:", Z_dev.shape, Z_val.shape)
print("Básica:", Z_dev_base.shape, Z_val_base.shape)
print("Filas de 2011 con nivel nuevo, por campo:")
print(pd.Series({c: (~val[c].isin(niveles[c])).sum() for c in categorias}))


#%%
import sklearn
from sklearn.linear_model import LogisticRegression

print("scikit-learn:", sklearn.__version__)
print("Desarrollo:", Z_dev.shape, "| Validación:", Z_val.shape)

# %% Paso 1.18 · Regresión logística: desarrollo 2010 y validación 201

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)

y_dev = y_castigo.loc[Z_dev.index]
y_val = y_castigo.loc[Z_val.index]

assert Z_dev_base.index.equals(y_dev.index)
assert Z_val_base.index.equals(y_val.index)
assert (len(y_dev), int(y_dev.sum())) == (12_537, 1_757)
assert (len(y_val), int(y_val.sum())) == (21_721, 3_297)

# Una predicción por préstamo. El índice permite auditar luego cada resultado.
pred_2011 = pd.DataFrame(index=y_val.index)
pred_2011["Referencia constante"] = y_dev.mean()

modelos = {}
especificaciones = {
    "Logística básica": (Z_dev_base, Z_val_base),
    "Logística con condiciones": (Z_dev, Z_val),
}

for nombre, (X_entrenamiento, X_validacion) in especificaciones.items():
    modelo = LogisticRegression(solver="lbfgs", C=1.0, max_iter=2000)
    modelo.fit(X_entrenamiento, y_dev)
    modelos[nombre] = modelo

    columna_castigo = np.flatnonzero(modelo.classes_ == 1).item()
    pred_2011[nombre] = modelo.predict_proba(X_validacion)[:, columna_castigo]

resultados = []
for nombre, prob in pred_2011.items():
    resultados.append({
        "modelo": nombre,
        "AUC_ROC": roc_auc_score(y_val, prob),
        "AP": average_precision_score(y_val, prob),
        "Brier": brier_score_loss(y_val, prob),
        "Log_loss": log_loss(y_val, prob),
        "estimado_pct": 100 * prob.mean(),
        "observado_pct": 100 * y_val.mean(),
        "sesgo_pp": 100 * (prob.mean() - y_val.mean()),
    })

tabla_2011 = pd.DataFrame(resultados).set_index("modelo")
print(tabla_2011.round(4).to_string())

# %% Paso 1.19 · Calibración en 2011 con bandas definidas en 2010

import sklearn

nombre = "Logística con condiciones"
modelo = modelos[nombre]
columna_castigo = np.flatnonzero(modelo.classes_ == 1).item()

# Aprender los cortes solo sobre desarrollo.
p_dev = modelo.predict_proba(Z_dev)[:, columna_castigo]
_, cortes = pd.qcut(p_dev, q=10, retbins=True, duplicates="drop")
cortes[0], cortes[-1] = -np.inf, np.inf

# Aplicar los cortes a las predicciones de validación ya calculadas.
cal = pd.DataFrame({
    "probabilidad": pred_2011[nombre],
    "castigado": y_val,
})
cal["banda"] = pd.cut(cal["probabilidad"], bins=cortes, labels=False) + 1

assert len(cal) == 21_721
assert cal["banda"].notna().all()

tabla_cal = cal.groupby("banda").agg(
    prestamos=("castigado", "size"),
    castigos=("castigado", "sum"),
    prob_media=("probabilidad", "mean"),
    tasa_observada=("castigado", "mean"),
)

tabla_cal["estimado_pct"] = 100 * tabla_cal.pop("prob_media")
tabla_cal["observado_pct"] = 100 * tabla_cal.pop("tasa_observada")
tabla_cal["sesgo_pp"] = tabla_cal["estimado_pct"] - tabla_cal["observado_pct"]

print("scikit-learn:", sklearn.__version__)
print("Bandas definidas en 2010:", len(cortes) - 1)
print(tabla_cal.round(2).to_string())

#%% Paso 1.20 · Evaluación retrospectiva de la logística con condiciones en 2012

eval_2012 = X_condiciones.loc[
    particiones["uso"].eq("evaluacion_retrospectiva")
].copy()
y_2012 = y_castigo.loc[eval_2012.index]

assert (len(y_2012), int(y_2012.sum())) == (53_367, 8_644)

# Aplicar la misma limpieza utilizada en 2010 y 2011.
for c in categorias:
    texto = eval_2012[c].astype("string").str.strip().replace("", pd.NA)
    eval_2012[c] = texto.fillna("(sin dato)")

print("Filas de 2012 con categoría ausente en desarrollo:")
print(pd.Series({c: (~eval_2012[c].isin(niveles[c])).sum() for c in categorias}))

Z_2012 = transformar(eval_2012)
assert Z_2012.columns.equals(Z_dev.columns)
assert Z_2012.notna().all().all()

modelo_fijo = modelos["Logística con condiciones"]
columna_1 = np.flatnonzero(modelo_fijo.classes_ == 1).item()
p_2012 = modelo_fijo.predict_proba(Z_2012)[:, columna_1]

metricas_2012 = pd.Series({
    "AUC_ROC": roc_auc_score(y_2012, p_2012),
    "AP": average_precision_score(y_2012, p_2012),
    "Brier": brier_score_loss(y_2012, p_2012),
    "Log_loss": log_loss(y_2012, p_2012),
    "estimado_pct": 100 * p_2012.mean(),
    "observado_pct": 100 * y_2012.mean(),
    "sesgo_pp": 100 * (p_2012.mean() - y_2012.mean()),
})
print("\nMétricas de 2012:")
print(metricas_2012.round(4).to_string())

cal_2012 = pd.DataFrame({"probabilidad": p_2012, "castigado": y_2012})
cal_2012["banda"] = pd.cut(cal_2012["probabilidad"], bins=cortes, labels=False) + 1
assert cal_2012["banda"].notna().all()

bandas_2012 = cal_2012.groupby("banda").agg(
    prestamos=("castigado", "size"),
    castigos=("castigado", "sum"),
    prob_media=("probabilidad", "mean"),
    tasa_observada=("castigado", "mean"),
)
bandas_2012["estimado_pct"] = 100 * bandas_2012.pop("prob_media")
bandas_2012["observado_pct"] = 100 * bandas_2012.pop("tasa_observada")
bandas_2012["sesgo_pp"] = bandas_2012["estimado_pct"] - bandas_2012["observado_pct"]

print("\nCalibración de 2012 con los cortes de 2010:")
print(bandas_2012.round(2).to_string())

#%% CONTROL
vivienda = eval_2012["home_ownership"]
nuevos = ~vivienda.isin(niveles["home_ownership"])
bloque = Z_2012.filter(like="home_ownership=")

assert bloque.index.equals(vivienda.index)
assert nuevos.sum() == 42
assert vivienda.loc[nuevos].eq("NONE").all()

# Cada nivel conocido debe activar exactamente su indicador.
for nivel in niveles["home_ownership"]:
    np.testing.assert_array_equal(
        bloque[f"home_ownership={nivel}"].to_numpy(),
        vivienda.eq(nivel).to_numpy(),
    )

# Las 42 filas nuevas deben tener ceros en todo el bloque de vivienda.
assert bloque.loc[nuevos].eq(0).all().all()

print(f"Codificación de vivienda verificada en {len(vivienda):,} préstamos.")
print(f"Categoría NONE: {nuevos.sum()} casos con todos sus indicadores en cero.")

