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


def _regla_keyword_respuesta(regla) -> tuple[str, str | None]:
    if isinstance(regla, dict):
        return regla.get("keyword", ""), regla.get("respuesta")
    return regla.keyword, regla.respuesta


def _first_match_regla(normalized_message: str, reglas: Sequence):
    """Primera regla (por orden de la secuencia) cuyo keyword está contenido.

    Un keyword puramente numérico (ej. "1") solo coincide si el mensaje es ese
    número o termina en "opción 1", "numero 1" o "nro 1". Así "16/10/2023" no
    se confunde con la opción 1.

    `reglas` acepta objetos con `.keyword`/`.respuesta` o dicts.
    Devuelve la regla ganadora o None.
    """
    for regla in reglas:
        keyword, _ = _regla_keyword_respuesta(regla)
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
        return regla
    return None


def first_match(normalized_message: str, reglas: Sequence) -> str | None:
    """Primera regla (por orden de la secuencia) cuyo keyword está contenido.

    Devuelve la `respuesta` o None.
    """
    regla = _first_match_regla(normalized_message, reglas)
    if regla is None:
        return None
    _, respuesta = _regla_keyword_respuesta(regla)
    return respuesta


def bot_reply_with_opcion(
    text: str, reglas: Sequence, default_reply: str | None = None
) -> tuple[str | None, str | None]:
    """Responde y devuelve el keyword de la regla ganadora (o None)."""
    normalized = normalize(text)
    if not normalized:
        return None, None
    regla = _first_match_regla(normalized, reglas)
    if regla is not None:
        keyword, respuesta = _regla_keyword_respuesta(regla)
        if respuesta is not None:
            return respuesta, keyword
    return (default_reply if default_reply else None), None


def bot_reply_info(
    text: str, reglas: Sequence, default_reply: str | None = None
) -> tuple[str | None, bool]:
    """Responde y distingue si la respuesta vino de una regla o del default."""
    respuesta, opcion = bot_reply_with_opcion(text, reglas, default_reply)
    return respuesta, opcion is not None


def bot_reply(text: str, reglas: Sequence, default_reply: str | None = None) -> str | None:
    """Responde según reglas; si nada coincide usa `default_reply`; None si no hay respuesta."""
    respuesta, _ = bot_reply_info(text, reglas, default_reply)
    return respuesta
