"""Puerto de persistencia del contexto de la conversacion.

Declara *que* necesita el Core (RNF03), no *como* se hace (docs/desarrollo/arquitectura.md, regla 3). El
adapter concreto se inyecta en `main.py`: en memoria para desarrollo y tests, y el definitivo
(propiedades custom de Chatwoot o un store propio) cuando se decida (docs/implementacion/conversacion.md).
"""

from typing import Protocol

from core.domain.conversacion import Conversacion


class ConversacionPort(Protocol):
    """Contrato de acceso al contexto de las conversaciones."""

    def obtener(self, conversacion_id: int) -> Conversacion | None:
        """Devuelve el contexto de esa conversacion, o None si no hay ninguno guardado."""

    def guardar(self, conversacion: Conversacion) -> None:
        """Persiste el contexto actualizado."""
