"""Reutiliza la cadena B39/L1. Los defectos se activan solo en este laboratorio."""
from practicas.u3_4.b39_l1 import cadena_b39 as original
from practicas.u3_4.b39_l2.contratos import Fragmento, exigir

MODOS = ("defecto", "corregido", "guardia-defecto", "guardia")


def recuperar_defectuoso(pregunta):
    return [
        {"fuente": f["fuente"], "contenido": f["texto"]}
        for f in original.recuperar(pregunta)
    ]


def seleccionar(modo):
    if modo not in MODOS:
        raise ValueError("Modo de laboratorio no reconocido")
    return (recuperar_defectuoso if modo in ("defecto", "guardia-defecto")
            else original.recuperar, modo in ("guardia", "guardia-defecto"))


def ejecutar(pregunta, *, modo="guardia", modelo=None, recuperador=None):
    recuperar, guardia = seleccionar(modo)
    if recuperador is not None:
        recuperar = recuperador
    if modelo is None:
        modelo = original.ModeloSimulado()
    fragmentos = recuperar(pregunta)
    if guardia:
        exigir(list[Fragmento], fragmentos, "recuperar")
    prompt = original.construir_prompt(pregunta, fragmentos)
    texto = modelo.generar(prompt)
    if guardia:
        exigir(str, texto, "generar")
    return original.empaquetar(texto, fragmentos)
