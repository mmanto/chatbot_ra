import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.seleccion import Seleccion


async def add(
    session: AsyncSession, conversacion_id: uuid.UUID, opcion: str
) -> Seleccion:
    seleccion = Seleccion(conversacion_id=conversacion_id, opcion=opcion)
    session.add(seleccion)
    await session.flush()
    return seleccion
