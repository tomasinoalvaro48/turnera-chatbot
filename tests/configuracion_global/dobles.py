"""Dobles de prueba de los puertos.

En memoria y sin llamadas externas: el Core se testea sin tocar Google Calendar,
Chatwoot ni el reloj del sistema (docs/testing-strategy.md, Fase 1).
"""


class FakeCalendarPort:
    """Doble de prueba en memoria del CalendarPort."""

    def __init__(self, turnos_confirmados=None):
        self._turnos = list(turnos_confirmados or [])
        self.turnos_guardados = []

    def listar_turnos(self, fecha):
        return [turno for turno in self._turnos if turno.fecha == fecha]

    def guardar_turno(self, turno):
        self._turnos.append(turno)
        self.turnos_guardados.append(turno)


class FakeAgendaPort:
    """Doble de prueba en memoria del AgendaPort.

    Se construye con la Agenda inicial de forma explicita: asi este modulo no
    importa la entidad de dominio y los tests de otras features siguen
    colectando mientras la Agenda todavia no existe.
    """

    def __init__(self, agenda):
        self._agenda = agenda
        self.agendas_guardadas = []

    def obtener_agenda(self):
        return self._agenda

    def guardar_agenda(self, agenda):
        self._agenda = agenda
        self.agendas_guardadas.append(agenda)


class FakeClock:
    """Doble de prueba del ClockPort: devuelve siempre el mismo instante."""


    def __init__(self, ahora):
        self._ahora = ahora

    def ahora(self):
        return self._ahora
