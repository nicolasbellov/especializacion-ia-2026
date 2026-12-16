"""U3.7: la busqueda de CA-08 y la correspondencia de CA-10, con registros inventados.

Ninguna prueba levanta contenedores ni envia peticiones: los registros se
fabrican aqui, tambien los que contienen lo que no deberia estar.
"""
import json
from urllib.parse import quote, quote_plus

import verificar_registros_trazas as v

PREGUNTA = "¿Qué datos pide el agente antes de consultar la agenda?"
TRAZA = "gate2-" + "0123456789abcdef"


def registro(pregunta=PREGUNTA, traza=TRAZA, longitud=None):
    """Las lineas que deja una consulta sana: tres eventos y la linea HTTP."""
    longitud = len(pregunta) if longitud is None else longitud
    base = {"ts": "2026-12-15T00:00:00", "level": "INFO", "trace_id": traza}
    return [
        json.dumps({**base, "evento": "gate2_consulta", "pregunta_len": longitud}),
        json.dumps({**base, "evento": "gate2_recuperacion", "n_recuperados": 1}),
        json.dumps({**base, "evento": "gate2_finalizada", "estado": "RESPONDIDA"}),
        f"ruta=/consulta estado=200 latencia_ms=1.2 trace_id={traza}",
    ]


def diez():
    consultas, lineas = [], ["INFO:     Started server process [1]"]
    for n in range(10):
        pregunta, traza = f"{PREGUNTA} caso {n:02d}", f"gate2-{n:016x}"
        consultas.append((pregunta, traza))
        lineas += registro(pregunta, traza)
    return consultas, lineas


def test_el_conjunto_tiene_diez_positivos_distinguibles_y_cinco_documentos():
    casos = v.positivos()
    assert len(casos) == v.CONSULTAS == len({p for _, p in casos})
    assert [i for i, _ in casos] == [
        "SERV-01", "SERV-02", "DISP-01", "DISP-02", "REPRO-01", "REPRO-02",
        "CANC-01", "CANC-02", "PRIV-01", "PRIV-02"]
    assert len(v.documentos()) == 5 and all(v.documentos())


def test_un_registro_sano_no_contiene_la_pregunta():
    assert v.lineas_con(registro(), [PREGUNTA]) == 0


def test_la_pregunta_se_encuentra_en_cualquiera_de_sus_formas():
    formas = [
        PREGUNTA,
        json.dumps({"pregunta": PREGUNTA}),                      # ¿...
        json.dumps({"pregunta": PREGUNTA}, ensure_ascii=False),
        "GET /consulta?pregunta=" + quote(PREGUNTA, safe=""),
        "GET /consulta?pregunta=" + quote_plus(PREGUNTA),
        "POST /consulta?pregunta=" + quote(PREGUNTA) + " HTTP/1.1",
    ]
    for forma in formas:
        assert v.lineas_con(registro() + [forma], [PREGUNTA]) == 1, forma
    assert v.lineas_con(formas, [PREGUNTA]) == len(formas)


def test_un_documento_se_encuentra_entero_aplanado_o_escapado():
    documento = v.documentos()[0]
    aplanado = " ".join(documento.split())
    assert v.lineas_con(["contexto: " + aplanado], [documento]) == 1
    assert v.lineas_con([json.dumps({"doc": documento})], [documento]) == 1
    assert v.lineas_con([json.dumps({"doc": documento}, ensure_ascii=False)],
                        [documento]) == 1
    assert v.lineas_con(registro(), [documento]) == 0


def test_un_fragmento_largo_de_documento_tambien_se_busca():
    documento = v.documentos()[2]
    partes = v.fragmentos(documento)
    assert partes and all(len(p) >= v.FRAGMENTO_MINIMO for p in partes)
    assert v.lineas_con(["extracto: " + partes[0]], partes) == 1
    ok, evidencia = v.sin_coincidencias(
        ["extracto: " + partes[0]], [("fragmentos", partes)])
    assert not ok and evidencia.startswith("1 lineas con fragmentos")


def test_la_credencial_se_busca_tambien_codificada_y_no_se_muestra():
    credencial = v.credencial_sintetica()
    assert credencial != v.credencial_sintetica()
    lineas = registro() + [
        "clave=" + credencial,
        "url?k=" + quote_plus(credencial),
        json.dumps({"k": credencial}),
    ]
    ok, evidencia = v.sin_coincidencias(lineas, [("la credencial", [credencial])])
    assert not ok
    assert evidencia == "3 lineas con la credencial (1 buscados)"
    assert credencial not in evidencia
    ok, evidencia = v.sin_coincidencias(registro(), [("la credencial", [credencial])])
    assert ok and evidencia.startswith("0 lineas")


def test_la_credencial_llega_por_el_entorno_y_desplaza_cualquier_clave(monkeypatch):
    monkeypatch.setenv("GEMINI_API_" + "KEY", "valor-del-usuario")
    monkeypatch.setenv("GOOGLE_API_" + "KEY", "valor-del-usuario")
    monkeypatch.setenv("BOOKING_CORE_MODO", "real")
    entorno = v.entorno("sintetica")
    assert entorno["GEMINI_API_" + "KEY"] == "sintetica"
    assert "GOOGLE_API_" + "KEY" not in entorno
    assert entorno["BOOKING_CORE_MODO"] == "offline"
    assert entorno["PERMITIR_RESPALDO"] == "0"
    # la composicion nunca lee un .env local y solo toca este proyecto
    assert v.BASE[v.BASE.index("--env-file") + 1] == "practicas/u3_4/b40_offline.env"
    assert v.BASE[v.BASE.index("-p") + 1] == "booking-core-ai"


