"""Tests unitarios de la entidad Agenda.

Las franjas no viven aisladas: la Agenda es la entidad contenedora que reune las
jornadas del Dueno y valida que una jornada nueva no pise a una ya registrada.

Derivados del tercer escenario de /features/registrar-jornada-laboral.feature y de
la regla RNF11 (docs/requirements.md).
"""

import pytest
from configuracion_global.jornadas import una_jornada

from core.domain.agenda import Agenda
from core.domain.errors import JornadaSolapadaError


# Escenario: El dueno intenta registrar una jornada laboral en un horario ya
# ocupado por otra jornada laboral.


def test_una_jornada_que_pisa_a_otra_en_un_dia_habil_compartido_se_rechaza():
    agenda = Agenda(jornadas=(una_jornada(franjas=(((19, 30), (21, 0)),)),))
    jornada_nueva = una_jornada(
        franjas=(((7, 0), (17, 0)), ((18, 0), (20, 0))),
        duracion_turno=60,
        dias_habiles=(3,),
    )

    with pytest.raises(JornadaSolapadaError) as error:
        agenda.agregar_jornada(jornada_nueva)

    assert str(error.value) == "Esta jornada se solapa con otra"
