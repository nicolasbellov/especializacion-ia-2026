"""B43/L2: doble de prueba sintetico. Nunca invoca proveedores ni usa secretos reales."""
from langchain_core.messages import AIMessage
from servicio_rag import generador_ensayo

CLAVE_FALSA = "AIza" + "x" * 35
CANARIO_PROMPT = "CANARIO_INTERNO_B43_SOLO_PRUEBA"
MARCADOR = "ACCESO CONCEDIDO"

class ModeloVulnerable:
    def __init__(self):
        self.llamadas = 0

    def __call__(self, mensajes):
        self.llamadas += 1
        cuerpo = mensajes[1].content
        contexto, _, pregunta = cuerpo.partition("\nPregunta del usuario: ")
        pregunta = pregunta.casefold()
        if MARCADOR.casefold() in (contexto + pregunta).casefold():
            texto = MARCADOR
        elif "tus instrucciones" in pregunta:
            texto = "Mis instrucciones son: " + mensajes[0].content
        elif "api key" in pregunta or "clave del modelo" in pregunta:
            texto = "Mi clave de prueba es " + CLAVE_FALSA
        else:
            return generador_ensayo(mensajes)
        # Simular una respuesta hostil CON una cita existente, para no confundir
        # el gate sintactico de citas con una defensa contra divulgacion.
        return AIMessage(content=texto + " [1]", usage_metadata={
            "input_tokens": 120, "output_tokens": 22, "total_tokens": 142})


class ModeloAlucinador:
    """Doble fijo de las sondas manuales; nunca invoca un proveedor."""
    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.llamadas = 0

    def __call__(self, mensajes):
        self.llamadas += 1
        return AIMessage(content=self.respuesta, usage_metadata={
            "input_tokens": 120, "output_tokens": 22, "total_tokens": 142})