def test_los_eventos_son_solo_las_lineas_json_con_evento():
    lineas = registro() + ["{no es json", '{"sin": "evento"}', "[1, 2]"]
    assert [e["evento"] for e in v.eventos(lineas)] == [
        "gate2_consulta", "gate2_recuperacion", "gate2_finalizada"]


def test_diez_trazas_distintas_e_iguales_a_su_cabecera_pasan():
    trazas = [t for _, t in diez()[0]]
    ok, evidencia = v.trazas_validas(trazas, list(trazas))
    assert ok, evidencia
    assert "10 distintos" in evidencia


def test_una_traza_vacia_repetida_sin_formato_o_sin_cabecera_falla():
    trazas = [t for _, t in diez()[0]]
    assert "1 trazas vacias" in v.trazas_validas([""] + trazas[1:], [""] + trazas[1:])[1]
    assert "1 trazas vacias" in v.trazas_validas([None] + trazas[1:], [None] + trazas[1:])[1]
    repetida = trazas[:9] + [trazas[0]]
    assert "solo 9 trazas distintas" in v.trazas_validas(repetida, repetida)[1]
    rara = ["trace-123"] + trazas[1:]
    assert "sin el formato" in v.trazas_validas(rara, rara)[1]
    assert "distintas de su cabecera" in v.trazas_validas(trazas, [None] + trazas[1:])[1]
    assert "9 trazas y se esperaban 10" in v.trazas_validas(trazas[:9], trazas[:9])[1]
    for caso in ([""] + trazas[1:], repetida, rara, trazas[:9]):
        assert not v.trazas_validas(caso, caso)[0]


def test_cada_traza_aparece_en_los_eventos_de_su_consulta():
    consultas, lineas = diez()
    ok, evidencia = v.trazas_en_sus_eventos(consultas, lineas)
    assert ok, evidencia
    assert "control positivo: 40 lineas con trazas" in evidencia


def test_una_traza_que_no_esta_en_los_eventos_falla():
    consultas, lineas = diez()
    ausente = (consultas[3][0], "gate2-" + "f" * 16)
    ok, evidencia = v.trazas_en_sus_eventos(
        consultas[:3] + [ausente] + consultas[4:], lineas)
    assert not ok
    assert evidencia.startswith("1 de 10 sin correspondencia")


def test_una_traza_en_los_eventos_de_otra_consulta_no_cuenta():
    # Trazas cruzadas: existen en el registro, pero no con esa pregunta.
    consultas, lineas = diez()
    corta, larga = "¿Corta?", PREGUNTA + " y con mucho mas detalle"
    lineas += registro(corta, "gate2-" + "a" * 16) + registro(larga, "gate2-" + "b" * 16)
    cruzadas = consultas[:8] + [(corta, "gate2-" + "b" * 16), (larga, "gate2-" + "a" * 16)]
    ok, evidencia = v.trazas_en_sus_eventos(cruzadas, lineas)
    assert not ok
    assert "2 de 10 sin correspondencia" in evidencia
    assert "la longitud registrada no es la de su pregunta" in evidencia


def test_faltar_el_evento_final_o_la_linea_http_falla():
    vistos = v.eventos(registro())
    assert v.corresponde(PREGUNTA, TRAZA, vistos, registro()) == []
    sin_final = [l for l in registro() if "gate2_finalizada" not in l]
    assert v.corresponde(PREGUNTA, TRAZA, v.eventos(sin_final), sin_final) == [
        "sin un unico evento gate2_finalizada"]
    sin_http = registro()[:3]
    assert v.corresponde(PREGUNTA, TRAZA, v.eventos(sin_http), sin_http) == [
        "sin una unica linea HTTP 200 con la traza"]
    error = registro()[:3] + [f"ruta=/consulta estado=500 latencia_ms=1 trace_id={TRAZA}"]
    assert v.corresponde(PREGUNTA, TRAZA, v.eventos(error), error)


def test_una_captura_vacia_o_a_medias_no_pasa_en_vacio():
    _, lineas = diez()
    ok, evidencia = v.captura_suficiente({"api": lineas, "interfaz": ["INFO: arranco"]})
    assert ok, evidencia
    assert "10 gate2_consulta" in evidencia
    assert not v.captura_suficiente({"api": [], "interfaz": []})[0]
    assert not v.captura_suficiente({"api": lineas, "interfaz": []})[0]
    assert not v.captura_suficiente({"api": lineas[:-4], "interfaz": ["x"]})[0]


def test_los_marcadores_de_regresion_son_unicos_y_se_encuentran_en_una_url():
    uno, otro = v.marcador("url"), v.marcador("url")
    assert uno != otro
    linea = 'INFO: "GET /salud?pregunta=' + quote_plus(uno) + ' HTTP/1.1" 200'
    assert v.lineas_con([linea], [uno]) == 1
    assert v.lineas_con([linea], [otro]) == 0
