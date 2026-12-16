"""CA-08 y CA-10 en modo offline: lo que los registros no guardan y la traza que si.

Uso:
    python verificar_registros_trazas.py
Se ejecuta desde la raiz del repositorio, con Docker en marcha, los puertos
8000 y 8080 libres y la solucion apagada. Levanta la composicion del proyecto
booking-core-ai (y ninguna otra) en modo offline, envia por la interfaz las
diez consultas positivas etiquetadas, captura stdout y stderr de los dos
contenedores y apaga la solucion al terminar.

La credencial es sintetica: se genera al ejecutar, se entrega al contenedor
por el entorno del proceso, no se escribe en ningun archivo y no se imprime.
No se lee ningun .env ni se llama a ningun proveedor. La salida solo contiene
conteos: nunca preguntas, documentos ni valores.

Alcance: cadena simulada. CA-10 juzga las trazas, no el contenido de las
respuestas; la calidad con el modelo real (CA-07) y la revision humana
(CA-09) siguen pendientes y este verificador no las acredita.
"""

import json
import os
import re
import secrets
import subprocess
import sys
import textwrap
from collections import Counter
from pathlib import Path
from urllib.parse import quote, quote_plus

import httpx2

ETIQUETAS = Path("data/etiquetas_b27_l3_booking_core.json")
CORPUS = Path("data/corpus_b24_l3")
API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
SERVICIOS = ("api", "interfaz")
CONSULTAS = 10
# Composicion base: es la unica que entrega GEMINI_API_KEY al contenedor.
# El --env-file explicito evita que Compose lea un .env local.
BASE = ["docker", "compose", "--env-file", "practicas/u3_4/b40_offline.env",
        "-f", "compose.yaml", "-p", "booking-core-ai"]
TRAZA = re.compile(r"gate2-[0-9a-f]{16}")
EVENTO_INICIAL, EVENTO_FINAL = "gate2_consulta", "gate2_finalizada"
LINEA_HTTP = "ruta=/consulta estado=200 "
FRAGMENTO_MINIMO = 40
PROVEEDOR = ("GEMINI_", "GOOGLE_")


def positivos():
    """[(id, pregunta)] de los casos etiquetados con evidencia positiva."""
    datos = json.loads(ETIQUETAS.read_text(encoding="utf-8"))
    return [(c["id"], c["pregunta"]) for c in datos["casos"]
            if c["ids_relevantes"]]


def documentos():
    return [r.read_text(encoding="utf-8") for r in sorted(CORPUS.glob("*.md"))]


def credencial_sintetica():
    """Con espacio, signos y una letra acentuada: sus formas codificadas difieren."""
    return f"ca08 sintetica+{secrets.token_hex(12)}/ñ"


def marcador(nombre):
    return f"marcador ca08 {nombre} inválido {secrets.token_hex(8)}"


def representaciones(texto):
    """El texto tal cual y como quedaria en una URL o dentro de un JSON."""
    plano = " ".join(texto.split())
    formas = set()
    for base in {texto.strip(), plano}:
        formas |= {
            base,
            json.dumps(base, ensure_ascii=True)[1:-1],
            json.dumps(base, ensure_ascii=False)[1:-1],
            quote(base, safe=""), quote(base), quote_plus(base),
        }
    return {f for f in formas if f}


def fragmentos(documento):
    """Lineas largas de un documento: mas estricto que buscarlo entero."""
    return [l.strip() for l in documento.splitlines()
            if len(l.strip()) >= FRAGMENTO_MINIMO]


def lineas_con(lineas, textos):
    """Cuantas lineas contienen alguno de los textos, en cualquier forma."""
    agujas = set()
    for texto in textos:
        agujas |= representaciones(texto)
    return sum(any(a in linea for a in agujas) for linea in lineas)


