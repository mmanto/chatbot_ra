import asyncio
import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.negocio import Negocio
from app.repositories import (
    conversacion_repository,
    mensaje_repository,
    negocio_repository,
    regla_repository,
    seleccion_repository,
)
from app.schemas.public import StartIn
from app.services import bot_engine

REPLY_DELAY_SECONDS = 0.7

PREGUNTA_SEGUIMIENTO = (
    "Espero que la información te sea útil, ¿tienes alguna otra consulta?\n\n"
    "1. Sí, mostrar el menú principal.\n"
    "2. No, gracias."
)


def _no_disponible() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="no_disponible",
    )


def _respuesta_confirmacion(negocio: Negocio, normalizado: str) -> str | None:
    """Resuelve la elección posterior a una respuesta de regla."""
    if normalizado in {"1", "si", "menu"} or normalizado.startswith("menu "):
        return (
            negocio.greeting
            or negocio.default_reply
            or "¡Con gusto! ¿En qué más te puedo ayudar?"
        )
    if normalizado in {"2", "no", "no gracias"}:
        return (
            f"Gracias por comunicarte con {negocio.nombre}. "
            "¡Que tengas un buen día!"
        )
    return None


async def _negocio_activo(session: AsyncSession, slug: str) -> Negocio:
    negocio = await negocio_repository.get_by_slug(session, slug)
    if negocio is None or not negocio.activo:
        raise _no_disponible()
    return negocio


async def _conversacion_valida(
    session: AsyncSession, negocio: Negocio, token: uuid.UUID
):
    conversacion = await conversacion_repository.get_by_token_and_negocio(
        session, token, negocio.id
    )
    if conversacion is None:
        raise _no_disponible()
    return conversacion


async def iniciar(session: AsyncSession, slug: str, data: StartIn) -> dict:
    negocio = await _negocio_activo(session, slug)
    conversacion = await conversacion_repository.create(
        session,
        negocio.id,
        nombre=data.nombre,
        apellido=data.apellido,
        dni=data.dni,
    )

    mensajes = []
    if negocio.autoresponder and negocio.greeting:
        mensajes.append(
            await mensaje_repository.add(session, conversacion.id, "bot", negocio.greeting)
        )

    await session.commit()
    return {
        "token": conversacion.token,
        "negocio": {"slug": negocio.slug, "nombre": negocio.nombre},
        "mensajes": mensajes,
    }


async def enviar(session: AsyncSession, slug: str, token: uuid.UUID, contenido: str) -> str | None:
    negocio = await _negocio_activo(session, slug)
    conversacion = await _conversacion_valida(session, negocio, token)

    await mensaje_repository.add(session, conversacion.id, "visitor", contenido)

    reply = None
    if negocio.autoresponder:
        # Si la conversación espera la confirmación posterior a una regla,
        # "1" vuelve al menú y "2" cierra; cualquier otro texto es una consulta nueva.
        if conversacion.esperando_confirmacion:
            reply = _respuesta_confirmacion(
                negocio, bot_engine.normalize(contenido)
            )
            if reply is not None:
                conversacion.esperando_confirmacion = False

        if reply is None:
            reglas = await regla_repository.list_by_negocio(session, negocio.id)
            reply, opcion = bot_engine.bot_reply_with_opcion(
                contenido, reglas, negocio.default_reply
            )
            if opcion is not None:
                reply = f"{reply}\n\n{PREGUNTA_SEGUIMIENTO}"
                conversacion.esperando_confirmacion = True
                await seleccion_repository.add(session, conversacion.id, opcion)
            else:
                conversacion.esperando_confirmacion = False

        if reply:
            # Efecto "escribiendo…" (configuración fija en el MVP)
            await asyncio.sleep(REPLY_DELAY_SECONDS)
            await mensaje_repository.add(session, conversacion.id, "bot", reply)
    else:
        conversacion.esperando_confirmacion = False

    await session.commit()
    return reply


async def historial(
    session: AsyncSession, slug: str, token: uuid.UUID, limit: int
) -> list:
    negocio = await _negocio_activo(session, slug)
    conversacion = await _conversacion_valida(session, negocio, token)
    return await mensaje_repository.list_recent(session, conversacion.id, limit)
