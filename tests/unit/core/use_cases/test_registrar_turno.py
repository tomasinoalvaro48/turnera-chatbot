"""Tests unitarios del caso de uso RegistrarTurno.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/registrar-turno.feature y de
/features/validar-registrar-turno-dia-no-laborable.feature, y de las reglas de negocio
RN01, RN02, RN03 y RN09 (docs/negocio/reglas-de-negocio.md).

El caso de uso se prueba con fakes del CalendarPort, del ClockPort y del AgendaPort:
nunca se llama a Google Calendar, a Chatwoot ni al reloj del sistema. Ver
docs/desarrollo/testing.md (Fase 1) y la regla 10 de docs/desarrollo/arquitectura.md.

Los mensajes de la especificacion se afirman como literales propios de este
archivo, no importados del Core: si importara las constantes de produccion, el
test verifiaria que el codigo coincide consigo mismo.
"""

import pytest
from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.dobles import FakeAgendaPort, FakeCalendarPort, FakeClock
from configuracion_global.turnos import a_las, un_turno

from core.domain.agenda import Agenda
from core.domain.errors import DiaNoLaboralError, HorarioOcupadoError, TurnoEnElPasadoError
from core.use_cases.registrar_turno import RegistrarTurno

MENSAJE_CONFIRMACION = "Turno registrado"
MENSAJE_HORARIO_OCUPADO = "Ese horario ya está ocupado"
MENSAJE_TURNO_EN_EL_PASADO = "No se puede registrar un turno en un horario ya pasado"
MENSAJE_DIA_NO_LABORAL = "Día no laboral"


def un_registrador(calendar, ahora=None, agenda=None):
    """RegistrarTurno con reloj fijo y Agenda vacia: por defecto, la medianoche del 13/11/2026."""
    return RegistrarTurno(
        calendar,
        FakeClock(ahora if ahora is not None else a_las(0, 0)),
        FakeAgendaPort(agenda if agenda is not None else Agenda()),
    )


def una_agenda_con_dia_no_laboral(fecha):
    """Agenda con un unico dia no laboral: RegistrarTurno no mira las jornadas."""
    return Agenda(dias_no_laborales=(un_dia_no_laboral(fecha=fecha),))


# Escenario: El cliente registra un turno con horario disponible.


def test_registra_el_turno_y_responde_con_el_mensaje_de_confirmacion():
    calendar = FakeCalendarPort()
    turno = un_turno()

    resultado = un_registrador(calendar).ejecutar(turno)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno]


# Escenario: El cliente intenta registrar un turno en un horario ya ocupado.


def test_falla_cuando_el_horario_ya_esta_ocupado_y_no_registra_nada():
    turno_confirmado = un_turno(nombre="Alvaro")
    nuevo_turno = un_turno(nombre="Bruno")
    calendar = FakeCalendarPort([turno_confirmado])

    with pytest.raises(HorarioOcupadoError) as error:
        un_registrador(calendar).ejecutar(nuevo_turno)

    assert str(error.value) == MENSAJE_HORARIO_OCUPADO
    assert calendar.turnos_guardados == []


# RN01 (docs/negocio/reglas-de-negocio.md): 15:30-16:00 y 16:00-16:30 son dos turnos validos.


def test_registra_un_turno_consecutivo_a_otro_ya_confirmado():
    turno_previo = un_turno(nombre="Alvaro", hora_inicio=a_las(15, 30), hora_fin=a_las(16, 0))
    turno_siguiente = un_turno(nombre="Bruno", hora_inicio=a_las(16, 0), hora_fin=a_las(16, 30))
    calendar = FakeCalendarPort([turno_previo])

    resultado = un_registrador(calendar).ejecutar(turno_siguiente)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno_siguiente]


# Escenario: El cliente intenta registrar un turno que se superpone con uno que
# cruza la medianoche (RN02, docs/negocio/reglas-de-negocio.md).


def test_falla_cuando_un_turno_del_dia_anterior_cruza_la_medianoche():
    turno_nocturno = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(23, 45),
        hora_fin=a_las(0, 30, dia=14),
    )
    nuevo_turno = un_turno(
        nombre="Bruno",
        hora_inicio=a_las(0, 15, dia=14),
        hora_fin=a_las(1, 0, dia=14),
    )
    calendar = FakeCalendarPort([turno_nocturno])

    with pytest.raises(HorarioOcupadoError) as error:
        un_registrador(calendar).ejecutar(nuevo_turno)

    assert str(error.value) == MENSAJE_HORARIO_OCUPADO
    assert calendar.turnos_guardados == []


def test_registra_un_turno_de_madrugada_que_arranca_cuando_termina_el_nocturno():
    turno_nocturno = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(23, 45),
        hora_fin=a_las(0, 30, dia=14),
    )
    nuevo_turno = un_turno(
        nombre="Bruno",
        hora_inicio=a_las(0, 30, dia=14),
        hora_fin=a_las(1, 0, dia=14),
    )
    calendar = FakeCalendarPort([turno_nocturno])

    resultado = un_registrador(calendar).ejecutar(nuevo_turno)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [nuevo_turno]


