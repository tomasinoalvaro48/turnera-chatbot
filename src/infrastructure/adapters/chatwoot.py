"""Adapter de MessagingPort sobre la API REST de Chatwoot.

Endpoints verificados contra el swagger de Chatwoot (ver docs/implementacion/infraestructura.md):

- `POST /api/v1/accounts/{cuenta}/conversations/{id}/messages` (RNF06), con el cuerpo
  `{"content": ..., "message_type": "outgoing"}`.
- `POST /api/v1/accounts/{cuenta}/conversations/{id}/toggle_status` (RNF07), con
  `{"status": "open"}`: asi la conversacion queda del lado del Dueno. Asignar un agente
  (`/assignments`) necesita el id del Dueno, que hoy no esta configurado.
- El token viaja en el header `api_access_token`.

Las fallas de httpx se traducen a `MensajeriaNoDisponibleError` (regla 11 de
docs/desarrollo/arquitectura.md): el Core nunca ve excepciones de la libreria. El cliente HTTP se
puede inyectar, y los tests le pasan uno con `MockTransport`.

Se registra cada llamada saliente por consola, para verificar la integracion contra la instancia de
`chatwoot-selfhost` (docs/implementacion/infraestructura.md). El token nunca se registra.
"""

import logging

import httpx

from core.domain.errors import MensajeriaNoDisponibleError

RUTA_MENSAJES = "/api/v1/accounts/{cuenta}/conversations/{conversacion}/messages"
RUTA_ESTADO = "/api/v1/accounts/{cuenta}/conversations/{conversacion}/toggle_status"

ESTADO_ABIERTA = "open"
MENSAJE_MENSAJERIA_CAIDA = "No se pudo contactar a Chatwoot"
ESPERA_DE_CHATWOOT = 10.0

logger = logging.getLogger(__name__)


class ChatwootMessaging:
    """Implementacion de MessagingPort sobre la API de Chatwoot."""

    def __init__(
        self,
        base_url: str,
        cuenta: str,
        token: str,
        cliente: httpx.Client | None = None,
    ) -> None:
        self._cuenta = cuenta
        self._cliente = (
            cliente
            if cliente is not None
            else httpx.Client(
                base_url=base_url,
                headers={"api_access_token": token},
                timeout=ESPERA_DE_CHATWOOT,
            )
        )

    def enviar_mensaje(self, conversacion_id: int, texto: str) -> None:
        """Responde al cliente por la conversacion (RNF06)."""
        self._pedir(
            RUTA_MENSAJES,
            {"content": texto, "message_type": "outgoing"},
            conversacion_id,
        )

    def derivar_a_humano(self, conversacion_id: int) -> None:
        """Pasa la conversacion a abierta, para que la vea el Dueno (RNF07)."""
        self._pedir(RUTA_ESTADO, {"status": ESTADO_ABIERTA}, conversacion_id)

    def _pedir(self, ruta: str, cuerpo: dict[str, str], conversacion_id: int) -> None:
        destino = ruta.format(cuenta=self._cuenta, conversacion=conversacion_id)
        # El cuerpo es la respuesta que sale hacia el cliente: se registra para poder seguir la
        # integracion a mano. El token viaja en el cliente y no pasa por aca.
        logger.info("Chatwoot: POST %s %s", destino, cuerpo)
        try:
            respuesta = self._cliente.post(destino, json=cuerpo)
            logger.info("Chatwoot: %s respondio %s", destino, respuesta.status_code)
            respuesta.raise_for_status()
        except httpx.HTTPError as error:
            logger.error("Chatwoot no respondio en %s: %s", destino, error)
            raise MensajeriaNoDisponibleError(MENSAJE_MENSAJERIA_CAIDA) from error
