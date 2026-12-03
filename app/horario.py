"""Horario de recepción de pedidos para llevar (hora CDMX).

El local cierra a las 19:00 (Lun–Vie) y 18:00 (Sáb–Dom), pero los pedidos se cortan
15 minutos antes para que la cocina alcance a prepararlos.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Mexico_City")

# weekday(): 0 = lunes … 6 = domingo  ->  (apertura, corte de pedidos)
ENTRE_SEMANA = (time(9, 0), time(18, 45))
FIN_DE_SEMANA = (time(10, 0), time(17, 45))
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def ahora() -> datetime:
    return datetime.now(TZ)


def ventana(dt: datetime) -> tuple[time, time]:
    return FIN_DE_SEMANA if dt.weekday() >= 5 else ENTRE_SEMANA


def acepta_pedidos(dt: datetime) -> bool:
    apertura, corte = ventana(dt)
    return apertura <= dt.time() < corte


def hhmm(t: time) -> str:
    return f"{t.hour}:{t.minute:02d}"


def proxima_apertura(dt: datetime) -> str:
    apertura, _ = ventana(dt)
    if dt.time() < apertura:
        return f"hoy a las {hhmm(apertura)}"
    manana = dt + timedelta(days=1)
    return f"mañana {DIAS[manana.weekday()]} a las {hhmm(ventana(manana)[0])}"


def aviso_cerrado(dt: datetime) -> str:
    return (f"Por ahora no recibimos pedidos. Volvemos {proxima_apertura(dt)}. "
            f"Horario de pedidos: Lun–Vie {hhmm(ENTRE_SEMANA[0])}–{hhmm(ENTRE_SEMANA[1])}, "
            f"Sáb–Dom {hhmm(FIN_DE_SEMANA[0])}–{hhmm(FIN_DE_SEMANA[1])}.")


def para_cliente() -> dict:
    """Ventanas en minutos desde medianoche, para que el navegador use los mismos números."""
    m = lambda t: t.hour * 60 + t.minute  # noqa: E731
    return {
        "entre_semana": [m(ENTRE_SEMANA[0]), m(ENTRE_SEMANA[1])],
        "fin_de_semana": [m(FIN_DE_SEMANA[0]), m(FIN_DE_SEMANA[1])],
    }