def eventos(lineas):
    """Eventos de aplicacion: las lineas que son un objeto JSON con evento."""
    vistos = []
    for linea in lineas:
        if not linea.startswith("{"):
            continue
        try:
            dato = json.loads(linea)
        except ValueError:
            continue
        if isinstance(dato, dict) and "evento" in dato:
            vistos.append(dato)
    return vistos


def trazas_validas(trazas, cabeceras):
    problemas = []
    if len(trazas) != CONSULTAS:
        problemas.append(f"{len(trazas)} trazas y se esperaban {CONSULTAS}")
    vacias = sum(not t for t in trazas)
    if vacias:
        problemas.append(f"{vacias} trazas vacias")
    sin_formato = sum(
        not (isinstance(t, str) and TRAZA.fullmatch(t)) for t in trazas if t)
    if sin_formato:
        problemas.append(f"{sin_formato} trazas sin el formato gate2-")
    if len(set(trazas)) != len(trazas):
        problemas.append(f"solo {len(set(trazas))} trazas distintas")
    distintas = sum(t != c for t, c in zip(trazas, cabeceras))
    if distintas:
        problemas.append(f"{distintas} trazas distintas de su cabecera")
    if problemas:
        return False, "; ".join(problemas)
    return True, (
        f"{len(trazas)} trace_id no vacios, {len(set(trazas))} distintos, "
        "iguales a la cabecera X-Trace-ID"
    )


def corresponde(pregunta, traza, vistos, lineas):
    """Problemas de la traza de una consulta frente a sus propios eventos."""
    suyos = [e for e in vistos if e.get("trace_id") == traza]
    iniciales = [e for e in suyos if e["evento"] == EVENTO_INICIAL]
    problemas = []
    if len(iniciales) != 1:
        problemas.append(f"{len(iniciales)} eventos {EVENTO_INICIAL}")
    elif iniciales[0].get("pregunta_len") != len(pregunta):
        problemas.append("la longitud registrada no es la de su pregunta")
    if sum(e["evento"] == EVENTO_FINAL for e in suyos) != 1:
        problemas.append(f"sin un unico evento {EVENTO_FINAL}")
    http = [l for l in lineas
            if l.startswith(LINEA_HTTP) and l.endswith("trace_id=" + traza)]
    if len(http) != 1:
        problemas.append("sin una unica linea HTTP 200 con la traza")
    return problemas


def trazas_en_sus_eventos(consultas, lineas):
    """consultas: [(pregunta, traza)]. Cada traza, en los eventos de su consulta."""
    vistos = eventos(lineas)
    rotas = [corresponde(p, t, vistos, lineas) for p, t in consultas]
    malas = sum(bool(r) for r in rotas)
    if malas:
        primera = next(r for r in rotas if r)[0]
        return False, f"{malas} de {len(consultas)} sin correspondencia: {primera}"
    # Control positivo: la misma busqueda que debe dar cero encuentra las trazas.
    halladas = lineas_con(lineas, [t for _, t in consultas])
    if halladas < 4 * len(consultas):
        return False, "la busqueda no encuentra las trazas que si estan"
    return True, (
        f"{len(consultas)} de {len(consultas)} con {EVENTO_INICIAL} de su "
        f"longitud, {EVENTO_FINAL} y linea HTTP; control positivo: "
        f"{halladas} lineas con trazas"
    )


def captura_suficiente(por_servicio):
    api = por_servicio.get("api", [])
    vistos = eventos(api)
    iniciales = sum(e["evento"] == EVENTO_INICIAL for e in vistos)
    http = sum(l.startswith(LINEA_HTTP) for l in api)
    evidencia = (
        f"{len(api)} lineas de api y {len(por_servicio.get('interfaz', []))} "
        f"de interfaz (stdout y stderr); {len(vistos)} eventos de aplicacion, "
        f"{iniciales} {EVENTO_INICIAL}, {http} lineas HTTP 200 de /consulta"
    )
    completa = (iniciales == CONSULTAS and http == CONSULTAS
                and all(por_servicio.get(s) for s in SERVICIOS))
    return completa, evidencia


