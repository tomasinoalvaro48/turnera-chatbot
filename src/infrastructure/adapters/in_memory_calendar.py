"""Adapter de desarrollo del CalendarPort, en memoria.

Existe para poder levantar la app sin credenciales de Google (docs/implementacion/infraestructura.md,
rebanada S1). En S2 lo reemplaza `google_calendar.py`.
"""

from datetime import date

from core.domain.turno import Turno


class InMemoryCalendar:
    """Turnos en memoria: se pierden al reiniciar el proceso."""

    def __init__(self) -> None:
        self._turnos: list[Turno] = []

    def listar_turnos(self, fecha: date) -> list[Turno]:
        return [turno for turno in self._turnos if turno.fecha == fecha]

    def guardar_turno(self, turno: Turno) -> None:
        self._turnos.append(turno)
