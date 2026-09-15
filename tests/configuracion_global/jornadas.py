"""Jornadas, franjas y dias habiles de prueba.

Los ejemplos del .feature de registrar-jornada-laboral describen la jornada del
Dueno con horas de reloj (14:00 a 20:00), no con fechas: por eso estos helpers
trabajan con datetime.time y no con datetime tz-aware como los turnos.
"""

from datetime import time

from core.domain.franja_horaria import FranjaHoraria
from core.domain.jornada_laboral import JornadaLaboral

DIAS_DE_SEMANA_COMPLETA = (0, 1, 2, 3, 4, 5)


def a_la_hora(hora: int, minuto: int) -> time:
    """Hora del dia: una jornada se define con horas de reloj, sin fecha."""
    return time(hora, minuto)


def una_franja(inicio, fin) -> FranjaHoraria:
    """FranjaHoraria a partir de dos pares (hora, minuto)."""
    return FranjaHoraria(a_la_hora(*inicio), a_la_hora(*fin))


def los_dias(*dias: int) -> frozenset[int]:
    """Dias habiles (0 = lunes ... 6 = domingo) sin repetidos."""
    return frozenset(dias)


def una_jornada(franjas=None, duracion_turno: int = 30, dias_habiles=DIAS_DE_SEMANA_COMPLETA) -> JornadaLaboral:
    """Jornada valida por defecto; cada test cambia solo lo que necesita."""
    if franjas is None:
        franjas = (((14, 0), (20, 0)),)
    return JornadaLaboral(
        franjas=tuple(una_franja(inicio, fin) for inicio, fin in franjas),
        duracion_turno=duracion_turno,
        dias_habiles=frozenset(dias_habiles),
    )
