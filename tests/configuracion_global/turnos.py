"""Turnos de prueba y zona horaria del negocio.

Los ejemplos del .feature son del 13/11/2026 en America/Argentina/Buenos_Aires,
asi que `a_las` y `un_turno` usan esa fecha por defecto. El escenario del dia no laboral
usa el 25/12/2026, de ahi el parametro `mes`.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from core.domain.turno import Turno

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


def a_las(hora: int, minuto: int, dia: int = 13, mes: int = 11) -> datetime:
    """Datetime tz-aware de 2026; por defecto, el 13/11/2026 de los ejemplos."""
    return datetime(2026, mes, dia, hora, minuto, tzinfo=ZONA)


def un_turno(**cambios):
    """Turno valido por defecto; cada test cambia solo lo que necesita."""
    datos = {
        "nombre": "Alvaro",
        "telefono": "3402666666",
        "hora_inicio": a_las(15, 0),
        "hora_fin": a_las(15, 30),
    }
    datos.update(cambios)
    return Turno(**datos)
