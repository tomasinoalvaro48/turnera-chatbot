"""Dias no laborales de prueba.

Los ejemplos del .feature de registrar-dia-no-laboral usan fechas concretas
(25/12/2026, 10/10/2026, 11/10/2026, 13/11/2026) y el motivo es opcional
(RN05 de docs/negocio/reglas-de-negocio.md): por eso `un_dia_no_laboral` acepta motivo vacio.
"""

from datetime import date

from core.domain.dia_no_laboral import DiaNoLaboral

FECHA_DE_NAVIDAD = date(2026, 12, 25)


def una_fecha(dia: int, mes: int, anio: int = 2026) -> date:
    """Fecha de los ejemplos del .feature, que son todos de 2026."""
    return date(anio, mes, dia)


def un_dia_no_laboral(fecha=FECHA_DE_NAVIDAD, motivo: str = "Navidad") -> DiaNoLaboral:
    """Dia no laboral valido por defecto; cada test cambia solo lo que necesita."""
    return DiaNoLaboral(fecha=fecha, motivo=motivo)
