"""Tests unitarios del caso de uso InformarTurnos.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/informar-turnos.feature.

La disponibilidad se calcula a partir de la jornada (franjas, duracion_turno,
dias_habiles) y de los turnos ya ocupados: la jornada sale del AgendaPort y los
turnos del CalendarPort, asi que el caso de uso se prueba con dobles en memoria
(docs/desarrollo/testing.md, Fase 1).

Los mensajes de la especificacion se afirman como literales propios de este archivo,
no importados del Core: si importaramos las constantes de produccion, el test
verificaria que el codigo coincide consigo mismo.
"""

from datetime import date, time

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.dobles import FakeAgendaPort, FakeCalendarPort, FakeClock
from configuracion_global.jornadas import una_jornada
from configuracion_global.turnos import a_las, un_turno

from core.domain.agenda import Agenda
from core.domain.turno_elegido import TurnoElegido
from core.use_cases.informar_turnos import (
    DiaFueraDeJornada,
    DiaMarcadoNoLaboral,
    DiaYaPasado,
    HorariosDisponibles,
    InformarTurnos,
)


def un_reloj(ahora=None):
    """Reloj fijo para los escenarios que no hablan del dia de hoy.

    Por defecto, una fecha anterior a todas las que se consultan: asi RN10 no descarta ningun
    horario y los escenarios que no son del dia de hoy siguen afirmando lo mismo.
    """
    return FakeClock(ahora if ahora is not None else a_las(12, 0, dia=1, mes=10))


# Escenario: El cliente solicita ver los turnos disponibles para un dia.


def test_informa_los_horarios_disponibles_de_un_dia():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort(
        [
            un_turno(nombre="Alvaro", telefono="3402666666", hora_inicio=a_las(15, 0), hora_fin=a_las(15, 30)),
            un_turno(nombre="Pedro", telefono="5555555555", hora_inicio=a_las(18, 30), hora_fin=a_las(19, 0)),
            un_turno(
                nombre="Pepe",
                telefono="7777457777",
                hora_inicio=a_las(14, 0, dia=14),
                hora_fin=a_las(14, 30, dia=14),
            ),
        ]
    )

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([date(2026, 11, 13)])

    assert resultado == (
        HorariosDisponibles(
            fecha=date(2026, 11, 13),
            horarios=(
                time(14, 0),
                time(14, 30),
                time(15, 30),
                time(16, 0),
                time(16, 30),
                time(17, 0),
                time(17, 30),
                time(18, 0),
                time(19, 0),
                time(19, 30),
            ),
        ),
    )


# Escenario: El cliente solicita ver los turnos disponibles para mas de un dia.


def test_informa_los_horarios_disponibles_de_mas_de_un_dia():
    agenda_port = FakeAgendaPort(
        Agenda(
            jornadas=(
                una_jornada(
                    franjas=(((10, 0), (12, 0)), ((14, 0), (20, 0))),
                    duracion_turno=30,
                ),
            )
        )
    )
    calendar_port = FakeCalendarPort(
        [
            un_turno(nombre="Alvaro", telefono="3402666666", hora_inicio=a_las(15, 0), hora_fin=a_las(15, 30)),
            un_turno(nombre="Pedro", telefono="5555555555", hora_inicio=a_las(18, 30), hora_fin=a_las(19, 0)),
            un_turno(
                nombre="Miguel",
                telefono="6666666666",
                hora_inicio=a_las(14, 0, dia=14),
                hora_fin=a_las(14, 30, dia=14),
            ),
            un_turno(
                nombre="Pepe",
                telefono="7777457777",
                hora_inicio=a_las(11, 0, dia=15),
                hora_fin=a_las(11, 30, dia=15),
            ),
        ]
    )

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([date(2026, 11, 13), date(2026, 11, 14)])

    assert resultado == (
        HorariosDisponibles(
            fecha=date(2026, 11, 13),
            horarios=(
                time(10, 0),
                time(10, 30),
                time(11, 0),
                time(11, 30),
                time(14, 0),
                time(14, 30),
                time(15, 30),
                time(16, 0),
                time(16, 30),
                time(17, 0),
                time(17, 30),
                time(18, 0),
                time(19, 0),
                time(19, 30),
            ),
        ),
        HorariosDisponibles(
            fecha=date(2026, 11, 14),
            horarios=(
                time(10, 0),
                time(10, 30),
                time(11, 0),
                time(11, 30),
                time(14, 30),
                time(15, 0),
                time(15, 30),
                time(16, 0),
                time(16, 30),
                time(17, 0),
                time(17, 30),
                time(18, 0),
                time(18, 30),
                time(19, 0),
                time(19, 30),
            ),
        ),
    )


