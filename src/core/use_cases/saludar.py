"""Caso de uso Saludar.

La primera respuesta de la conversacion: el bot se presenta con el nombre del Dueno
(features/conversacion/saludo.feature). El nombre sale de `DatosDelNegocioPort`, no de la Agenda:
son datos del negocio y no la configuracion de jornadas (issue #42).

El texto es contenido del negocio y vive aca, no en el adapter de mensajeria. El caso de uso no
consulta disponibilidad ni toca el calendario: solo responde y deja el contexto listo para la
proxima intencion (docs/implementacion/conversacion.md).
"""

from datetime import datetime

from core.domain.conversacion import Conversacion, EstadoConversacion
from core.ports.conversacion_port import ConversacionPort
from core.ports.datos_del_negocio_port import DatosDelNegocioPort
from core.ports.messaging_port import MessagingPort

MENSAJE_BIENVENIDA = (
    "¡Hola! Soy el asistente de {nombre_del_dueno} "
    "¿Querés reservar un turno, consultar disponibilidad, o cancelar un turno?"
)


class Saludar:
    """Presenta al bot y deja la conversacion esperando una intencion."""

    def __init__(
        self,
        datos_del_negocio: DatosDelNegocioPort,
        conversaciones: ConversacionPort,
        mensajeria: MessagingPort,
    ) -> None:
        self._datos_del_negocio = datos_del_negocio
        self._conversaciones = conversaciones
        self._mensajeria = mensajeria

    def ejecutar(self, conversacion: Conversacion, ahora: datetime) -> None:
        """Responde la bienvenida y guarda el contexto en `esperando_intencion`."""
        datos = self._datos_del_negocio.obtener_datos_del_negocio()
        self._mensajeria.enviar_mensaje(
            conversacion.conversacion_id,
            MENSAJE_BIENVENIDA.format(nombre_del_dueno=datos.nombre_del_dueno),
        )
        self._conversaciones.guardar(
            Conversacion(
                conversacion_id=conversacion.conversacion_id,
                actualizado_en=ahora,
                estado=EstadoConversacion.ESPERANDO_INTENCION,
                telefono=conversacion.telefono,
            )
        )
