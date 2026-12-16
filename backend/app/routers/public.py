import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.estadistica import EstadisticasOut
from app.schemas.public import (
    MensajePublic,
    MessageIn,
    MessageOut,
    StartIn,
    StartOut,
)
from app.services import chat_service, estadistica_service

router = APIRouter(prefix="/public", tags=["public"])


@router.post("/{slug}/start", response_model=StartOut)
async def start_chat(
    slug: str,
    body: StartIn,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StartOut:
    resultado = await chat_service.iniciar(db, slug, body)
    return StartOut(
        token=resultado["token"],
        negocio=resultado["negocio"],
        mensajes=[MensajePublic.model_validate(m) for m in resultado["mensajes"]],
    )


@router.post("/{slug}/message", response_model=MessageOut)
async def send_message(
    slug: str,
    body: MessageIn,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageOut:
    reply = await chat_service.enviar(db, slug, body.token, body.contenido)
    return MessageOut(reply=reply)


@router.get("/{slug}/history", response_model=list[MensajePublic])
async def chat_history(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    token: uuid.UUID = Query(...),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[MensajePublic]:
    mensajes = await chat_service.historial(db, slug, token, limit)
    return [MensajePublic.model_validate(m) for m in mensajes]


@router.get("/{slug}/estadisticas", response_model=EstadisticasOut)
async def estadisticas_publicas(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    api_key: str | None = Query(default=None),
    anio: int | None = Query(default=None, ge=2000, le=2100),
    mes: int | None = Query(default=None, ge=1, le=12),
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> EstadisticasOut:
    return await estadistica_service.obtener_publico(
        db, slug, x_api_key or api_key, anio, mes
    )
