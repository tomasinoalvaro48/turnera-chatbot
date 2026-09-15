"""Tests unitarios del caso de uso InformarTurnos.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/informar-turnos.feature.

La disponibilidad se calcula a partir de la jornada (franjas, duracion_turno,
dias_habiles) y de los turnos ya ocupados: la jornada sale del AgendaPort y los
turnos del CalendarPort, asi que el caso de uso se prueba con dobles en memoria
(docs/testing-strategy.md, Fase 1).

Los mensajes de la especificacion se afirman como literales propios de este archivo,
no importados del Core: si importaramos las constantes de produccion, el test
verificaria que el codigo coincide consigo mismo.
"""

from datetime import date, time

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.dobles import FakeAgendaPort, FakeCalendarPort
from configuracion_global.jornadas import una_jornada
from configuracion_global.turnos import a_las, un_turno

from core.domain.agenda import Agenda
from core.use_cases.informar_turnos import (
    DiaFueraDeJornada,
    DiaMarcadoNoLaboral,
    HorariosDisponibles,
    InformarTurnos,
)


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

    resultado = InformarTurnos(agenda_port, calendar_port).ejecutar([date(2026, 11, 13)])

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

    resultado = InformarTurnos(agenda_port, calendar_port).ejecutar([date(2026, 11, 13), date(2026, 11, 14)])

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

    resultado = InformarTurnos(agenda_port, calendar_port).ejecutar([date(2026, 11, 14)])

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

    resultado = InformarTurnos(agenda_port, calendar_port).ejecutar([una_fecha(10, 10)])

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

    resultado = InformarTurnos(agenda_port, calendar_port).ejecutar([una_fecha(11, 10)])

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