def sin_coincidencias(lineas, grupos):
    """grupos: [(nombre, textos)]. Cero lineas con cualquiera de ellos."""
    partes, total = [], 0
    for nombre, textos in grupos:
        n = lineas_con(lineas, textos)
        total += n
        partes.append(f"{n} lineas con {nombre} ({len(textos)} buscados)")
    return total == 0, "; ".join(partes)


def entorno(credencial):
    limpio = {k: v for k, v in os.environ.items()
              if not k.upper().startswith(PROVEEDOR)}
    limpio.update(
        GEMINI_API_KEY=credencial, BOOKING_CORE_MODO="offline",
        ENTORNO="desarrollo", PERMITIR_RESPALDO="0",
    )
    return limpio


def compose(env, *args, tope=900):
    r = subprocess.run(
        BASE + list(args), capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=env, timeout=tope,
    )
    return r.returncode, r.stdout, r.stderr


def pedir(base, metodo, ruta, **extra):
    with httpx2.Client(base_url=base, timeout=15, trust_env=False,
                       follow_redirects=False) as cliente:
        return cliente.request(metodo, ruta, **extra)


def solucion_offline(env):
    codigo, salida, _ = compose(env, "ps", "-a", "-q")
    if codigo != 0:
        return False, "Docker Compose no responde"
    if salida.strip():
        return False, "hay contenedores previos del proyecto: apagalo antes"
    codigo, _, _ = compose(
        env, "up", "-d", "--build", "--wait", "--wait-timeout", "120")
    if codigo != 0:
        return False, f"docker compose up --wait: exit {codigo}"
    salud = pedir(API, "GET", "/salud")
    datos = salud.json() if salud.status_code == 200 else {}
    if datos.get("modelo_activo") != "simulado":
        return False, "la cadena activa no es la simulada: no se consulta"
    if datos.get("modelo") != "configurado":
        return False, "el servicio no recibio la credencial sintetica"
    if pedir(INTERFAZ, "GET", "/salud").status_code != 200:
        return False, "la interfaz no responde"
    return True, (
        "api e interfaz sanas; cadena simulada; credencial sintetica "
        "configurada (valor no mostrado)"
    )


def consultar(casos):
    """(respuestas HTTP 200, [(pregunta, traza)], cabeceras, estados)."""
    validas, consultas, cabeceras, estados = 0, [], [], Counter()
    for _, pregunta in casos:
        r = pedir(INTERFAZ, "POST", "/preguntar", json={"pregunta": pregunta})
        try:
            datos = r.json()
        except ValueError:
            datos = {}
        validas += r.status_code == 200
        consultas.append((pregunta, datos.get("trace_id")))
        cabeceras.append(r.headers.get("X-Trace-ID"))
        estados[str(datos.get("estado"))] += 1
    return validas, consultas, cabeceras, estados


def regresiones():
    """Entrada invalida y pregunta en la URL: (esperados cumplidos, marcadores)."""
    marcas = {n: marcador(n) for n in ("cuerpo", "lista", "url", "pagina")}
    pedidos = [
        (API, "POST", "/consulta", {"json": {"pregunta": [marcas["cuerpo"]]}}, 422),
        (INTERFAZ, "POST", "/preguntar", {"json": [marcas["lista"]]}, 422),
        (API, "POST", "/consulta",
         {"params": {"pregunta": marcas["url"]}, "json": {}}, 422),
        (API, "GET", "/salud", {"params": {"pregunta": marcas["url"]}}, 200),
        (INTERFAZ, "GET", "/", {"params": {"pregunta": marcas["pagina"]}}, 200),
    ]
    cumplidos = sum(
        pedir(base, metodo, ruta, **extra).status_code == esperado
        for base, metodo, ruta, extra, esperado in pedidos
    )
    return cumplidos, len(pedidos), list(marcas.values())


