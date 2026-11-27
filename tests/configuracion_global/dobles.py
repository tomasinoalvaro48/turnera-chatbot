"""Dobles de prueba de los puertos.

En memoria y sin llamadas externas: el Core se testea sin tocar Google Calendar,
Chatwoot ni el reloj del sistema (docs/desarrollo/testing.md, Fase 1).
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


class FakeConversacionPort:
    """Doble de prueba en memoria del ConversacionPort.

    Guarda lo que reciba y no importa la entidad de dominio: igual que el resto de este modulo,
    tiene que seguir colectando mientras el Core de conversacion todavia no existe.
    """

    def __init__(self, conversaciones=None):
        self._conversaciones = {
            conversacion.conversacion_id: conversacion for conversacion in (conversaciones or [])
        }
        self.conversaciones_guardadas = []

    def obtener(self, conversacion_id):
        return self._conversaciones.get(conversacion_id)

    def guardar(self, conversacion):
        self._conversaciones[conversacion.conversacion_id] = conversacion
        self.conversaciones_guardadas.append(conversacion)


class FakeInterpretador:
    """Doble de prueba del interpretador: devuelve la intencion que el test le pide por texto.

    El interprete real traduce texto libre y tiene sus propios tests; aca se lo reemplaza para
    probar la maquina de estados del caso de uso (docs/implementacion/conversacion.md).
    """

    def __init__(self, intenciones=None):
        self._intenciones = dict(intenciones or {})
        self.textos_recibidos = []

    def interpretar(self, texto, conversacion):
        self.textos_recibidos.append(texto)
        return self._intenciones[texto]


class FakeMessagingPort:
    """Doble de prueba en memoria del MessagingPort."""

    def __init__(self):
        self.mensajes = []
        self.derivaciones = []

    def enviar_mensaje(self, conversacion_id, texto):
        self.mensajes.append((conversacion_id, texto))

    def derivar_a_humano(self, conversacion_id):
        self.derivaciones.append(conversacion_id)


class FakeDatosDelNegocio:
    """Doble de prueba del DatosDelNegocioPort: devuelve los datos con los que se construyo."""

    def __init__(self, datos):
        self._datos = datos

    def obtener_datos_del_negocio(self):
        return self._datos
