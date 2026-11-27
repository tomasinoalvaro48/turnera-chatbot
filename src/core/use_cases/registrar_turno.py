"""Caso de uso RegistrarTurno.

Coordina la entidad Turno con el CalendarPort y con la configuracion del negocio
(AgendaPort). No hace requests HTTP, no parsea JSON de terceros y no sabe nada de
Google Calendar ni de Google Sheets (docs/desarrollo/arquitectura.md, reglas 6 y 10).
"""

from datetime import timedelta

from core.domain.errors import DiaNoLaboralError, HorarioOcupadoError, TurnoEnElPasadoError
from core.domain.turno import Turno
from core.ports.agenda_port import AgendaPort
from core.ports.calendar_port import CalendarPort
from core.ports.clock_port import ClockPort

MENSAJE_TURNO_REGISTRADO = "Turno registrado"
MENSAJE_HORARIO_OCUPADO = "Ese horario ya está ocupado"
MENSAJE_TURNO_EN_EL_PASADO = "No se puede registrar un turno en un horario ya pasado"
MENSAJE_DIA_NO_LABORAL = "Día no laboral"


class RegistrarTurno:
    """Registra un turno si su horario esta disponible."""

    def __init__(
        self,
        calendar_port: CalendarPort,
        clock: ClockPort,
        agenda_port: AgendaPort,
    ) -> None:
        self._calendar_port = calendar_port
        self._clock = clock
        self._agenda_port = agenda_port

    def ejecutar(self, turno: Turno) -> str:
        """Registra el turno y devuelve el mensaje de confirmacion.

        Lanza DiaNoLaboralError si la fecha esta marcada como no laboral (RN09: se valida
        antes que el resto), TurnoEnElPasadoError si la fecha y hora ya pasaron (RN03) y
        HorarioOcupadoError si otro turno ya ocupa esa franja (RN01, RN02).
        """
        if self._es_dia_no_laboral(turno):
            raise DiaNoLaboralError(MENSAJE_DIA_NO_LABORAL)

        if turno.hora_inicio < self._clock.ahora():
            raise TurnoEnElPasadoError(MENSAJE_TURNO_EN_EL_PASADO)

        if self._hay_superposicion(turno):
            raise HorarioOcupadoError(MENSAJE_HORARIO_OCUPADO)

        self._calendar_port.guardar_turno(turno)
        return MENSAJE_TURNO_REGISTRADO

    def _es_dia_no_laboral(self, turno: Turno) -> bool:
        """RN09: si el dia entero esta cerrado, las demas validaciones no aportan nada."""
        agenda = self._agenda_port.obtener_agenda()
        return any(dia.fecha == turno.fecha for dia in agenda.dias_no_laborales)

    def _hay_superposicion(self, turno: Turno) -> bool:
        """RN02: tambien hay que mirar el dia anterior.

        Un turno que arranco 23:45 y termina 00:30 pertenece al dia anterior,
        pero sigue ocupando la franja de la madrugada.
        """
        turnos_cercanos = self._calendar_port.listar_turnos(turno.fecha)
        turnos_cercanos += self._calendar_port.listar_turnos(turno.fecha - timedelta(days=1))

        return any(turno.se_solapa_con(confirmado) for confirmado in turnos_cercanos)
