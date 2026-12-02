"""Contratos HTTP del MVP (U3.2)."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Consulta(BaseModel):
    pregunta: str = Field(
        min_length=1, max_length=2000,
        description="Pregunta en lenguaje natural sobre el corpus academico.",
        examples=["¿Qué verificaciones y confirmación se requieren para modificar una cita?"],
    )

    @field_validator("pregunta")
    @classmethod
    def no_blanca(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("Pregunta vacia")
        return valor.strip()


class Respuesta(BaseModel):
    estado: str = Field(description="Estado funcional del procesamiento, no codigo HTTP.")
    respuesta: str = Field(description="Respuesta fundamentada o abstencion explicita.")
    fuentes: list[str] = Field(description="Solo documentos efectivamente citados; vacia si no hay.")
    trace_id: str = Field(description="Identificador de trazabilidad de esta consulta.")
    modo: Literal["offline", "real"] = Field(
        description="Offline usa dependencias deterministas; real usa Gemini e indice academico."
    )


class Salud(BaseModel):
    estado: Literal["ok"] = Field(
        description="Proceso HTTP disponible; no certifica conectividad con Gemini ni el indice."
    )
