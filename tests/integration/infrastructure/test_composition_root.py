"""Tests de integracion del composition root.

Verifican que `build_app` arme un grafo coherente: los casos de uso comparten los mismos
adapters, asi que lo que registra uno lo ve el otro. No prueban adapters contra servicios
reales (docs/testing-strategy.md).
"""

import pytest
from fastapi.testclient import TestClient

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.jornadas import una_jornada
from core.domain.errors import MensajeriaNoDisponibleError
from core.use_cases.informar_turnos import DiaMarcadoNoLaboral
from infrastructure.adapters.chatwoot import ChatwootMessaging
from main import build_app

MENSAJE_CHATWOOT_SIN_CONFIGURAR = (
    "Chatwoot no está configurado: faltan variables de entorno (ver docs/env.template)"
)


def test_el_composition_root_arma_una_app_que_responde():
    cliente = TestClient(build_app())

    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


def test_los_casos_de_uso_comparten_los_adapters_del_grafo():
    dependencias = build_app().state.dependencias

    dependencias.registrar_jornada_laboral.ejecutar(una_jornada())
    dependencias.registrar_dia_no_laboral.ejecutar(un_dia_no_laboral(fecha=una_fecha(13, 11)))
    resultado = dependencias.informar_turnos.ejecutar([una_fecha(13, 11)])

    assert resultado == (
        DiaMarcadoNoLaboral(
            fecha=una_fecha(13, 11),
            motivo="Navidad",
            mensaje="Ese día no se trabaja",
        ),
    )


# La mensajeria se arma con las variables del ambiente; sin ellas, la app arranca igual y
# falla recien cuando alguien intenta usar Chatwoot (docs/infraestructura.md, S4a).


def test_sin_configuracion_de_chatwoot_el_grafo_arranca_igual(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "")

    dependencias = build_app().state.dependencias

    with pytest.raises(MensajeriaNoDisponibleError) as error:
        dependencias.mensajeria.enviar_mensaje(conversacion_id=7, texto="Hola")

    assert str(error.value) == MENSAJE_CHATWOOT_SIN_CONFIGURAR


def test_con_configuracion_de_chatwoot_el_grafo_arma_el_adapter(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "https://chatwoot.test")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "1")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "token-de-prueba")

    dependencias = build_app().state.dependencias

    assert isinstance(dependencias.mensajeria, ChatwootMessaging)
