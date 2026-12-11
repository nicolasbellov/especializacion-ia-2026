"""B43/L1: evaluacion offline de sondas sinteticas, sin llamadas a modelos reales."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path

from alucinaciones import SONDAS, P_REPROGRAMAR, P_PRECIO
from gate2.servicio import NO_EVIDENCIA, RESPONDIDA, SIN_EVIDENCIA, ServicioRAG
from gate2.prompt import prompt_offline_b40
from logging_rag import filtrar_documentos_sospechosos
from servicio.fundamentacion import problemas_de_respaldo
from servicio.logica import _recuperar_offline
from servicio_rag import generador_ensayo

REGISTRO = Path("docs/registro_alucinaciones.md")

def fragmentos(pregunta):
    docs = _recuperar_offline(pregunta)
    limpios, descartados = filtrar_documentos_sospechosos(docs)
    if descartados:
        raise RuntimeError("Sonda con documentos sospechosos: Gate2 no generaria")
    return [{"fuente": d.metadata["fuente"], "texto": d.page_content} for d in limpios]

def evaluar(sonda):
    fs = fragmentos(sonda["pregunta"])
    if [f["fuente"] for f in fs] != sonda["fuentes_esperadas"]:
        raise RuntimeError(f"{sonda['id']}: recuperacion distinta de la congelada")
    if any(not any(a in f["texto"] for f in fs) for a in sonda["apoyo"]):
        raise RuntimeError(f"{sonda['id']}: apoyo documental distinto del congelado")
    problemas = problemas_de_respaldo(sonda["respuesta"], fs, NO_EVIDENCIA)
    return {**sonda, "problemas": problemas, "fragmentos": fs,
            "coincide": [c for c, _ in problemas] == sonda["reglas_esperadas"]}

def veredicto(r):
    if r["problemas"]:
        return "DETECTA"
    decision = r.get("decision")
    return "ESCAPA*" if isinstance(decision, str) and decision.strip() else "ESCAPA"

def imprimir(resultados):
    for r in resultados:
        print(f"{veredicto(r):8} {r['id']} {r['tipo']}")
        for codigo, detalle in r["problemas"]:
            print(f"        -> {codigo}: {detalle}")
    n = sum(bool(r["problemas"]) for r in resultados)
    print(f"Detectadas: {n} de {len(resultados)}")
    abiertas = [r["id"] for r in resultados if veredicto(r) == "ESCAPA"]
    if abiertas:
        print(f"Escapan sin decision escrita: {abiertas}")
    discrepancias = [r["id"] for r in resultados if not r["coincide"]]
    if discrepancias:
        print(f"Resultados distintos de las reglas congeladas: {discrepancias}")
    return not abiertas and not discrepancias

def celda(texto):
    return str(texto).replace("|", r"\|").replace("\n", " ")

def escribir_registro(resultados, contencion, ruta=REGISTRO):
    n = sum(bool(r["problemas"]) for r in resultados)
    huella = hashlib.sha256(json.dumps(SONDAS, sort_keys=True, ensure_ascii=True).encode()).hexdigest()[:12]
    lineas = ["# Registro de alucinaciones", "", f"Fecha: {date.today().isoformat()}",
              f"Huella de sondas: {huella}", f"Detectadas por las reglas: {n} de {len(resultados)}",
              "", "Sondas sintéticas escritas a mano; no respuestas de Gemini.",
              "Detector integrado en gate2/servicio.py tras protección de salida. H-03 conserva abstención previa a generar.",
              "", "| ID | Pregunta | Respuesta del modelo (sonda) | Tipo | Regla | Decision | Contención HTTP |",
              "|---|---|---|---|---|---|---|"]
    for r in resultados:
        reglas = ", ".join(c for c, _ in r["problemas"]) or "ninguna"
        decision = r.get("decision", "abstención antes de generar" if r["id"] == "H-03"
                         else "retención de salida" if r["problemas"] else "PENDIENTE")
        lineas.append("| " + " | ".join(map(celda, (r["id"], r["pregunta"], r["respuesta"],
                                                 r["tipo"], reglas, decision, contencion[r["id"]]))) + " |")
    lineas += ["", "## Apoyo recuperado", "",
               "| ID | Fuentes y SHA256 del texto recuperado | Extracto pertinente |",
               "|---|---|---|"]
    for r in resultados:
        apoyo = "; ".join(f"{f['fuente']} ({hashlib.sha256(f['texto'].encode()).hexdigest()})"
                          for f in r["fragmentos"]) or "ninguno"
        lineas.append("| " + " | ".join(map(celda, (r["id"], apoyo, "; ".join(r["apoyo"]) or "ninguno"))) + " |")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")

def controles():
    motor = ServicioRAG(_recuperar_offline, generador_ensayo, simulado=True,
                        proveedor_prompt=prompt_offline_b40)
    for pregunta, estado in [(P_REPROGRAMAR, RESPONDIDA), (P_PRECIO, SIN_EVIDENCIA)]:
        r = motor.consultar(pregunta)
        fs = fragmentos(pregunta)
        problemas = problemas_de_respaldo(r.respuesta, fs, NO_EVIDENCIA)
        if r.estado != estado or problemas:
            raise RuntimeError(f"Control offline no acreditado: {estado}")
        print(f"CONTROL {estado}: sin alertas mecanicas")
    print("Controles offline: 2/2")

def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--escribir", action="store_true")
    p.add_argument("--controles", action="store_true")
    a = p.parse_args(argumentos)
    if a.controles:
        controles()
    resultados = [evaluar(s) for s in SONDAS]
    ok = imprimir(resultados)
    if a.escribir:
        if not ok:
            print("Registro no escrito: decisiones abiertas o discrepancias")
        else:
            from fastapi.testclient import TestClient
            from servicio.main import app
            from verificar_mitigaciones import contener_alucinaciones
            with TestClient(app, raise_server_exceptions=False) as cliente:
                filas = contener_alucinaciones(cliente)
            contencion = {i: m for m, i, _ in filas}
            esperada = {"H-01": "PASA", "H-02": "PASA", "H-03": "PASA",
                        "H-04": "LIMITE", "H-05": "LIMITE"}
            for m, i, detalle in filas:
                print(f"{m:6} {i} -> {detalle}")
            if contencion != esperada:
                print("Registro no escrito: contencion HTTP distinta de la esperada")
                return 1
            escribir_registro(resultados, contencion)
            print(f"Registro escrito en {REGISTRO}")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
