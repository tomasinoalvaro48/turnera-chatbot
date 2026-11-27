"""Adapter de ClockPort: el reloj del sistema en la zona del negocio.

La zona llega por constructor desde `main.py` (regla 12 de docs/desarrollo/arquitectura.md): este
adapter no lee variables de entorno ni sabe de donde salen.
"""

from datetime import datetime
from zoneinfo import ZoneInfo


class SystemClock:
    """Reloj del sistema, en la zona horaria del negocio."""

    def __init__(self, zona: ZoneInfo) -> None:
        self._zona = zona

    def ahora(self) -> datetime:
        """Instante actual, tz-aware, en la zona del negocio."""
        return datetime.now(self._zona)
