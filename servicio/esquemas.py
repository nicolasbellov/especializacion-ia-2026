"""Contratos HTTP del MVP (U3.2)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, strict=True, extra="forbid")

    pregunta: str = Field(
        min_length=1, max_length=2000,
        description="Pregunta sobre el corpus academico, de 1 a 2000 caracteres tras recortar espacios. No admite campos adicionales.",
        examples=["¿Qué verificaciones y confirmación se requieren para modificar una cita?"],
    )



class Respuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    estado: Literal["RESPONDIDA", "SIN_EVIDENCIA", "CONTEXTO_LISTO", "REQUIERE_REVISION", "REVISAR_CITAS"] = Field(
        description="Estado funcional documental del procesamiento, no codigo HTTP."
    )
    respuesta: str = Field(description="Respuesta fundamentada o abstencion explicita.")
    fuentes: list[str] = Field(description="Solo documentos efectivamente citados; vacia si no hay.")
    trace_id: str = Field(description="Identificador de trazabilidad de esta consulta.")
    modo: Literal["offline", "real", "respaldo"] = Field(
        description="Offline es simulacion deliberada; respaldo reemplaza la cadena real; real selecciona Gemini e indice academico."
    )


class RespuestaAgenda(Respuesta):
    estado: Literal["AGENDA_SIMULADA"] = Field(description="Consulta de agenda ficticia de solo lectura.")
    horarios: list[str] = Field(description="Franjas libres del fixture; nunca horarios reales.")
    simulado: Literal[True] = Field(description="Identifica expresamente los datos como ficticios.")


class Salud(BaseModel):
    estado: Literal["ok"] = Field(
        description="Proceso HTTP disponible; no certifica conectividad con Gemini ni el indice."
    )

    modelo_activo: Literal["simulado", "real", "respaldo"] = Field(description="Cadena seleccionada por configuracion y prerrequisitos locales; no certifica Gemini.")
    entorno: Literal["desarrollo", "produccion"] = Field(
        description="Valor validado de la variable ENTORNO, desarrollo por omision; produccion es una opcion de configuracion, no una acreditacion productiva."
    )
    modelo: Literal["configurado", "sin clave"] = Field(
        description="Presencia de variable de entorno; no acredita validez ni conexion al modelo."
    )


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo permitido o zona generica de la peticion.")
    problema: str = Field(description="Descripcion segura y estable de la regla incumplida.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Codigo estable del error HTTP.")
    mensaje: str = Field(description="Explicacion segura para el consumidor.")
    campos: list[CampoInvalido] | None = Field(
        default=None, description="Detalle por campo solo cuando aplica."
    )
