"""Guardias del laboratorio B39; sin valores ni claves arbitrarias en errores."""
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError


class ContratoIncumplido(Exception):
    """Un componente incumplió su contrato."""


class Fragmento(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    fuente: str
    texto: str


# Solo identificadores conocidos del esquema y de los defectos didácticos.
CAMPOS = {"fuente", "texto", "contenido", "puntaje"}
COMPONENTES = {"recuperar", "generar"}
MENSAJES = {
    "missing": "Field required",
    "extra_forbidden": "Extra inputs are not permitted",
    "string_type": "Input should be a valid string",
    "list_type": "Input should be a valid list",
    "model_type": "Input should be a valid dictionary or Fragmento",
}


def exigir(tipo, valor, componente):
    if componente not in COMPONENTES:
        raise ValueError("Componente no registrado")
    try:
        TypeAdapter(tipo).validate_python(valor, strict=True)
    except ValidationError as error:
        problemas = []
        for e in error.errors(include_input=False, include_context=False, include_url=False):
            loc = ".".join(
                str(p) if type(p) is int or (isinstance(p, str) and p in CAMPOS)
                else "campo_no_declarado" for p in e["loc"]
            ) or "valor"
            problemas.append(f"{loc}: {MENSAJES.get(e['type'], 'Valor invalido')}")
        raise ContratoIncumplido(
            f"{componente} no cumple su contrato: " + "; ".join(problemas)
        ) from None
