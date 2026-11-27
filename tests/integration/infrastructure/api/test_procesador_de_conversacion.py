"""Test de integracion del adaptador entre el webhook y el caso de uso de conversacion.

Fase 2 de docs/desarrollo/testing.md: se mockea el caso de uso y se prueba solo la traduccion del DTO
a la llamada del Core. El Core no puede conocer `MensajeEntrante`, que es un DTO de la API
(regla 9 de docs/desarrollo/arquitectura.md); este adaptador es el que cruza esa frontera.
"""

from infrastructure.api.dtos import MensajeEntrante
from infrastructure.api.procesador_de_conversacion import ProcesadorDeConversacion


class PedirTurnoFalso:
    """Caso de uso doble: registra con que se lo llamo."""

    def __init__(self) -> None:
        self.llamadas: list[tuple[int, str, str | None]] = []

    def ejecutar(self, conversacion_id: int, texto: str, telefono: str | None = None) -> None:
        self.llamadas.append((conversacion_id, texto, telefono))


def test_le_pasa_al_caso_de_uso_el_id_de_la_conversacion_y_el_texto():
    pedir_turno = PedirTurnoFalso()

    ProcesadorDeConversacion(pedir_turno).procesar(
        MensajeEntrante(conversacion_id=7, texto="quiero sacar un turno")
    )

    assert pedir_turno.llamadas == [(7, "quiero sacar un turno", None)]


def test_le_pasa_tambien_el_telefono_del_cliente():
    pedir_turno = PedirTurnoFalso()

    ProcesadorDeConversacion(pedir_turno).procesar(
        MensajeEntrante(
            conversacion_id=7,
            texto="quiero sacar un turno",
            telefono="+5493402666666",
        )
    )

    assert pedir_turno.llamadas == [(7, "quiero sacar un turno", "+5493402666666")]
