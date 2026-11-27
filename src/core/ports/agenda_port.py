"""Puerto de persistencia de la Agenda del negocio.

Declara *que* necesita el Core, no *como* se hace (docs/desarrollo/arquitectura.md, regla 3).
El adapter concreto (Google Sheets, RNF10) se inyecta en main.py.
"""

from typing import Protocol

from core.domain.agenda import Agenda


class AgendaPort(Protocol):
    """Contrato de acceso a la Agenda del negocio."""

    def obtener_agenda(self) -> Agenda:
        """Devuelve la Agenda configurada actualmente."""

    def guardar_agenda(self, agenda: Agenda) -> None:
        """Persiste la Agenda actualizada."""