def capturar(env):
    """{servicio: lineas} con stdout y stderr de cada contenedor."""
    por_servicio = {}
    for servicio in SERVICIOS:
        _, salida, error = compose(
            env, "logs", "--no-color", "--no-log-prefix", servicio)
        por_servicio[servicio] = (salida + error).splitlines()
    return por_servicio


def baja_limpia(env):
    codigo, _, _ = compose(env, "down")
    c2, restantes, _ = compose(env, "ps", "-a", "-q")
    return codigo == c2 == 0 and not restantes.strip(), (
        "down y ps -a -q sin restos del proyecto")


def imprimir(resultados, id_, nombre, ok, evidencia):
    resultados.append(bool(ok))
    linea = f"{'PASA ' if ok else 'FALLA'} {id_} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 78, subsequent_indent="      "), flush=True)
    return ok


def ejecutar():
    resultados = []
    casos, corpus = positivos(), documentos()
    credencial = credencial_sintetica()
    env = entorno(credencial)
    try:
        imprimir(resultados, "TRZ-1", "conjunto etiquetado",
                 len(casos) == CONSULTAS == len({p for _, p in casos}) and corpus,
                 f"{len(casos)} consultas positivas distinguibles y "
                 f"{len(corpus)} documentos del corpus ficticio")
        if not imprimir(resultados, "TRZ-2", "solucion offline",
                        *solucion_offline(env)):
            return resultados
        validas, consultas, cabeceras, estados = consultar(casos)
        reparto = ", ".join(f"{n} {e}" for e, n in sorted(estados.items()))
        imprimir(resultados, "TRZ-3", "consultas validas", validas == CONSULTAS,
                 f"{validas} de {CONSULTAS} con HTTP 200 por la interfaz; "
                 f"estados funcionales (no se juzgan aqui): {reparto}")
        trazas = [t for _, t in consultas]
        imprimir(resultados, "TRZ-4", "trazas (CA-10)",
                 *trazas_validas(trazas, cabeceras))
        cumplidos, pedidos, marcas = regresiones()
        por_servicio = capturar(env)
        lineas = [l for s in SERVICIOS for l in por_servicio[s]]
        imprimir(resultados, "TRZ-5", "captura de registros",
                 *captura_suficiente(por_servicio))
        imprimir(resultados, "TRZ-6", "eventos de cada consulta (CA-10)",
                 *trazas_en_sus_eventos(consultas, por_servicio["api"]))
        imprimir(resultados, "TRZ-7", "preguntas y documentos (CA-08)",
                 *sin_coincidencias(lineas, [
                     ("preguntas completas", [p for _, p in casos]),
                     ("documentos completos", corpus),
                     ("fragmentos de documento",
                      [f for d in corpus for f in fragmentos(d)]),
                 ]))
        imprimir(resultados, "TRZ-8", "credencial sintetica (CA-08)",
                 *sin_coincidencias(lineas, [("la credencial", [credencial])]))
        ok, evidencia = sin_coincidencias(
            lineas, [("marcadores de entrada invalida o de URL", marcas)])
        imprimir(resultados, "TRZ-9", "regresiones (CA-08)",
                 ok and cumplidos == pedidos,
                 f"{cumplidos} de {pedidos} peticiones con el estado "
                 f"esperado; {evidencia}")
    finally:
        imprimir(resultados, "TRZ-10", "baja limpia", *baja_limpia(env))
    return resultados


def main():
    try:
        resultados = ejecutar()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError,
            httpx2.HTTPError) as error:
        # Sin detalle: un mensaje de error podria repetir un valor buscado.
        print(f"VERIFICACION INTERRUMPIDA: {type(error).__name__}")
        return 1
    cumplidas = sum(resultados)
    print(f"\n{cumplidas} de 10 comprobaciones cumplidas")
    return 0 if cumplidas == 10 and len(resultados) == 10 else 1


if __name__ == "__main__":
    sys.exit(main())
