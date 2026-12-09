"""Diagnóstico paso a paso sobre la cadena de soporte ficticia."""
import argparse
import sys

from practicas.u3_4.b39_l1 import cadena_b39 as original
from practicas.u3_4.b39_l2.cadena_guardada import MODOS, seleccionar
from practicas.u3_4.b39_l2.contratos import Fragmento, exigir


def forma(valor):
    if isinstance(valor, list):
        claves = sorted({k for e in valor if isinstance(e, dict) for k in e})
        return f"lista de {len(valor)} elemento(s), claves {claves}"
    # Solo forma; no imprimir valores del prompt ni texto de respuesta.
    return type(valor).__name__


def paso(nombre, funcion, *args):
    try:
        resultado = funcion(*args)
    except Exception as error:
        print(f"FALLA {nombre} -> {type(error).__name__}: {error}")
        raise SystemExit(1)
    print(f"ok {nombre} -> {forma(resultado)}")
    return resultado


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo", choices=MODOS, default="guardia")
    args = p.parse_args()
    pregunta = "Cual es el plazo para devolver?"
    recuperar, guardia = seleccionar(args.modo)

    def recuperar_validado(q):
        fragmentos = recuperar(q)
        if guardia:
            exigir(list[Fragmento], fragmentos, "recuperar")
        return fragmentos

    def generar_validado(prompt):
        texto = original.ModeloSimulado().generar(prompt)
        if guardia:
            exigir(str, texto, "generar")
        return texto

    fragmentos = paso("recuperar", recuperar_validado, pregunta)
    prompt = paso("construir_prompt", original.construir_prompt, pregunta, fragmentos)
    texto = paso("generar", generar_validado, prompt)
    paso("empaquetar", original.empaquetar, texto, fragmentos)
    return 0


if __name__ == "__main__":
    sys.exit(main())
