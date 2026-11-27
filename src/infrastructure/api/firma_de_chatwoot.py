"""Verificacion de la firma de los webhooks de Chatwoot (RNF01).

Contrato verificado contra Chatwoot v4.17.1 (`lib/webhooks/trigger.rb`): el Agent Bot firma
el string "<marca>.<cuerpo_crudo>" con HMAC-SHA256 usando su secret, y lo manda en

    X-Chatwoot-Timestamp: <epoch en segundos>
    X-Chatwoot-Signature: sha256=<hex>

Es infraestructura: no es dominio y el Core no lo conoce (docs/desarrollo/arquitectura.md). El contrato
completo esta en docs/implementacion/chatwoot.md.
"""

import hashlib
import hmac
import time

VENTANA_DE_REPLAY_EN_SEGUNDOS = 300
PREFIJO_DE_LA_FIRMA = "sha256="


def firma_esperada(secreto: str, marca: int, cuerpo: bytes) -> str:
    """Firma que Chatwoot deberia haber mandado para este cuerpo y esta marca."""
    mensaje = f"{marca}".encode("utf-8") + b"." + cuerpo
    hexdigest = hmac.new(secreto.encode("utf-8"), mensaje, hashlib.sha256).hexdigest()
    return f"{PREFIJO_DE_LA_FIRMA}{hexdigest}"


def firma_valida(
    secreto: str,
    marca: str | None,
    firma: str | None,
    cuerpo: bytes,
    ahora: float | None = None,
) -> bool:
    """Indica si la firma corresponde al cuerpo crudo, con el secret y dentro de la ventana.

    Una marca fuera de la ventana se rechaza aunque la firma sea correcta: corta el replay de
    un webhook capturado. La comparacion es en tiempo constante.
    """
    if not (secreto and marca and firma):
        return False

    try:
        marca_en_segundos = int(marca)
    except ValueError:
        return False

    ahora = time.time() if ahora is None else ahora
    if abs(ahora - marca_en_segundos) > VENTANA_DE_REPLAY_EN_SEGUNDOS:
        return False

    return hmac.compare_digest(firma_esperada(secreto, marca_en_segundos, cuerpo), firma)
