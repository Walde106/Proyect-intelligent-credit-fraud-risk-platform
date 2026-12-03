"""Materializa un modelo Power BI de importación con agregados verificados."""

import base64
import json
from pathlib import Path

from governance.model_registry import escribir_atomico
from reporting.dashboard_data import preparar_vistas


def tabla_bim(nombre, filas):
    columnas = []
    conversiones = []
    for campo, ejemplo in filas[0].items():
        if type(ejemplo) is int:
            tipo, tipo_m = "int64", "Int64.Type"
        elif type(ejemplo) is float:
            tipo, tipo_m = "double", "type number"
        else:
            tipo, tipo_m = "string", "type text"
        c = dict(name=campo, dataType=tipo, sourceColumn=campo, summarizeBy="none")
        if campo in ("Estimado", "Observado", "Selección simulada"):
            c["formatString"] = "0.00%"
        elif tipo == "double":
            c["formatString"] = "0.000000" if nombre == "Modelos" else "0.00"
        columnas.append(c)
        conversiones.append('{"' + campo + '", ' + tipo_m + '}')
    contenido = json.dumps(filas, ensure_ascii=False, allow_nan=False).encode("utf-8")
    blob = base64.b64encode(contenido).decode("ascii")
    expresion = ["let", f'    Datos = Json.Document(Binary.FromText("{blob}", BinaryEncoding.Base64)),',
                 "    Tabla = Table.FromRecords(Datos),",
                 '    Tipos = Table.TransformColumnTypes(Tabla, {' + ", ".join(conversiones) + '}, "en-US")',
                 "in", "    Tipos"]
    return dict(name=nombre, columns=columnas, partitions=[dict(name=nombre, mode="import",
                source=dict(type="m", expression=expresion))])


def preparar(raiz):
    vistas = preparar_vistas(raiz)
    modelo = {"name": "ICFRM", "compatibilityLevel": 1601, "model": {"culture": "es-AR",
              "defaultPowerBIDataSourceVersion": "powerBI_V3",
              "tables": [tabla_bim(k, v) for k, v in vistas.items()]}}
    carpeta = raiz / "dashboards/powerbi"
    destino = carpeta / "ICFRM.SemanticModel/model.bim"
    escribir_atomico(destino, (json.dumps(modelo, indent=2, ensure_ascii=False)+"\n").encode())
    return carpeta / "ICFRM.pbip"


if __name__ == "__main__":
    print("Proyecto listo para abrir y actualizar en Power BI Desktop:", preparar(Path(__file__).resolve().parents[1]))
