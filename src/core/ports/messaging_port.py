"""Puerto de mensajeria con el cliente.

Declara *que* necesita el Core, no *como* se hace (docs/desarrollo/arquitectura.md, regla 3). El
adapter concreto (Chatwoot) se inyecta en `main.py`.

El aviso al cliente cuando el bot no entiende la peticion es un `enviar_mensaje` aparte:
el texto es contenido del negocio y se define con su especificacion (rebanada S4b).
"""

from typing import Protocol


class MessagingPort(Protocol):
    """Contrato de mensajeria con el cliente."""

    def enviar_mensaje(self, conversacion_id: int, texto: str) -> None:
        """Envia un texto al cliente por la conversacion (RNF06)."""

    def derivar_a_humano(self, conversacion_id: int) -> None:
        """Pasa la conversacion al Dueno para que vea el mensaje y conteste (RNF07)."""
