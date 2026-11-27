"""Adapter de desarrollo del AgendaPort, en memoria.

Existe para poder levantar la app sin credenciales de Google (docs/implementacion/infraestructura.md,
rebanada S1). En S3 lo reemplaza `google_sheets.py`. Los tests del Core no lo usan: ellos
tienen sus propios dobles en `tests/configuracion_global`.
"""

from core.domain.agenda import Agenda


class InMemoryAgenda:
    """Agenda en memoria: se pierde al reiniciar el proceso."""

    def __init__(self, agenda: Agenda | None = None) -> None:
        self._agenda = agenda if agenda is not None else Agenda()

    def obtener_agenda(self) -> Agenda:
        return self._agenda

    def guardar_agenda(self, agenda: Agenda) -> None:
        self._agenda = agenda
