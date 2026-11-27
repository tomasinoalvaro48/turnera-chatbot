"""Tests unitarios del caso de uso RegistrarDiaNoLaboral.

Derivados de los escenarios GIVEN-WHEN-THEN de
/features/registrar-dia-no-laboral.feature.

El caso de uso se prueba con un fake del AgendaPort: el dia no laboral es
configuracion del negocio y vive fuera del Core (Google Sheets, RNF10). No se le
inyecta ClockPort a proposito: RN04 dice que una fecha pasada es valida, asi que
este caso de uso no tiene como saber que dia es hoy (RN04 de docs/negocio/reglas-de-negocio.md).

Los mensajes de la especificacion se afirman como literales propios de este archivo,
no importados del Core: si importara las constantes de produccion, el test
verificaria que el codigo coincide consigo mismo.
"""

import pytest
from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.dobles import FakeAgendaPort
from configuracion_global.jornadas import una_jornada

from core.domain.agenda import Agenda
from core.domain.errors import DiaNoLaboralDuplicadoError
from core.use_cases.registrar_dia_no_laboral import RegistrarDiaNoLaboral

MENSAJE_DIA_REGISTRADO = "Día no laboral registrado"
MENSAJE_DIA_YA_MARCADO = "Ese día ya está marcado como día no laboral"


# Escenario: El dueno registra un dia no laboral.


def test_registra_el_dia_no_laboral_y_responde_con_el_mensaje_de_confirmacion():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    dia = un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Navidad")

    resultado = RegistrarDiaNoLaboral(agenda_port).ejecutar(dia)

    assert resultado == MENSAJE_DIA_REGISTRADO
    assert agenda_port.agendas_guardadas[0].dias_no_laborales == (dia,)


def test_registra_varios_dias_no_laborales_incluido_uno_sin_motivo():
    """Primer escenario del .feature: la tabla trae cuatro filas, una sin motivo."""
    agenda_port = FakeAgendaPort(Agenda())
    caso_de_uso = RegistrarDiaNoLaboral(agenda_port)

    caso_de_uso.ejecutar(un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Navidad"))
    caso_de_uso.ejecutar(un_dia_no_laboral(fecha=una_fecha(10, 10), motivo="Vacaciones"))
    caso_de_uso.ejecutar(un_dia_no_laboral(fecha=una_fecha(11, 10), motivo="Vacaciones"))
    caso_de_uso.ejecutar(un_dia_no_laboral(fecha=una_fecha(13, 11), motivo=""))

    assert agenda_port.agendas_guardadas[-1].dias_no_laborales == (
        un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Navidad"),
        un_dia_no_laboral(fecha=una_fecha(10, 10), motivo="Vacaciones"),
        un_dia_no_laboral(fecha=una_fecha(11, 10), motivo="Vacaciones"),
        un_dia_no_laboral(fecha=una_fecha(13, 11), motivo=""),
    )


# Escenario: El dueno intenta registrar un dia no laboral que ya esta marcado.


def test_falla_cuando_la_fecha_ya_esta_marcada_y_no_guarda_nada():
    agenda_port = FakeAgendaPort(
        Agenda(dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(25, 12)),)),
    )

    with pytest.raises(DiaNoLaboralDuplicadoError) as error:
        RegistrarDiaNoLaboral(agenda_port).ejecutar(
            un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Otro"),
        )

    assert str(error.value) == MENSAJE_DIA_YA_MARCADO
    assert agenda_port.agendas_guardadas == []


# Escenario: El dueno registra un dia no laboral en una fecha pasada.


def test_registra_un_dia_no_laboral_en_el_pasado():
    """RN04: si hoy es 14/11/2026, marcar el 10/10/2026 por "Vacaciones" es valido."""
    agenda_port = FakeAgendaPort(Agenda())
    vacaciones = un_dia_no_laboral(fecha=una_fecha(10, 10), motivo="Vacaciones")

    resultado = RegistrarDiaNoLaboral(agenda_port).ejecutar(vacaciones)

    assert resultado == MENSAJE_DIA_REGISTRADO
    assert agenda_port.agendas_guardadas[0].dias_no_laborales == (vacaciones,)


# TRIANGULATE: registrar un dia no laboral no debe borrar las jornadas ya guardadas;
# las dos colecciones viven en la misma Agenda (RNF11).


def test_registrar_un_dia_no_laboral_conserva_las_jornadas_de_la_agenda():
    jornada = una_jornada()
    agenda_port = FakeAgendaPort(Agenda(jornadas=(jornada,)))

    RegistrarDiaNoLaboral(agenda_port).ejecutar(un_dia_no_laboral(fecha=una_fecha(25, 12)))

    agenda_guardada = agenda_port.agendas_guardadas[0]
    assert agenda_guardada.jornadas == (jornada,)
    assert agenda_guardada.dias_no_laborales == (un_dia_no_laboral(fecha=una_fecha(25, 12)),)
