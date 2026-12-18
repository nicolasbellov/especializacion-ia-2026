#!/usr/bin/env python3
"""Escribe reproduccion/guion_de_reproduccion.md a partir de reproduccion/interacciones.json.

    python3 gate3_academico/herramientas/generar_guion_de_reproduccion.py [--comprobar]

Con --comprobar no escribe: termina con error si el documento ya no coincide con su fuente.
"""
import json
import sys
from pathlib import Path

REPRODUCCION = Path(__file__).resolve().parent.parent / "reproduccion"
guion = json.loads((REPRODUCCION / "interacciones.json").read_text(encoding="utf-8"))

lineas = [
    "# Guion de reproducción para evaluadores", "",
    "Generado desde `interacciones.json` (no editar a mano). Son las consultas exactas de la película, en el mismo orden, "
    "con lo que debe verse en cada una. El verificador automático (`docker compose run --rm verificar`) repite este mismo "
    "guion por HTTP y comprueba cada resultado, sobre datos que restaura antes de empezar.", "",
    "Antes de empezar: el stack levantado (`docker compose up -d --build --wait`) y los datos recién cargados. Si el stack "
    "lleva levantado desde un día anterior o alguien envió el formulario de reserva, restaura los datos con "
    "`docker compose run --rm datos`.", "",
    "«Mañana» es el día siguiente al de la carga de datos, en el calendario de Santiago de Chile. Las fechas que aparecen "
    "en pantalla cambian con el día en que se ejecuta; los servicios, precios, profesionales y horas no cambian.", "",
    "## Parte 1 · El Capstone certificado", "",
    "| Paso | Qué hacer | Qué debe verse |", "|---|---|---|",
]
for paso in guion["capstone"]:
    accion = paso["accion"] + (f": «{paso['pregunta']}»" if "pregunta" in paso else "")
    lineas.append(f"| {paso['id']} · {paso['titulo']} | {accion} | {paso['esperado']} |")
lineas += [
    "", "La traza de la respuesta del paso C2 se puede seguir en el registro del contenedor: `docker compose logs documental`.", "",
    "## Parte 2 · La integración experimental V3: nueve interacciones", "",
    "Abrir <http://127.0.0.1:8900>. Se ve la agenda pública de Barbería Demo, un negocio ficticio. El botón **Asistente** "
    "abre el panel. Las preguntas se escriben tal cual; la conversación debe seguir este orden, porque el asistente recuerda "
    "el servicio y el día.", "",
    "| N.º | Qué hacer | Consulta exacta | Qué debe verse |", "|---|---|---|---|",
]
for paso in guion["asistente"]:
    consulta = f"«{paso['pregunta']}»" if "pregunta" in paso else "—"
    lineas.append(f"| {paso['id']} · {paso['titulo']} | {paso['accion']} | {consulta} | {paso['esperado']} |")
lineas += [
    "", "Cada respuesta tiene un **Detalle técnico** desplegable con su traza, la ruta que siguió (datos de la agenda o "
    "servicio documental) y, si corresponde, la respuesta original del servicio documental.", "",
    "El formulario final de la agenda es el original y funciona: si se envía, crea una reserva ficticia en la base local. "
    "La película no lo envía. `docker compose run --rm datos` la elimina.", "",
]
texto = "\n".join(lineas)
destino = REPRODUCCION / "guion_de_reproduccion.md"
if "--comprobar" in sys.argv:
    sys.exit(0 if destino.is_file() and destino.read_text(encoding="utf-8") == texto else "El guion de reproduccion no coincide con interacciones.json")
destino.write_text(texto, encoding="utf-8")
print(f"{destino.name}: {len(guion['capstone'])} pasos del Capstone y {len(guion['asistente'])} interacciones")
