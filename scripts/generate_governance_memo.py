"""Generar desde el registro y los informes verificados del paso 9.4."""

from pathlib import Path

from reporting.genai_memo import generar

if __name__ == "__main__":
    print("Borrador generado para revisión humana:", generar(Path(__file__).resolve().parents[1]))
