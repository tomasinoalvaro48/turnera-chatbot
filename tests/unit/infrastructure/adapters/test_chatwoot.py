"""Tests de la traduccion de errores del adapter de Chatwoot (regla 11).

docs/desarrollo/testing.md deja los adapters afuera de las pruebas: lo unico que se prueba
es que las fallas de httpx salgan del adapter como `MensajeriaNoDisponibleError`, con un
cliente falso inyectado (`httpx.MockTransport`), sin red. La forma exacta de los pedidos
no se testea aca; se verifica contra un Chatwoot real cuando el Dueño configure el token.
"""

import httpx
import pytest

from core.domain.errors import MensajeriaNoDisponibleError
from infrastructure.adapters.chatwoot import ChatwootMessaging

MENSAJE_MENSAJERIA_CAIDA = "No se pudo contactar a Chatwoot"

BASE_URL = "https://chatwoot.test"


def un_adapter(handler) -> ChatwootMessaging:
    cliente = httpx.Client(transport=httpx.MockTransport(handler), base_url=BASE_URL)
    return ChatwootMessaging(
        base_url=BASE_URL,
        cuenta="1",
        token="token-de-prueba",
        cliente=cliente,
    )


def una_respuesta_500(pedido: httpx.Request) -> httpx.Response:
    return httpx.Response(500, json={"error": "boom"})


def un_error_de_red(pedido: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("sin red", request=pedido)


@pytest.mark.parametrize(
    "handler",
    [una_respuesta_500, un_error_de_red],
    ids=["respuesta-500", "sin-red"],
)
def test_una_falla_al_enviar_un_mensaje_sale_como_error_de_mensajeria(handler):
    adapter = un_adapter(handler)

    with pytest.raises(MensajeriaNoDisponibleError) as error:
        adapter.enviar_mensaje(conversacion_id=7, texto="Hola")

    assert str(error.value) == MENSAJE_MENSAJERIA_CAIDA


def test_una_falla_al_derivar_a_humano_sale_como_error_de_mensajeria():
    adapter = un_adapter(una_respuesta_500)

    with pytest.raises(MensajeriaNoDisponibleError) as error:
        adapter.derivar_a_humano(conversacion_id=7)

    assert str(error.value) == MENSAJE_MENSAJERIA_CAIDA


# TRIANGULATE: el adapter no traduce lo que no es una falla.


def test_una_respuesta_exitosa_no_lanza_nada():
    adapter = un_adapter(lambda pedido: httpx.Response(200, json={}))

    adapter.enviar_mensaje(conversacion_id=7, texto="Hola")
    adapter.derivar_a_humano(conversacion_id=7)
