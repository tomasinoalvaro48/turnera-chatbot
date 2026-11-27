"""Caso de uso ConsultarDisponibilidad.

El cliente pregunta por los turnos de una o mas fechas (RF12, features/conversacion/
consultar-disponibilidad.feature) y el bot responde los horarios de cada una. Compone
`InformarTurnos`: la disponibilidad se calcula en un solo lugar y este caso de uso no reimplementa
ninguna regla.

No avanza un borrador ni pide confirmacion: es una consulta. Deja el contexto en
`esperando_intencion`, listo para el proximo mensaje (docs/implementacion/conversacion.md).
"""

from datetime import date, datetime

from core.domain.conversacion import Conversacion, EstadoConversacion
from core.ports.conversacion_port import ConversacionPort
from core.ports.messaging_port import MessagingPort
from core.use_cases.informar_turnos import InformarTurnos, mensaje_de


class ConsultarDisponibilidad:
    """Responde los horarios disponibles de una o mas fechas."""

    def __init__(
        self,
        informar_turnos: InformarTurnos,
        conversaciones: ConversacionPort,
        mensajeria: MessagingPort,
    ) -> None:
        self._informar_turnos = informar_turnos
        self._conversaciones = conversaciones
        self._mensajeria = mensajeria

    def ejecutar(
        self, conversacion: Conversacion, fechas: tuple[date, ...], ahora: datetime
    ) -> None:
        """Responde un mensaje por fecha, en el orden pedido, y guarda el contexto."""
        for resultado in self._informar_turnos.ejecutar(fechas):
            self._mensajeria.enviar_mensaje(conversacion.conversacion_id, mensaje_de(resultado))

        self._conversaciones.guardar(
            Conversacion(
                conversacion_id=conversacion.conversacion_id,
                actualizado_en=ahora,
                estado=EstadoConversacion.ESPERANDO_INTENCION,
                telefono=conversacion.telefono,
            )
        )
