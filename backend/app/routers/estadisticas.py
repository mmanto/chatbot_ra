import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Operator
from app.db.session import get_db
from app.schemas.estadistica import EstadisticasOut
from app.services import estadistica_service

router = APIRouter(tags=["estadisticas"])


@router.get("/estadisticas", response_model=EstadisticasOut)
async def obtener_estadisticas(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Operator,
    negocio_id: uuid.UUID = Query(...),
    anio: int | None = Query(default=None, ge=2000, le=2100),
    mes: int | None = Query(default=None, ge=1, le=12),
) -> EstadisticasOut:
    return await estadistica_service.obtener(db, negocio_id, anio, mes)