# Esquema del escenario: El cliente solicita ver los turnos disponibles para un dia
# que no coincide con la jornada laboral del dueno.


def test_informa_que_un_dia_no_es_parte_de_la_jornada_laboral():
    jornada = una_jornada(
        franjas=(((10, 0), (12, 0)), ((14, 0), (20, 0))),
        duracion_turno=30,
        dias_habiles=(0, 1, 2, 3, 4),
    )
    agenda_port = FakeAgendaPort(Agenda(jornadas=(jornada,)))
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([date(2026, 11, 14)])

    assert resultado == (
        DiaFueraDeJornada(
            fecha=date(2026, 11, 14),
            jornadas=(jornada,),
            mensaje="Ese día no es parte de la jornada laboral",
        ),
    )


# Escenario: El cliente solicita ver los turnos disponibles para un dia que esta
# registrado como dia no laboral.


def test_informa_que_un_dia_marcado_no_laboral_no_se_trabaja():
    """El .feature de este escenario solo define los dias no laborales, asi que se usa la
    jornada por defecto (dias 0-5): el 10/10/2026 es sabado y cae dentro, con lo que la
    unica causa es la marcacion."""
    agenda_port = FakeAgendaPort(
        Agenda(
            jornadas=(una_jornada(),),
            dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(10, 10), motivo="Vacaciones"),),
        )
    )
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([una_fecha(10, 10)])

    assert resultado == (
        DiaMarcadoNoLaboral(
            fecha=una_fecha(10, 10),
            motivo="Vacaciones",
            mensaje="Ese día no se trabaja",
        ),
    )


# RN07: una fecha marcada como no laboral que ademas no pertenece a ninguna jornada
# (11/10/2026 es domingo) informa las dos causas. La regla no define un orden, asi que
# el test compara el conjunto de resultados.


def test_informa_las_dos_causas_cuando_la_fecha_esta_marcada_y_fuera_de_la_jornada():
    jornada = una_jornada(dias_habiles=(0, 1, 2, 3, 4, 5))
    agenda_port = FakeAgendaPort(
        Agenda(
            jornadas=(jornada,),
            dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(11, 10), motivo="Vacaciones"),),
        )
    )
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([una_fecha(11, 10)])

    assert set(resultado) == {
        DiaMarcadoNoLaboral(
            fecha=una_fecha(11, 10),
            motivo="Vacaciones",
            mensaje="Ese día no se trabaja",
        ),
        DiaFueraDeJornada(
            fecha=una_fecha(11, 10),
            jornadas=(jornada,),
            mensaje="Ese día no es parte de la jornada laboral",
        ),
    }


# TRIANGULATE: bordes de la grilla que la especificacion no ejemplifica.


def test_una_franja_que_no_se_divide_exacto_descarta_el_resto_final():
    """La franja 14:00-15:10 con turnos de 30 min ofrece 14:00 y 14:30: el turno de 15:00
    no entra completo en la franja, asi que no se ofrece."""
    agenda_port = FakeAgendaPort(
        Agenda(jornadas=(una_jornada(franjas=(((14, 0), (15, 10)),)),))
    )
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([date(2026, 11, 13)])

    assert resultado == (
        HorariosDisponibles(fecha=date(2026, 11, 13), horarios=(time(14, 0), time(14, 30))),
    )


def test_un_turno_ocupado_que_pisa_parcialmente_descarta_los_horarios_que_toca():
    """Un turno de 15:15 a 15:45 no coincide con la grilla de 30 min, pero tapa los
    horarios de 15:00 y de 15:30."""
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort([un_turno(hora_inicio=a_las(15, 15), hora_fin=a_las(15, 45))])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([date(2026, 11, 13)])

    assert resultado == (
        HorariosDisponibles(
            fecha=date(2026, 11, 13),
            horarios=(
                time(14, 0),
                time(14, 30),
                time(16, 0),
                time(16, 30),
                time(17, 0),
                time(17, 30),
                time(18, 0),
                time(18, 30),
                time(19, 0),
                time(19, 30),
            ),
        ),
    )


def test_los_horarios_de_varias_jornadas_del_mismo_dia_se_juntan_ordenados():
    """RNF11: la Agenda puede tener varias jornadas; las que atienden ese dia suman sus
    horarios en una sola lista ordenada."""
    viernes = (4,)
    agenda_port = FakeAgendaPort(
        Agenda(
            jornadas=(
                una_jornada(franjas=(((9, 0), (10, 0)),), dias_habiles=viernes),
                una_jornada(franjas=(((14, 0), (15, 0)),), dias_habiles=viernes),
            )
        )
    )
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).ejecutar([date(2026, 11, 13)])

    assert resultado == (
        HorariosDisponibles(
            fecha=date(2026, 11, 13),
            horarios=(
                time(9, 0),
                time(9, 30),
                time(14, 0),
                time(14, 30),
            ),
        ),
    )


