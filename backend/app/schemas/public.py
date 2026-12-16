import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NegocioPublicBrief(BaseModel):
    slug: str
    nombre: str


class MensajePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    autor: str
    contenido: str
    created_at: datetime


class StartIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nombre: str = Field(min_length=1, max_length=120)
    apellido: str = Field(min_length=1, max_length=120)
    dni: str = Field(pattern=r"^\d{7,8}$")


class StartOut(BaseModel):
    token: uuid.UUID
    negocio: NegocioPublicBrief
    mensajes: list[MensajePublic]


class MessageIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    token: uuid.UUID
    contenido: str = Field(min_length=1, max_length=2000)


class MessageOut(BaseModel):
    reply: str | None
