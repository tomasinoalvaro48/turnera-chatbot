"""Adapter en memoria del ConversacionPort.

Para desarrollo local y tests: la app arranca sin infraestructura externa, igual que
`in_memory_agenda.py` y `in_memory_calendar.py`. El contexto vive en el proceso, asi que se pierde
al reiniciar y no sirve para produccion: el adapter definitivo (propiedades custom de Chatwoot o un
store propio) se decide en docs/implementacion/conversacion.md.
"""

from core.domain.conversacion import Conversacion


class InMemoryConversacion:
    """Contexto de las conversaciones en un diccionario por `conversacion_id`."""

    def __init__(self, conversaciones: list[Conversacion] | None = None) -> None:
        self._conversaciones = {
            conversacion.conversacion_id: conversacion for conversacion in (conversaciones or [])
        }

    def obtener(self, conversacion_id: int) -> Conversacion | None:
        """Devuelve el contexto de esa conversacion, o None si no hay ninguno guardado."""
        return self._conversaciones.get(conversacion_id)

    def guardar(self, conversacion: Conversacion) -> None:
        """Persiste el contexto actualizado."""
        self._conversaciones[conversacion.conversacion_id] = conversacion
