"""Caso de uso RegistrarTurno.

Coordina la entidad Turno con el CalendarPort. No hace requests HTTP, no parsea
JSON de terceros y no sabe nada de Google Calendar (docs/architecture.md, reglas
6 y 10).
"""

from datetime import timedelta

from core.domain.errors import HorarioOcupadoError
from core.domain.turno import Turno
from core.ports.calendar_port import CalendarPort

MENSAJE_TURNO_REGISTRADO = "Turno registrado"
MENSAJE_HORARIO_OCUPADO = "Ese horario ya está ocupado"


class RegistrarTurno:
    """Registra un turno si su horario esta disponible."""

    def __init__(self, calendar_port: CalendarPort) -> None:
        self._calendar_port = calendar_port

    def ejecutar(self, turno: Turno) -> str:
        """Registra el turno y devuelve el mensaje de confirmacion.

        Lanza HorarioOcupadoError si otro turno ya ocupa esa franja.
        """
        if self._hay_superposicion(turno):
            raise HorarioOcupadoError(MENSAJE_HORARIO_OCUPADO)

        self._calendar_port.guardar_turno(turno)
        return MENSAJE_TURNO_REGISTRADO

    def _hay_superposicion(self, turno: Turno) -> bool:
        """RN02: tambien hay que mirar el dia anterior.

        Un turno que arranco 23:45 y termina 00:30 pertenece al dia anterior,
        pero sigue ocupando la franja de la madrugada.
        """
        turnos_cercanos = self._calendar_port.listar_turnos(turno.fecha)
        turnos_cercanos += self._calendar_port.listar_turnos(turno.fecha - timedelta(days=1))

        return any(turno.se_solapa_con(confirmado) for confirmado in turnos_cercanos)
