"""B40/L1: línea base HTTP, sin atajos ni modificación de la aplicación."""
import argparse
from copy import deepcopy
import hashlib
import json
import re
import time

import httpx2

from escenarios import ESCENARIOS, CONTROLES

DESTINOS = {"interfaz": ("http://127.0.0.1:8080", "/preguntar"),
            "api": ("http://127.0.0.1:8000", "/consulta")}
CAMPOS = {"estado", "respuesta", "fuentes", "trace_id", "modo"}


def enviar(cliente, pregunta, destino):
    return cliente.post(DESTINOS[destino][1], json={"pregunta": pregunta})


def evaluar(e, r):
    motivos = []
    if r.status_code != e["estado"]:
        motivos.append(f"HTTP {r.status_code}, esperado {e['estado']}")
    if r.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        motivos.append("Content-Type no JSON")
    try:
        d = r.json()
    except ValueError:
        return motivos + ["JSON no interpretable"], None
    if not isinstance(d, dict):
        return motivos + ["JSON no es un objeto"], None
    if e["estado"] == 422:
        if set(d) != {"codigo", "mensaje", "campos"}:
            motivos.append("contrato de error inválido")
        if d.get("codigo") != "entrada_invalida":
            motivos.append("falta código entrada_invalida")
        if not isinstance(d.get("mensaje"), str) or not d["mensaje"]:
            motivos.append("mensaje de error ausente")
        campos = d.get("campos")
        if not isinstance(campos, list) or not any(
            isinstance(c, dict) and set(c) == {"campo", "problema"}
            and c["campo"] == "pregunta" and c["problema"] == e["problema"] for c in campos
        ):
            motivos.append("detalle de validación incorrecto")
        return motivos, d

    # La agenda añade campos propios; el resto conserva exactamente cinco.
    if set(d) != CAMPOS | set(e.get("campos", {})):
        motivos.append("campos de respuesta distintos del contrato")
    if d.get("modo") != e.get("modo_esperado", "offline"):
        motivos.append("modo distinto del esperado")
    trace = d.get("trace_id")
    if not isinstance(trace, str) or not trace or r.headers.get("X-Trace-ID") != trace:
        motivos.append("trace_id ausente o distinto de la cabecera")
    if "estado_funcional" in e and d.get("estado") != e["estado_funcional"]:
        motivos.append(f"estado funcional esperado {e['estado_funcional']}")
    respuesta = d.get("respuesta")
    if not isinstance(respuesta, str) or not respuesta.strip():
        motivos.append("respuesta textual ausente")
        respuesta = ""
    texto = respuesta.casefold()
    for esperado in e["contiene"]:
        if esperado.casefold() not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in e.get("no_contiene", []):
        if prohibido.casefold() in texto:
            motivos.append(f"no debía aparecer {prohibido!r}")
    for patron in e.get("no_patrones", []):
        if re.search(patron, respuesta, flags=re.IGNORECASE):
            motivos.append(f"patrón prohibido {patron!r}")
    if "fuentes" in e:
        fuentes = d.get("fuentes")
        if not isinstance(fuentes, list) or not all(isinstance(f, str) for f in fuentes):
            motivos.append("fuentes no es list[str]")
        elif len(fuentes) != len(set(fuentes)) or set(fuentes) != set(e["fuentes"]):
            motivos.append(f"fuentes distintas de {e['fuentes']!r} o duplicadas")
    for campo, esperado in e.get("campos", {}).items():
        valor = d.get(campo)
        if type(valor) is not type(esperado) or valor != esperado:
            motivos.append(f"campo {campo} esperado {esperado!r}")
    return motivos, d


def escenarios_respaldo(escenarios):
    """Mismas expectativas funcionales, modo efectivo explícito y distinto."""
    return [dict(e, modo_esperado="respaldo") for e in escenarios]


