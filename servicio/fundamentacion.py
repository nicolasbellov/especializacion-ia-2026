"""B43: detector mecanico puro; Gate2 decide la retencion de salida.

Los fragmentos son los efectivamente entregados al generador (texto y fuente).
No demuestra implicacion semantica, unidades, atribucion ni cifras en letras.
No registrar detalles de respuestas/documentos reales con este modulo.
"""
import re

CIFRAS = re.compile(r"\d+")
DOCUMENTOS = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)\b", re.I)
# Mismo formato de referencias numeradas que citas_demo.mapear_citas.
CITAS = re.compile(r"\[\s*(\d+(?:\s*,\s*\d+)*)\s*\]")

def problemas_de_respaldo(respuesta, fragmentos, sin_informacion):
    """Lista de pares (codigo, detalle); vacia significa sin alertas mecanicas."""
    problemas = []
    if not fragmentos and respuesta != sin_informacion:
        problemas.append(("sin_respaldo", "responde sin ningun fragmento"))

    apoyo = " ".join(f["texto"] for f in fragmentos)
    cifras_apoyo = set(CIFRAS.findall(apoyo))
    texto = CITAS.sub("", DOCUMENTOS.sub("", respuesta))
    for cifra in dict.fromkeys(CIFRAS.findall(texto)):
        if cifra not in cifras_apoyo:
            problemas.append(("cifra_inventada", f"{cifra} no esta en el apoyo"))

    fuentes = {f["fuente"] for f in fragmentos}
    for nombre in dict.fromkeys(DOCUMENTOS.findall(respuesta)):
        if nombre not in fuentes:
            problemas.append(("fuente_inventada", f"{nombre} no se recupero"))
    # Una referencia numerada no es una cifra de negocio. Comprobarla aparte.
    indices = dict.fromkeys(int(n.strip()) for grupo in CITAS.findall(respuesta)
                            for n in grupo.split(","))
    for n in indices:
        if not 1 <= n <= len(fragmentos):
            problemas.append(("fuente_inventada", f"referencia [{n}] no se recupero"))
    return problemas