# Escenario: El cliente solicita ver los turnos disponibles para el dia de hoy (RN10).


def test_los_horarios_de_hoy_que_ya_pasaron_no_se_ofrecen():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort([un_turno()])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj(a_las(16, 10))).ejecutar(
        [date(2026, 11, 13)]
    )

    assert resultado == (
        HorariosDisponibles(
            fecha=date(2026, 11, 13),
            horarios=(
                time(16, 30),
                time(17, 0),
                time(17, 30),
                time(18, 0),
                time(18, 30),
                time(19, 0),
                time(19, 30),
            ),
        ),
    )


def test_el_horario_que_arranca_ahora_mismo_si_se_ofrece():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort()

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj(a_las(16, 0))).ejecutar(
        [date(2026, 11, 13)]
    )

    assert resultado == (
        HorariosDisponibles(
            fecha=date(2026, 11, 13),
            horarios=(
                time(16, 0),
                time(16, 30),
                time(17, 0),
                time(17, 30),
                time(18, 0),
                time(18, 30),
                time(19, 0),
                time(19, 30),
            ),
        ),
    )


# Escenario: El cliente pide los turnos disponibles para un dia que ya paso (RN11).


def test_informa_que_un_dia_ya_pasado_no_se_ofrece():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj(a_las(16, 10))).ejecutar(
        [date(2026, 11, 12)]
    )

    assert resultado == (DiaYaPasado(fecha=date(2026, 11, 12), mensaje="Ese día ya pasó"),)


# RN11 consecuencia 2: la marca del dia no laboral gana sobre la fecha pasada (RN09).


def test_un_dia_no_laboral_del_pasado_informa_la_marca_y_no_el_paso():
    agenda_port = FakeAgendaPort(
        Agenda(
            jornadas=(una_jornada(),),
            dias_no_laborales=(un_dia_no_laboral(fecha=una_fecha(12, 11), motivo="Vacaciones"),),
        )
    )
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj(a_las(16, 10))).ejecutar(
        [date(2026, 11, 12)]
    )

    assert resultado == (
        DiaMarcadoNoLaboral(
            fecha=date(2026, 11, 12),
            motivo="Vacaciones",
            mensaje="Ese día no se trabaja",
        ),
    )


# Escenario: el cliente confirma un horario concreto (confirmar-turno.feature).


def test_turno_elegido_devuelve_la_franja_que_arranca_a_esa_hora():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).turno_elegido(
        date(2026, 11, 13), time(15, 30)
    )

    assert resultado == TurnoElegido(
        fecha=date(2026, 11, 13),
        hora_inicio=time(15, 30),
        hora_fin=time(16, 0),
    )


def test_turno_elegido_de_un_horario_ocupado_es_none():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort([un_turno()])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).turno_elegido(
        date(2026, 11, 13), time(15, 0)
    )

    assert resultado is None


def test_turno_elegido_de_un_horario_que_no_existe_en_la_jornada_es_none():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))
    calendar_port = FakeCalendarPort([])

    resultado = InformarTurnos(agenda_port, calendar_port, un_reloj()).turno_elegido(
        date(2026, 11, 13), time(9, 0)
    )

    assert resultado is None


# RN13: la jornada decide si una hora entre 1 y 11 es de la manana o de la tarde
# (interpretar-horas.feature).


def test_una_hora_dentro_de_las_franjas_es_de_la_jornada():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))

    assert InformarTurnos(agenda_port, FakeCalendarPort([]), un_reloj()).es_de_la_jornada(
        date(2026, 11, 13), time(19, 0)
    )


def test_una_hora_antes_de_la_jornada_no_es_de_la_jornada():
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))

    assert not InformarTurnos(agenda_port, FakeCalendarPort([]), un_reloj()).es_de_la_jornada(
        date(2026, 11, 13), time(7, 0)
    )


def test_una_hora_en_el_cierre_de_la_franja_no_es_de_la_jornada():
    """RN01: la franja es semiabierta, asi que las 20:00 son el cierre y no una hora de la jornada."""
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))

    assert not InformarTurnos(agenda_port, FakeCalendarPort([]), un_reloj()).es_de_la_jornada(
        date(2026, 11, 13), time(20, 0)
    )


def test_una_hora_de_un_dia_sin_jornada_no_es_de_la_jornada():
    """El 15/11/2026 es domingo y la jornada atiende de lunes a sabado."""
    agenda_port = FakeAgendaPort(Agenda(jornadas=(una_jornada(),)))

    assert not InformarTurnos(agenda_port, FakeCalendarPort([]), un_reloj()).es_de_la_jornada(
        date(2026, 11, 15), time(15, 0)
    )
