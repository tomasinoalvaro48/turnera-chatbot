"""Tests unitarios de la entidad de dominio Conversacion.

El vocabulario de estados es contrato con la especificacion: los nombres de `EstadoConversacion` son
los que nombran los `.feature` de /features/conversacion, y los casos de uso los leen para saber en que
paso va la charla (RNF03 y docs/implementacion/conversacion.md).

Un paso nuevo del flujo entra por aca antes de que lo use un caso de uso: el estado nace junto al
`.feature` que lo nombra. Dominio puro: sin puertos, sin reloj y sin persistencia (docs/desarrollo/arquitectura.md,
reglas 5, 6 y 12).
"""

import pytest

from core.domain.conversacion import EstadoConversacion


# Los pasos que la especificacion ya nombra y el codigo todavia no: los dos de la hora que escribe el
# cliente (interpretar-horas) y los dos de la cancelacion (cancelar-turno).


@pytest.mark.parametrize(
    ("estado", "valor"),
    [
        (
            EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA,
            "esperando_desambiguacion_de_hora",
        ),
        (EstadoConversacion.ESPERANDO_ELECCION_DE_TURNO, "esperando_eleccion_de_turno"),
        (EstadoConversacion.CONFIRMANDO_CANCELACION, "confirmando_cancelacion"),
        (EstadoConversacion.ELIGIENDO_TURNO_A_CANCELAR, "eligiendo_turno_a_cancelar"),
    ],
    ids=[
        "esperando-la-desambiguacion-de-la-hora",
        "esperando-la-eleccion-del-turno",
        "confirmando-la-cancelacion",
        "eligiendo-el-turno-a-cancelar",
    ],
)
def test_el_estado_tiene_el_nombre_que_le_da_la_especificacion(estado, valor):
    assert estado.value == valor
