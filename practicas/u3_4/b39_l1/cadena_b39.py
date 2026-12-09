"""Cadena didáctica B39/L1. No es el servicio RAG del Capstone."""
MANUAL = [
    {"fuente": "manual.pdf", "palabras": ("devol", "reembols"),
     "texto": "Tienes 30 dias desde la compra para devolver."},
    {"fuente": "manual.pdf", "palabras": ("envio", "entrega"),
     "texto": "Los envios tardan 5 dias habiles."},
]
SIN_INFORMACION = "No encuentro esa informacion en el manual."


def recuperar(pregunta):
    consulta = pregunta.lower()
    return [
        {"fuente": e["fuente"], "texto": e["texto"]}
        for e in MANUAL
        if any(palabra in consulta for palabra in e["palabras"])
    ]


def construir_prompt(pregunta, fragmentos):
    contexto = "\n".join(f"- {f['texto']}" for f in fragmentos)
    return (
        "Responde solo con el contexto. Si no alcanza, dilo.\n"
        f"Contexto:\n{contexto}\n"
        f"Pregunta: {pregunta}"
    )


class ModeloSimulado:
    def generar(self, prompt):
        _, _, resto = prompt.partition("Contexto:\n")
        contexto, _, _ = resto.partition("\nPregunta:")
        lineas = [ln[2:] for ln in contexto.splitlines() if ln[:2] == "- "]
        return lineas[0] if lineas else SIN_INFORMACION


def empaquetar(texto, fragmentos):
    fuentes = []
    for fragmento in fragmentos:
        if fragmento["fuente"] not in fuentes:
            fuentes.append(fragmento["fuente"])
    return texto, fuentes


def ejecutar(pregunta, modelo=None):
    modelo = modelo if modelo is not None else ModeloSimulado()
    fragmentos = recuperar(pregunta)
    prompt = construir_prompt(pregunta, fragmentos)
    texto = modelo.generar(prompt)
    return empaquetar(texto, fragmentos)
