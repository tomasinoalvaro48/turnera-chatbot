"""Puerto de tiempo.

El Core nunca lee el reloj del sistema: eso lo haria no determinista y no
testeable. Pide la hora actual por este puerto y en los tests se inyecta un
reloj fijo (docs/desarrollo/testing.md, Fase 1).
"""

from datetime import datetime
from typing import Protocol


class ClockPort(Protocol):
    """Contrato del reloj del sistema."""

    def ahora(self) -> datetime:
        """Devuelve el instante actual, con zona horaria."""
