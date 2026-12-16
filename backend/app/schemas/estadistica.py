from datetime import datetime

from pydantic import BaseModel


class ConteoAnio(BaseModel):
    anio: int
    cantidad: int


class ConteoMes(BaseModel):
    anio: int
    mes: int
    cantidad: int


class ConteoOpcion(BaseModel):
    opcion: str
    cantidad: int


class CiudadanoEstadistica(BaseModel):
    nombre: str
    apellido: str
    dni: str
    created_at: datetime
    opciones: list[str]


class CiudadanoConteo(BaseModel):
    nombre: str
    apellido: str
    dni: str
    cantidad_contactos: int


class EstadisticasOut(BaseModel):
    total_contactos: int
    total_ciudadanos: int
    anios_disponibles: list[int]
    por_anio: list[ConteoAnio]
    por_mes: list[ConteoMes]
    por_opcion: list[ConteoOpcion]
    por_ciudadano: list[CiudadanoConteo]
    ciudadanos: list[CiudadanoEstadistica]
