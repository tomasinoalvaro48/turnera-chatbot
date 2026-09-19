"""Adaptador entre el DTO del webhook y el caso de uso de conversacion (reglas 7 y 9).

El webhook solo traduce HTTP y delega en un `ProcesadorDeMensajes`; el Core no puede conocer
`MensajeEntrante`, que es un DTO de la API. Este adaptador es el unico que cruza esa frontera: saca
el id de la conversacion y el texto del DTO, y llama al caso de uso.

Cuando lleguen las otras features de conversacion, aca tambien va a vivir la decision de a que caso
de uso corresponde el mensaje, segun la intencion y el paso de la charla.
"""

from core.use_cases.pedir_turno import PedirTurno
from infrastructure.api.dtos import MensajeEntrante


class ProcesadorDeConversacion:
    """Implementacion de `ProcesadorDeMensajes` sobre el caso de uso del Core."""

    def __init__(self, pedir_turno: PedirTurno) -> None:
        self._pedir_turno = pedir_turno

    def procesar(self, mensaje: MensajeEntrante) -> None:
        """Le pasa el mensaje del cliente al caso de uso de conversacion."""
        self._pedir_turno.ejecutar(mensaje.conversacion_id, mensaje.texto, mensaje.telefono)
