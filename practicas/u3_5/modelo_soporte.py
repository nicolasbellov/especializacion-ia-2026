"""Réplica mínima B42/L2, no el ZIP oficial ni el servicio Booking Core."""
import unicodedata
from fastapi import FastAPI, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

MANUAL = (
    (("devolver", "devolucion", "devolución"), "El plazo es de 30 dias."),
    (("envio", "envío", "envios", "envíos"), "Los envios tardan 5 dias habiles."),
)

def sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if not unicodedata.combining(c))

def recuperar(pregunta, corregido=True):
    normalizar = sin_tildes if corregido else lambda s: s
    consulta = normalizar(pregunta.lower())
    return [{"fuente": "manual.pdf", "texto": texto}
            for palabras, texto in MANUAL
            if any(normalizar(p) in consulta for p in palabras)]

class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, strict=True, extra="forbid")
    pregunta: str = Field(min_length=3, max_length=500)

def crear_app(corregido=True):
    app = FastAPI(title="Réplica académica B42")

    @app.exception_handler(RequestValidationError)
    async def invalida(request: Request, exc: RequestValidationError):
        campos = [{"campo": str(e["loc"][-1]), "problema": e["msg"]}
                  for e in exc.errors()]
        return JSONResponse(status_code=422, content={
            "codigo": "entrada_invalida",
            "mensaje": "La peticion no cumple el formato esperado.",
            "campos": campos,
        })

    @app.get("/salud")
    def salud():
        return {"estado": "ok"}

    @app.post("/consultas")
    def consultar(c: Consulta):
        docs = recuperar(c.pregunta, corregido)
        if not docs:
            return {"respuesta": "No encuentro esa informacion en el manual.", "fuentes": []}
        return {"respuesta": " ".join(d["texto"] for d in docs),
                "fuentes": list(dict.fromkeys(d["fuente"] for d in docs))}

    @app.get("/envios/{pedido_id}")
    def envio(pedido_id: str = Path(pattern=r"^PED-\d{4}$")):
        if pedido_id != "PED-1001":
            return JSONResponse(status_code=404, content={"codigo": "no_encontrado"})
        return {"pedido_id": pedido_id, "estado": "transito"}

    return app
