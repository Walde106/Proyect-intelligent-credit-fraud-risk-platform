"""Conciliación de previsiones al costo amortizado, por préstamo y por grupo."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")
CERO = Decimal("0.00")
CAUSAS = (
    "alta", "baja", "castigo", "traspaso_etapa", "efecto_etapa",
    "modificacion", "datos", "modelo", "escenario", "otros",
)


def importe_contable(ecl: float | Decimal) -> Decimal:
    """Redondea una sola vez el resultado ponderado individual del paso 5.5."""
    valor = Decimal(str(ecl))
    if not valor.is_finite() or valor < 0:
        raise ValueError("Revisar ECL individual antes de contabilizar")
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _validar_importe(valor: Decimal) -> None:
    if not isinstance(valor, Decimal):
        raise TypeError("Los importes contables requieren Decimal")
    if not valor.is_finite() or valor != valor.quantize(CENTAVO):
        raise ValueError("Se requiere un importe finito expresable en centavos")


@dataclass(frozen=True, order=True)
class Grupo:
    cartera: str
    moneda: str
    etapa: int

    def __post_init__(self) -> None:
        if not self.cartera.strip() or not self.moneda.strip():
            raise ValueError("Falta cartera o moneda")
        if type(self.etapa) is not int or self.etapa not in (1, 2, 3):
            raise ValueError("Etapa inválida")


@dataclass(frozen=True, order=True)
class Posicion:
    prestamo: str
    grupo: Grupo

    def __post_init__(self) -> None:
        if not self.prestamo.strip():
            raise ValueError("Falta el identificador de préstamo")


@dataclass(frozen=True)
class Movimiento:
    referencia: str
    fecha: date
    posicion: Posicion
    causa: str
    importe: Decimal
    etapa_destino: int | None = None


@dataclass(frozen=True)
class FilaConciliacion:
    apertura: Decimal
    movimientos: dict[str, Decimal]
    cierre_calculado: Decimal
    cierre_ecl: Decimal
    mayor_apertura: Decimal | None
    mayor_cierre: Decimal | None


@dataclass(frozen=True)
class Conciliacion:
    filas: dict[Grupo, FilaConciliacion]
    diferencias_prestamo: dict[Posicion, Decimal]

    @property
    def cuadra(self) -> bool:
        return not self.diferencias_prestamo and all(
            f.apertura == f.mayor_apertura and f.cierre_ecl == f.mayor_cierre
            for f in self.filas.values()
        )


def conciliar(
    desde: date,
    hasta: date,
    apertura: Mapping[Posicion, Decimal],
    cierre_ecl: Mapping[Posicion, Decimal],
    movimientos: Iterable[Movimiento],
    mayor_apertura: Mapping[Grupo, Decimal],
    mayor_cierre: Mapping[Grupo, Decimal],
) -> Conciliacion:
    """Concilia (desde, hasta]. El mayor declara saldos cero explícitos.

    Diferencia individual = apertura + movimientos - ECL contable de cierre.
    Las referencias de movimientos identifican líneas únicas en el período.
    """
    if desde >= hasta:
        raise ValueError("El cierre debe ser posterior a la apertura")
    for saldos in (apertura, cierre_ecl, mayor_apertura, mayor_cierre):
        for importe in saldos.values():
            _validar_importe(importe)
            if importe < 0:
                raise ValueError("Revisar saldo de previsión negativo")

    calculados = defaultdict(lambda: CERO, apertura)
    por_grupo = defaultdict(lambda: defaultdict(lambda: CERO))
    referencias = set()

    def aplicar(posicion: Posicion, causa: str, importe: Decimal) -> None:
        calculados[posicion] += importe
        por_grupo[posicion.grupo][causa] += importe

    for mov in movimientos:
        if not mov.referencia.strip() or mov.referencia in referencias:
            raise ValueError("Referencia de movimiento ausente o duplicada")
        referencias.add(mov.referencia)
        if not desde < mov.fecha <= hasta:
            raise ValueError(f"{mov.referencia}: movimiento fuera del período")
        _validar_importe(mov.importe)
        if mov.causa not in CAUSAS:
            raise ValueError(f"{mov.referencia}: causa desconocida")
        if mov.causa == "traspaso_etapa":
            origen = mov.posicion.grupo
            destino = Grupo(origen.cartera, origen.moneda, mov.etapa_destino)
            if destino == origen or mov.importe < 0:
                raise ValueError("Revisar etapa destino o importe del traspaso")
            aplicar(mov.posicion, mov.causa, -mov.importe)
            aplicar(Posicion(mov.posicion.prestamo, destino), mov.causa, mov.importe)
        else:
            if mov.etapa_destino is not None:
                raise ValueError("Solo el traspaso lleva etapa destino")
            if mov.causa in ("baja", "castigo") and mov.importe > 0:
                raise ValueError("La baja o castigo debe reducir la previsión")
            if mov.causa == "alta" and mov.importe < 0:
                raise ValueError("El alta debe aumentar la previsión")
            aplicar(mov.posicion, mov.causa, mov.importe)

    diferencias = {}
    inicios = defaultdict(lambda: CERO)
    cierres = defaultdict(lambda: CERO)
    for posicion in sorted(calculados.keys() | cierre_ecl.keys()):
        grupo = posicion.grupo
        inicios[grupo] += apertura.get(posicion, CERO)
        observado = cierre_ecl.get(posicion, CERO)
        cierres[grupo] += observado
        diferencia = calculados[posicion] - observado
        if diferencia:
            diferencias[posicion] = diferencia

    filas = {}
    for grupo in sorted(inicios.keys() | mayor_apertura.keys() | mayor_cierre.keys()):
        detalle = {causa: por_grupo[grupo][causa] for causa in CAUSAS}
        filas[grupo] = FilaConciliacion(
            inicios[grupo], detalle, inicios[grupo] + sum(detalle.values(), CERO),
            cierres[grupo], mayor_apertura.get(grupo), mayor_cierre.get(grupo),
        )
    return Conciliacion(filas, diferencias)
