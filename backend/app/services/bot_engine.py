"""Motor de reglas del bot: función pura sin I/O.

Semántica: cada regla es una frase; coincide si el mensaje normalizado
*contiene* el keyword normalizado. Gana la primera regla por `posicion`.
Todo insensible a mayúsculas/acentos/puntuación.
"""
import re
import unicodedata
from collections.abc import Sequence

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_MENU_PREFIXES = {"opcion", "numero", "nro"}


def normalize(text: str) -> str:
    """Minúsculas, sin acentos, solo alfanuméricos y espacios, colapsados."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = _NON_ALNUM_RE.sub(" ", text.lower())
    return " ".join(text.split())


def first_match(normalized_message: str, reglas: Sequence) -> str | None:
    """Primera regla (por orden de la secuencia) cuyo keyword está contenido.

    Un keyword puramente numérico (ej. "1") solo coincide si el mensaje es ese
    número o termina en "opción 1", "numero 1" o "nro 1". Así "16/10/2023" no
    se confunde con la opción 1.

    `reglas` acepta objetos con `.keyword`/`.respuesta` o dicts.
    Devuelve la `respuesta` o None.
    """
    for regla in reglas:
        if isinstance(regla, dict):
            keyword = regla.get("keyword", "")
            respuesta = regla.get("respuesta")
        else:
            keyword = regla.keyword
            respuesta = regla.respuesta
        if not keyword:
            continue

        normalized_keyword = normalize(keyword)
        if not normalized_keyword:
            continue
        if normalized_keyword.isdigit():
            tokens = normalized_message.split()
            es_seleccion = tokens == [normalized_keyword] or (
                len(tokens) >= 2
                and tokens[-1] == normalized_keyword
                and tokens[-2] in _MENU_PREFIXES
            )
            if not es_seleccion:
                continue
        elif normalized_keyword not in normalized_message:
            continue
        return respuesta
    return None


def bot_reply(text: str, reglas: Sequence, default_reply: str | None = None) -> str | None:
    """Responde según reglas; si nada coincide usa `default_reply`; None si no hay respuesta."""
    normalized = normalize(text)
    if not normalized:
        return None
    respuesta = first_match(normalized, reglas)
    if respuesta is None:
        respuesta = default_reply
    return respuesta if respuesta else None