# Escenario: El cliente intenta registrar un turno con fecha anterior a hoy
# (RN03 y RF06, docs/negocio/reglas-de-negocio.md y docs/negocio/requerimientos.md).


def test_falla_cuando_la_fecha_del_turno_es_anterior_a_hoy():
    turno_ayer = un_turno()
    calendar = FakeCalendarPort()

    with pytest.raises(TurnoEnElPasadoError) as error:
        un_registrador(calendar, ahora=a_las(8, 0, dia=14)).ejecutar(turno_ayer)

    assert str(error.value) == MENSAJE_TURNO_EN_EL_PASADO
    assert calendar.turnos_guardados == []


def test_falla_cuando_la_hora_del_turno_de_hoy_ya_paso():
    """RF06: no alcanza con comparar la fecha, la hora tambien importa."""
    turno_de_la_tarde = un_turno()
    calendar = FakeCalendarPort()

    with pytest.raises(TurnoEnElPasadoError) as error:
        un_registrador(calendar, ahora=a_las(18, 0)).ejecutar(turno_de_la_tarde)

    assert str(error.value) == MENSAJE_TURNO_EN_EL_PASADO
    assert calendar.turnos_guardados == []


# TRIANGULATE: el turno nocturno del dia anterior no puede bloquear la noche del
# dia siguiente. La busqueda en fecha - 1 dia (RN02) no debe dar falsos positivos.


def test_registra_un_turno_tarde_en_el_dia_siguiente_al_nocturno():
    turno_nocturno = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(23, 45),
        hora_fin=a_las(0, 30, dia=14),
    )
    turno_de_la_noche_siguiente = un_turno(
        nombre="Bruno",
        hora_inicio=a_las(22, 0, dia=14),
        hora_fin=a_las(23, 0, dia=14),
    )
    calendar = FakeCalendarPort([turno_nocturno])

    resultado = un_registrador(calendar).ejecutar(turno_de_la_noche_siguiente)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno_de_la_noche_siguiente]


# Escenario: El cliente intenta agendar turno en un dia no laborable.


def test_falla_cuando_la_fecha_esta_marcada_como_dia_no_laboral():
    """El .feature de este escenario solo define el dia no laboral, sin jornada."""
    agenda = una_agenda_con_dia_no_laboral(una_fecha(25, 12))
    calendar = FakeCalendarPort()
    turno_de_navidad = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(14, 30, dia=25, mes=12),
        hora_fin=a_las(15, 0, dia=25, mes=12),
    )

    with pytest.raises(DiaNoLaboralError) as error:
        un_registrador(calendar, agenda=agenda).ejecutar(turno_de_navidad)

    assert str(error.value) == MENSAJE_DIA_NO_LABORAL
    assert calendar.turnos_guardados == []


# RN09 (docs/negocio/reglas-de-negocio.md): el dia no laboral se valida primero, asi que gana sobre
# las demas reglas de negocio.


def test_el_dia_no_laboral_gana_sobre_el_turno_en_el_pasado():
    agenda = una_agenda_con_dia_no_laboral(una_fecha(13, 11))
    calendar = FakeCalendarPort()

    with pytest.raises(DiaNoLaboralError) as error:
        un_registrador(calendar, ahora=a_las(18, 0), agenda=agenda).ejecutar(un_turno())

    assert str(error.value) == MENSAJE_DIA_NO_LABORAL
    assert calendar.turnos_guardados == []


def test_el_dia_no_laboral_gana_sobre_el_horario_ocupado():
    agenda = una_agenda_con_dia_no_laboral(una_fecha(13, 11))
    calendar = FakeCalendarPort([un_turno(nombre="Alvaro")])

    with pytest.raises(DiaNoLaboralError) as error:
        un_registrador(calendar, agenda=agenda).ejecutar(un_turno(nombre="Bruno"))

    assert str(error.value) == MENSAJE_DIA_NO_LABORAL
    assert calendar.turnos_guardados == []


# TRIANGULATE: la comparacion es por fecha completa, no por dia y mes. Un dia no laboral
# de otro anio, o del dia anterior, no puede bloquear un turno valido.


def test_un_dia_no_laboral_de_otro_anio_no_bloquea_el_turno():
    agenda = una_agenda_con_dia_no_laboral(una_fecha(25, 12, 2027))
    calendar = FakeCalendarPort()
    turno_de_navidad_2026 = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(14, 30, dia=25, mes=12),
        hora_fin=a_las(15, 0, dia=25, mes=12),
    )

    resultado = un_registrador(calendar, agenda=agenda).ejecutar(turno_de_navidad_2026)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno_de_navidad_2026]


def test_un_dia_no_laboral_del_dia_anterior_no_bloquea_el_turno():
    agenda = una_agenda_con_dia_no_laboral(una_fecha(13, 11))
    calendar = FakeCalendarPort()
    turno_del_dia_siguiente = un_turno(
        nombre="Bruno",
        hora_inicio=a_las(15, 0, dia=14),
        hora_fin=a_las(15, 30, dia=14),
    )

    resultado = un_registrador(calendar, agenda=agenda).ejecutar(turno_del_dia_siguiente)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno_del_dia_siguiente]
