"""Tests unitarios del caso de uso RegistrarJornadaLaboral.

Derivados de los escenarios GIVEN-WHEN-THEN de
/features/registrar-jornada-laboral.feature.

El caso de uso se prueba con un fake del AgendaPort: la jornada es configuracion
del negocio y vive fuera del Core (Google Sheets, RNF10), asi que nunca se llama
al servicio real. Ver docs/desarrollo/testing.md (Fase 1) y la regla 10 de
docs/desarrollo/arquitectura.md.

Los mensajes de la especificacion se afirman como literales propios de este
archivo, no importados del Core: si importara las constantes de produccion, el
test verifiaria que el codigo coincide consigo mismo.
"""

import pytest
from configuracion_global.dobles import FakeAgendaPort
from configuracion_global.jornadas import una_jornada

from core.domain.agenda import Agenda
from core.domain.errors import JornadaSolapadaError
from core.use_cases.registrar_jornada_laboral import RegistrarJornadaLaboral

MENSAJE_JORNADA_ACTUALIZADA = "Jornada Laboral Actualizada"
MENSAJE_JORNADA_SOLAPADA = "Esta jornada se solapa con otra"


# Escenario: El dueno registra o actualiza su jornada laboral.


def test_registra_la_jornada_y_responde_con_el_mensaje_de_confirmacion():
    agenda_port = FakeAgendaPort(Agenda())
    jornada = una_jornada()

    resultado = RegistrarJornadaLaboral(agenda_port).ejecutar(jornada)

    assert resultado == MENSAJE_JORNADA_ACTUALIZADA
    assert agenda_port.agendas_guardadas[0].jornadas == (jornada,)


# Escenario: El dueno intenta registrar una jornada laboral en un horario ya
# ocupado por otra jornada laboral.


def test_falla_cuando_la_jornada_se_solapa_con_otra_y_no_guarda_nada():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(franjas=(((19, 30), (21, 0)),)),)))
    jornada_nueva = una_jornada(
        franjas=(((7, 0), (17, 0)), ((18, 0), (20, 0))),
        duracion_turno=60,
        dias_habiles=(3,),
    )

    with pytest.raises(JornadaSolapadaError) as error:
        RegistrarJornadaLaboral(agenda_port).ejecutar(jornada_nueva)

    assert str(error.value) == MENSAJE_JORNADA_SOLAPADA
    assert agenda_port.agendas_guardadas == []
