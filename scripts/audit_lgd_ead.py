from pathlib import Path

from credit_risk.lgd_ead_audit import FECHAS, IMPORTES, auditar
from credit_risk.recuperos import resumir_recuperos
from credit_risk.sample import cargar_muestra


def main():
    raiz = Path(__file__).resolve().parents[1]
    datos, referencia = cargar_muestra(raiz, IMPORTES + FECHAS)
    cobertura, resumen = auditar(datos)
    if resumen["castigados"].sum() != referencia["castigos"]:
        raise ValueError("La población de castigos difiere del manifiesto.")
    importes = resumir_recuperos(datos)
    destino = raiz / "outputs/metrics/lgd_ead_v1"
    destino.mkdir(parents=True, exist_ok=True)
    cobertura.to_csv(destino / "cobertura.csv", index=False)
    resumen.to_csv(destino / "auditoria_castigos.csv", index=False)
    importes.to_csv(destino / "recuperos_por_cohorte.csv", index=False)
    print(importes.to_string(index=False))
    print(resumen.to_string(index=False))
    print("Castigos conciliados:", int(resumen["castigados"].sum()))
    print("Cobertura por campo:", destino / "cobertura.csv")


if __name__ == "__main__":
    main()