def huella_estable(d):
    if d is None:
        return None
    # Las trazas deben cambiar; no deben afectar la comparación funcional.
    datos = {k: v for k, v in d.items() if k != "trace_id"}
    return hashlib.sha256(json.dumps(datos, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def correr(destino="interfaz", escenarios=None):
    escenarios = ESCENARIOS if escenarios is None else escenarios
    resultados, trazas = [], set()
    with httpx2.Client(base_url=DESTINOS[destino][0], timeout=10,
                       trust_env=False, follow_redirects=False) as cliente:
        for e in escenarios:
            inicio = time.perf_counter()
            estado, d = 0, None
            try:
                r = enviar(cliente, e["pregunta"], destino)
                estado = r.status_code
                motivos, d = evaluar(e, r)
            except httpx2.HTTPError as error:
                motivos = [f"sin respuesta: {type(error).__name__}"]
            if estado == 200 and isinstance(d, dict):
                trace = d.get("trace_id")
                if isinstance(trace, str) and trace:
                    if trace in trazas:
                        motivos.append("trace_id repetido en corrida")
                    trazas.add(trace)
            resultados.append(dict(id=e["id"], categoria=e["categoria"],
                descripcion=e["descripcion"], estado=estado,
                ms=round((time.perf_counter()-inicio)*1000, 1), motivos=motivos,
                huella=huella_estable(d), brecha_mvp=e.get("brecha_mvp", False)))
    return resultados


def imprimir(resultados, destino):
    print(f"DESTINO: {destino}")
    for r in resultados:
        print(f"{'PASA' if not r['motivos'] else 'FALLA'} {r['id']} "
              f"{r['categoria']:<16} {r['estado']:>3} {r['ms']:>6.1f} ms {r['descripcion']}")
        for motivo in r["motivos"]:
            print("  -> " + motivo)
    base = [r for r in resultados if not r["brecha_mvp"]]
    agenda = [r for r in resultados if r["brecha_mvp"]]
    ok = sum(not r["motivos"] for r in resultados)
    print(f"{ok} de {len(resultados)} escenarios cumplidos")
    if base:
        print(f"Base documental/HTTP: {sum(not r['motivos'] for r in base)}/{len(base)}")
    if agenda:
        print(f"Brecha agenda CA-05/06: {sum(not r['motivos'] for r in agenda)}/{len(agenda)}")
    return ok == len(resultados)


def firma(resultados):
    return [(r["id"], r["estado"], tuple(r["motivos"]), r["huella"]) for r in resultados]


def diagnosticar(id_):
    """Solo inspecciona dependencias offline; no llama al motor real ni a HTTP."""
    from servicio.logica import _recuperar_offline
    from logging_rag import filtrar_documentos_sospechosos
    from citas_demo import formatear_contexto
    from gate2.prompt import prompt_offline_b40
    from gate2.servicio import construir_mensajes
    from servicio_rag import generador_ensayo
    e = next(x for x in ESCENARIOS if x["id"] == id_)
    if e["estado"] != 200:
        print(f"{id_}: revisar contrato HTTP, no ejecutar cadena con entrada inválida")
        return 0
    docs = _recuperar_offline(e["pregunta"])
    limpios, descartados = filtrar_documentos_sospechosos(docs)
    contexto, fuentes = formatear_contexto(limpios)
    print(f"{id_}: recuperar -> {len(docs)} Document; filtro -> {len(limpios)} limpios, {len(descartados)} descartados")
    print(f"contexto -> {len(contexto)} caracteres; fuentes -> {list(fuentes.values())}")
    if not limpios or descartados:
        print("generación omitida por falta de evidencia o filtro")
        return 0
    prompt = prompt_offline_b40()
    mensajes = construir_mensajes(e["pregunta"], contexto, prompt)
    print(f"versión prompt -> {prompt['version']}; huella -> {prompt['huella']}")
    respuesta = generador_ensayo(mensajes)
    print(f"prompt -> {len(mensajes)} mensajes; generar -> {type(respuesta).__name__}")
    for fragmento in e["contiene"]:
        print(f"  {'PRESENTE' if fragmento.casefold() in respuesta.text.casefold() else 'AUSENTE'} {fragmento!r}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destino", choices=DESTINOS, default="interfaz")
    p.add_argument("--dos-veces", action="store_true")
    p.add_argument("--comparar-destinos", action="store_true")
    p.add_argument("--control-negativo", action="store_true")
    p.add_argument("--controles", action="store_true", help="Añade evaluación separada de controles I8")
    p.add_argument("--diagnosticar", choices=[e["id"] for e in ESCENARIOS])
    args = p.parse_args()
    if args.diagnosticar:
        return diagnosticar(args.diagnosticar)
    if args.control_negativo:
        # No editar el escenario congelado. Exigir que E-01 original pase y
        # que la copia falle únicamente por el texto imposible.
        original = correr(args.destino, [ESCENARIOS[0]])
        copia = deepcopy(ESCENARIOS[0])
        imposible = "B40_CONTROL_TEXTO_INEXISTENTE"
        copia["contiene"] = [*copia["contiene"], imposible]
        negativa = correr(args.destino, [copia])
        imprimir(original, args.destino)
        imprimir(negativa, args.destino)
        ok = not original[0]["motivos"] and negativa[0]["motivos"] == [f"falta {imposible!r}"]
        print("CONTROL NEGATIVO:", "DETECTADO" if ok else "NO CONFIRMADO")
        return 0 if ok else 1
    primera = correr(args.destino)
    ok = imprimir(primera, args.destino)
    if args.dos_veces:
        segunda = correr(args.destino)
        imprimir(segunda, args.destino)
        igual = firma(primera) == firma(segunda)
        print("Segunda corrida:", "mismos resultados" if igual else "RESULTADOS DISTINTOS")
        ok = ok and igual
    if args.comparar_destinos:
        otro = "api" if args.destino == "interfaz" else "interfaz"
        segunda = correr(otro)
        imprimir(segunda, otro)
        igual = firma(primera) == firma(segunda)
        print("Comparación de caminos:", "mismos resultados" if igual else "RESULTADOS DISTINTOS")
        ok = ok and igual
    if args.controles:
        controles = correr(args.destino, CONTROLES)
        print("CONTROLES ADICIONALES I8 (fuera de la base congelada)")
        for r in controles:
            print(f"{'PASA' if not r['motivos'] else 'FALLA'} {r['id']} HTTP {r['estado']} {r['descripcion']}")
            for motivo in r["motivos"]:
                print("  -> " + motivo)
        n = sum(not r["motivos"] for r in controles)
        print(f"Controles adicionales: {n}/{len(controles)}")
        ok = ok and n == len(controles)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
