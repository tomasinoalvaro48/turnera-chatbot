"""Puerto de persistencia de turnos en calendario.

Declara *que* necesita el Core, no *como* se hace (docs/desarrollo/arquitectura.md, regla 3).
El adapter concreto (Google Calendar) se inyecta en main.py.
"""

from datetime import date
from typing import Protocol

from core.domain.turno import Turno


class CalendarPort(Protocol):
    """Contrato de acceso al calendario de turnos."""

    def listar_turnos(self, fecha: date) -> list[Turno]:
        """Devuelve los turnos ya confirmados para esa fecha."""

    def guardar_turno(self, turno: Turno) -> None:
        """Persiste el turno confirmado."""
