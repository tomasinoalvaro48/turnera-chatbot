"""Test de integracion del endpoint de salud.

Sirve para verificar que la app arranca y que el wiring del composition root no explota.
"""

from fastapi.testclient import TestClient

from infrastructure.api.app import create_app
from infrastructure.api.dtos import MensajeEntrante


class ProcesadorNulo:
    """Colaborador vacio: el health no procesa mensajes."""

    def procesar(self, mensaje: MensajeEntrante) -> None:
        pass


def test_el_health_responde_ok():
    cliente = TestClient(create_app(ProcesadorNulo(), "un-secreto"))

    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}
