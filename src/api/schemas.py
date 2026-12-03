"""Contrato JSON de la API local del scorecard WoE de ICFRM."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Contrato(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


Categoria = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Prestamo(Contrato):
    annual_inc: Annotated[float, Field(ge=0, description="Ingreso anual declarado, en USD.")] | None
    dti: Annotated[float, Field(ge=0, description="Deuda/ingreso en porcentaje: 15 significa 15 %.")] | None
    delinq_2yrs: Annotated[int, Field(ge=0, description="Conteo de moras en los últimos dos años.")] | None
    fico_range_low: Annotated[int, Field(ge=300, le=850, description="Límite inferior FICO.")] | None
    loan_amnt: Annotated[float, Field(gt=0, description="Monto del préstamo en USD.")]
    emp_length: Categoria | None
    home_ownership: Categoria | None
    term: Literal["36 months", "60 months"]


class Solicitud(Contrato):
    version_modelo: Literal["scorecard_v1"]
    moneda: Literal["USD"]
    unidad_dti: Literal["porcentaje"]
    prestamo: Prestamo


class Respuesta(Contrato):
    version_modelo: Literal["scorecard_v1"]
    modelo_sha256: str
    registro_sha256: str
    evento: Literal["castigo durante la vida observada"]
    probabilidad: Annotated[float, Field(ge=0, le=1)]
