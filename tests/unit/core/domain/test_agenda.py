"""Tests unitarios de la entidad Agenda.

Las franjas no viven aisladas: la Agenda es la entidad contenedora que reune las
jornadas del Dueno y los dias no laborales (RNF11 de docs/negocio/requerimientos.md). Valida
que una jornada nueva no pise a una ya registrada y que una fecha no se marque dos
veces como no laboral.

Derivados del tercer escenario de /features/registrar-jornada-laboral.feature, de los
escenarios de /features/registrar-dia-no-laboral.feature y de las reglas RNF11, RN04,
RN05 y RN06 (docs/negocio/requerimientos.md y docs/negocio/reglas-de-negocio.md).
"""

import pytest
from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.jornadas import una_jornada

from core.domain.agenda import Agenda
from core.domain.errors import DiaNoLaboralDuplicadoError, JornadaSolapadaError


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


# TRIANGULATE: una jornada en dias habiles distintos no colisiona con las existentes.


def test_agregar_una_jornada_en_dias_distintos_no_rechaza_y_no_muta_la_original():
    agenda = Agenda(jornadas=(una_jornada(dias_habiles=(0,)),))
    jornada_del_martes = una_jornada(dias_habiles=(1,))

    agenda_actualizada = agenda.agregar_jornada(jornada_del_martes)

    assert agenda.jornadas == (una_jornada(dias_habiles=(0,)),)
    assert agenda_actualizada.jornadas == (una_jornada(dias_habiles=(0,)), jornada_del_martes)


# Escenario: El dueno registra un dia no laboral en la Agenda.


def test_agregar_un_dia_no_laboral_no_muta_la_agenda_original():
    agenda = Agenda(jornadas=(una_jornada(),))
    navidad = un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Navidad")

    agenda_actualizada = agenda.agregar_dia_no_laboral(navidad)

    assert agenda.dias_no_laborales == ()
    assert agenda_actualizada.dias_no_laborales == (navidad,)
    assert agenda_actualizada.jornadas == (una_jornada(),)


# Escenario: El dueno intenta registrar un dia no laboral que ya esta marcado.


def test_un_dia_no_laboral_ya_marcado_se_rechaza_aunque_el_motivo_cambie():
    """RN06: la unica validacion de un dia no laboral es que su fecha no este ya marcada."""
    agenda = Agenda(dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(25, 12)),))

    with pytest.raises(DiaNoLaboralDuplicadoError) as error:
        agenda.agregar_dia_no_laboral(un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Otro"))

    assert str(error.value) == "Ese día ya está marcado como día no laboral"


# RN06: un dia no laboral no se valida contra las jornadas de trabajo, asi que
# puede caer en un dia habil de una jornada sin conflicto.


def test_un_dia_no_laboral_puede_caer_en_un_dia_habil_de_una_jornada():
    viernes = 4
    agenda = Agenda(jornadas=(una_jornada(dias_habiles=(viernes,)),))

    agenda_actualizada = agenda.agregar_dia_no_laboral(un_dia_no_laboral(fecha=una_fecha(13, 11)))

    assert agenda_actualizada.dias_no_laborales == (un_dia_no_laboral(fecha=una_fecha(13, 11)),)


# TRIANGULATE: la Agenda es contenedora de ambas colecciones (RNF11), asi que agregar
# una jornada no debe perder los dias no laborales ya marcados.


def test_agregar_una_jornada_no_pierde_los_dias_no_laborales():
    navidad = un_dia_no_laboral(fecha=una_fecha(25, 12))
    agenda = Agenda(dias_no_laborales=(navidad,))

    agenda_actualizada = agenda.agregar_jornada(una_jornada())

    assert agenda_actualizada.jornadas == (una_jornada(),)
    assert agenda_actualizada.dias_no_laborales == (navidad,)
