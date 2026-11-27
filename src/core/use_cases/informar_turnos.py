"""Caso de uso InformarTurnos.

Calcula los horarios libres de una o mas fechas a partir de la jornada del Dueno
(AgendaPort) y de los turnos ya ocupados (CalendarPort). No hace requests HTTP, no
parsea JSON de terceros y no sabe como se persisten los turnos ni la configuracion
(docs/desarrollo/arquitectura.md, reglas 6 y 10).

Los horarios de hoy que ya arrancaron no se ofrecen (RN10): el momento actual lo aporta un
ClockPort inyectado, igual que en RegistrarTurno (RN03), para que el cliente no pueda elegir un
horario que el registro va a rechazar.

RF12 (docs/negocio/requerimientos.md): el cliente pide uno o mas dias y recibe la disponibilidad.
Las causas por las que una fecha no tiene disponibilidad se informan por separado y con
mensajes propios (RN07): la fecha esta marcada como no laboral en la Agenda
(`DiaMarcadoNoLaboral`) o no pertenece a ninguna jornada del Dueno
(`DiaFueraDeJornada`) o ya paso (`DiaYaPasado`, RN11). Una fecha marcada no ofrece horarios,
aunque caiga en un dia habil.

Limite conocido: los turnos ocupados se comparan por hora de reloj contra las franjas de
la jornada. RN02 (un turno que cruza la medianoche sigue ocupando la madrugada del dia
siguiente) todavia no esta cubierto por la especificacion de esta feature.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time

from core.domain.agenda import Agenda
from core.domain.dia_no_laboral import DiaNoLaboral
from core.domain.jornada_laboral import JornadaLaboral
from core.domain.turno import Turno
from core.domain.turno_elegido import TurnoElegido
from core.ports.agenda_port import AgendaPort
from core.ports.calendar_port import CalendarPort
from core.ports.clock_port import ClockPort

MENSAJE_DIA_FUERA_DE_JORNADA = "Ese día no es parte de la jornada laboral"
MENSAJE_DIA_NO_SE_TRABAJA = "Ese día no se trabaja"
MENSAJE_DIA_YA_PASO = "Ese día ya pasó"


@dataclass(frozen=True)
class HorariosDisponibles:
    """Horarios libres de una fecha, en orden ascendente."""

    fecha: date
    horarios: tuple[time, ...]


@dataclass(frozen=True)
class DiaFueraDeJornada:
    """La fecha no cae en ninguna jornada del Dueno: se le muestran las jornadas."""

    fecha: date
    jornadas: tuple[JornadaLaboral, ...]
    mensaje: str


@dataclass(frozen=True)
class DiaMarcadoNoLaboral:
    """La fecha esta marcada como no laboral en la Agenda (RN07)."""

    fecha: date
    motivo: str
    mensaje: str


@dataclass(frozen=True)
class DiaYaPasado:
    """La fecha es anterior a hoy: no hay horarios que ofrecer (RN11)."""

    fecha: date
    mensaje: str


ResultadoDeFecha = (
    HorariosDisponibles | DiaFueraDeJornada | DiaMarcadoNoLaboral | DiaYaPasado
)


MENSAJE_DIA_NO_SE_TRABAJA_POR = "Ese día no se trabaja por {}"

DIAS_DE_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def dia_con_fecha(fecha: date) -> str:
    """Como nombra la especificacion un dia: "viernes 13/11/2026"."""
    return f"{DIAS_DE_SEMANA[fecha.weekday()]} {fecha:%d/%m/%Y}"


def mensaje_de(resultado: ResultadoDeFecha) -> str:
    """Traduce el resultado del Core al texto que ve el cliente.

    La comparten `PedirTurno` y `ConsultarDisponibilidad`: el texto de la disponibilidad vive en
    un solo lugar y no se puede desincronizar entre las dos respuestas.
    """
    if isinstance(resultado, HorariosDisponibles):
        horarios = " - ".join(hora.strftime("%H:%M") for hora in resultado.horarios)
        return f"Horarios disponibles para el {dia_con_fecha(resultado.fecha)}:\n{horarios}"
    if isinstance(resultado, DiaMarcadoNoLaboral) and resultado.motivo:
        return MENSAJE_DIA_NO_SE_TRABAJA_POR.format(resultado.motivo)
    return resultado.mensaje


class InformarTurnos:
    """Informa los horarios disponibles de una o mas fechas."""

    def __init__(
        self, agenda_port: AgendaPort, calendar_port: CalendarPort, clock_port: ClockPort
    ) -> None:
        self._agenda_port = agenda_port
        self._calendar_port = calendar_port
        self._clock_port = clock_port

    def ejecutar(self, fechas: Sequence[date]) -> tuple[ResultadoDeFecha, ...]:
        """Devuelve un resultado por causa y por fecha, en el orden en que se pidieron."""
        agenda = self._agenda_port.obtener_agenda()
        return tuple(
            resultado for fecha in fechas for resultado in self._resultados_de(agenda, fecha)
        )

    def turno_elegido(self, fecha: date, hora: time) -> TurnoElegido | None:
        """Devuelve el turno concreto que arranca a esa hora, si ese horario esta libre.

        Es la consulta que hace la conversacion cuando el cliente elige un horario: la duracion la
        define la jornada, y el horario se vuelve a resolver en el momento de confirmar, asi que un
        horario que se ocupo mientras el cliente pensaba no se confirma. `None` significa que ese
        horario no es uno de los libres: ocupado, fuera de la jornada, dia marcado o ya pasado.
        """
        agenda = self._agenda_port.obtener_agenda()
        if self._dia_marcado(agenda, fecha) is not None:
            return None

        ocupados = self._calendar_port.listar_turnos(fecha)
        ahora = self._clock_port.ahora()

        for jornada in self._jornadas_de(agenda, fecha):
            for franja in jornada.franjas:
                inicios = self._inicios_de(
                    franja.hora_inicio, franja.hora_fin, jornada.duracion_turno
                )
                if hora not in inicios:
                    continue
                if ya_paso(fecha, hora, ahora):
                    return None
                if self._esta_ocupado(hora, jornada.duracion_turno, ocupados):
                    return None
                return TurnoElegido(
                    fecha=fecha,
                    hora_inicio=hora,
                    hora_fin=_a_hora(_a_minutos(hora) + jornada.duracion_turno),
                )
        return None

    def es_de_la_jornada(self, fecha: date, hora: time) -> bool:
        """RN13: esa hora cae dentro de las franjas de la jornada que atiende ese dia.

        Es lo que necesita la conversacion para decidir si un numero entre 1 y 11 es de la manana o de
        la tarde: mira la franja, no la disponibilidad, asi que un horario ocupado sigue siendo de la
        jornada. El limite es semiabierto (RN01): una hora que coincide con el cierre no entra.
        """
        agenda = self._agenda_port.obtener_agenda()
        return any(
            franja.hora_inicio <= hora < franja.hora_fin
            for jornada in self._jornadas_de(agenda, fecha)
            for franja in jornada.franjas
        )

    def _resultados_de(self, agenda: Agenda, fecha: date) -> list[ResultadoDeFecha]:
        marcado = self._dia_marcado(agenda, fecha)
        jornadas = self._jornadas_de(agenda, fecha)

        if marcado is not None:
            # RN07 y RN09: la marca gana, y si ademas la fecha esta fuera de jornada se informan
            # las dos causas.
            resultados: list[ResultadoDeFecha] = [
                DiaMarcadoNoLaboral(
                    fecha=fecha,
                    motivo=marcado.motivo,
                    mensaje=MENSAJE_DIA_NO_SE_TRABAJA,
                )
            ]
            if not jornadas:
                resultados.append(_fuera_de_jornada(agenda, fecha))
            return resultados

        if self._es_pasada(fecha):
            # RN11: una fecha pasada es una causa propia, no una lista de horarios vacia.
            return [DiaYaPasado(fecha=fecha, mensaje=MENSAJE_DIA_YA_PASO)]

        if not jornadas:
            return [_fuera_de_jornada(agenda, fecha)]

        return [HorariosDisponibles(fecha=fecha, horarios=self._horarios_libres(jornadas, fecha))]

    def _dia_marcado(self, agenda: Agenda, fecha: date) -> DiaNoLaboral | None:
        """Dia no laboral que corresponde a la fecha, si esta marcado."""
        return next((dia for dia in agenda.dias_no_laborales if dia.fecha == fecha), None)

    def _jornadas_de(self, agenda: Agenda, fecha: date) -> tuple[JornadaLaboral, ...]:
        """Jornadas que atienden ese dia de la semana."""
        return tuple(
            jornada for jornada in agenda.jornadas if fecha.weekday() in jornada.dias_habiles
        )

    def _es_pasada(self, fecha: date) -> bool:
        """RN11: la fecha es anterior a hoy, en la zona del reloj del negocio."""
        return fecha < self._clock_port.ahora().date()

    def _horarios_libres(
        self, jornadas: tuple[JornadaLaboral, ...], fecha: date
    ) -> tuple[time, ...]:
        """Horarios de las franjas que ningun turno ocupado pisa y que no hayan pasado (RN10)."""
        ocupados = self._calendar_port.listar_turnos(fecha)
        ahora = self._clock_port.ahora()
        libres = [
            hora
            for jornada in jornadas
            for franja in jornada.franjas
            for hora in self._inicios_de(franja.hora_inicio, franja.hora_fin, jornada.duracion_turno)
            if not ya_paso(fecha, hora, ahora)
            and not self._esta_ocupado(hora, jornada.duracion_turno, ocupados)
        ]
        return tuple(sorted(libres))

    def _inicios_de(
        self, hora_inicio: time, hora_fin: time, duracion_turno: int
    ) -> tuple[time, ...]:
        """Divide la franja en turnos de `duracion_turno`, descartando el resto final."""
        inicios = []
        inicio = _a_minutos(hora_inicio)
        fin = _a_minutos(hora_fin)
        while inicio + duracion_turno <= fin:
            inicios.append(_a_hora(inicio))
            inicio += duracion_turno
        return tuple(inicios)

    def _esta_ocupado(self, hora: time, duracion_turno: int, ocupados: list[Turno]) -> bool:
        """Franja semiabierta (RN01): un horario que arranca justo al cierre no se pisa."""
        inicio = _a_minutos(hora)
        fin = inicio + duracion_turno
        return any(
            inicio < _a_minutos(turno.hora_fin.time())
            and _a_minutos(turno.hora_inicio.time()) < fin
            for turno in ocupados
        )


def _fuera_de_jornada(agenda: Agenda, fecha: date) -> DiaFueraDeJornada:
    """RN07: la fecha no cae en ninguna jornada del Dueno; se le muestran las jornadas."""
    return DiaFueraDeJornada(
        fecha=fecha,
        jornadas=agenda.jornadas,
        mensaje=MENSAJE_DIA_FUERA_DE_JORNADA,
    )


def ya_paso(fecha: date, hora: time, ahora: datetime) -> bool:
    """RN03 y RN10: ese dia y esa hora ya quedaron atras del momento actual.

    Es la misma comparacion que hace `RegistrarTurno` para rechazar un turno del pasado y la que
    usa este caso de uso para no ofrecer un horario que ya arranco. El limite es semiabierto, igual
    que RN01: un turno que arranca justo ahora todavia se puede registrar, asi que tambien se ofrece.
    """
    return datetime.combine(fecha, hora, tzinfo=ahora.tzinfo) < ahora


def _a_minutos(hora: time) -> int:
    """Minutos desde la medianoche: comparar horarios como enteros evita aritmetica de datetime."""
    return hora.hour * 60 + hora.minute


def _a_hora(minutos: int) -> time:
    return time(minutos // 60, minutos % 60)
