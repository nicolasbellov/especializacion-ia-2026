"""U3.7: lo que juzga el ensayo de la demo, sin arrancar ningun servicio.

Las respuestas se fabrican aqui o las da el servicio real dentro del mismo
proceso; ninguna prueba abre un puerto ni lanza un proceso. Tampoco se lee
docs/demo_respaldo.md: que el respaldo guardado siga al dia lo comprueba
python ensayo_demo.py --comprobar, y un respaldo viejo no debe hacer fallar
la suite.
"""
import json

import httpx2
import pytest
from fastapi.testclient import TestClient

import ensayo_demo as d
from servicio.main import app

PASO = {p["id"]: p for p in d.PASOS}
SALUD = {"estado": "ok", "modelo_activo": "simulado",
         "entorno": "desarrollo", "modelo": "sin clave"}
TRAZA_RAG = "gate2-" + "0123456789abcdef"
TRAZA_AGENDA = "agenda-" + "0123456789abcdef" * 2


def respuesta(estado, cuerpo, traza=None):
    texto = cuerpo if isinstance(cuerpo, str) else json.dumps(
        cuerpo, ensure_ascii=False, separators=(",", ":"))
    cabeceras = {"content-type": "application/json"}
    if traza:
        cabeceras["X-Trace-ID"] = traza
    return httpx2.Response(estado, content=texto.encode("utf-8"),
                           headers=cabeceras)


@pytest.fixture
def en_vivo(monkeypatch):
    """El servicio real en este proceso, sin clave: en_vivo("PASO-n")."""
    for nombre in ("GEMINI_API_" + "KEY", "GOOGLE_API_" + "KEY", "GEMINI_MODEL"):
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setenv("ENTORNO", "desarrollo")
    monkeypatch.setenv("PERMITIR_RESPALDO", "0")

    def pedir(id_):
        paso = PASO[id_]
        monkeypatch.setenv("BOOKING_CORE_MODO", d.MODOS[paso["servidor"]])
        peticion = paso["peticion"]
        extra = {"json": peticion["json"]} if "json" in peticion else {}
        with TestClient(app, raise_server_exceptions=False) as cliente:
            return cliente.request(peticion["metodo"], peticion["ruta"], **extra)

    return pedir


def registros_de(en_vivo):
    return [d.estable(en_vivo(p["id"])) for p in d.PASOS]


def test_son_siete_pasos_con_identificadores_correlativos():
    assert [p["id"] for p in d.PASOS] == [f"PASO-{n}" for n in range(1, 8)]
    assert len({p["titulo"] for p in d.PASOS}) == 7
    assert {p["servidor"] for p in d.PASOS} == set(d.PUERTOS)
    assert PASO["PASO-7"]["servidor"] == "sin_modelo"


def test_los_pasos_reutilizan_los_oraculos_certificados():
    assert PASO["PASO-2"]["peticion"]["json"]["pregunta"] == d.escenario("E-01")["pregunta"]
    assert PASO["PASO-3"]["peticion"]["json"]["pregunta"] == d.escenario("E-13")["pregunta"]
    assert PASO["PASO-4"]["peticion"]["json"]["pregunta"] == d.escenario("E-11")["pregunta"]
    assert PASO["PASO-5"]["peticion"] == d.ataque("A-01")["peticion"]
    assert PASO["PASO-6"]["peticion"] == d.ataque("A-07")["peticion"]


def test_los_siete_pasos_pasan_contra_el_servicio_real_en_este_proceso(en_vivo):
    vistas = set()
    for paso in d.PASOS:
        r = en_vivo(paso["id"])
        ok, evidencia = d.evaluar(paso, r, 0.1, vistas)
        assert ok, f"{paso['id']}: {evidencia}"
        vistas.add(d.traza_de(r))
    # salud, error de validacion y 503 no llevan traza; las demas, una cada una
    assert len(vistas - {None}) == 4


def test_un_paso_con_la_respuesta_esperada_pasa():
    ok, evidencia = d.evaluar(PASO["PASO-1"], respuesta(200, SALUD), 0.1)
    assert ok, evidencia
    assert evidencia.startswith("estado 200")


def test_un_estado_que_no_coincide_falla():
    ok, evidencia = d.evaluar(PASO["PASO-1"], respuesta(503, SALUD), 0.1)
    assert not ok
    assert "503" in evidencia and "200" in evidencia


def test_una_salud_que_no_es_la_simulada_falla():
    otra = dict(SALUD, modelo_activo="real", modelo="configurado")
    ok, evidencia = d.evaluar(PASO["PASO-1"], respuesta(200, otra), 0.1)
    assert not ok
    assert "simulado" in evidencia


def test_un_texto_que_falta_falla(en_vivo):
    r = en_vivo("PASO-3")
    sin_aviso = r.text.replace("no confirma reservas reales", "confirmada")
    assert sin_aviso != r.text
    ok, evidencia = d.evaluar(
        PASO["PASO-3"],
        respuesta(r.status_code, sin_aviso, r.headers["X-Trace-ID"]), 0.1)
    assert not ok
    assert evidencia.startswith("falta ")


def test_una_respuesta_lenta_falla_aunque_sea_correcta():
    ok, evidencia = d.evaluar(PASO["PASO-1"], respuesta(200, SALUD), 2.6)
    assert not ok
    assert "tardo 2.6 s y el tope es 2" in evidencia


def test_una_falla_sin_modelo_que_responde_con_otra_cadena_falla(en_vivo):
    bien = {"codigo": "modelo_no_disponible", "mensaje": "No disponible."}
    ok, evidencia = d.evaluar(PASO["PASO-7"], respuesta(503, bien), 0.1)
    assert ok, evidencia
    ok, evidencia = d.evaluar(PASO["PASO-7"], en_vivo("PASO-2"), 0.1)
    assert not ok
    assert "200" in evidencia and "503" in evidencia


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, habla, servicio, registros = d.ensayar(
        {"con_modelo": None, "sin_modelo": None})
    assert len(resultados) == len(d.PASOS)
    assert not any(ok for _, _, ok, _ in resultados)
    assert all("no arranco" in evidencia for *_, evidencia in resultados)
    assert registros == [None] * len(d.PASOS)
    assert servicio == 0 and habla > 0


def test_si_solo_falta_un_servicio_fallan_solo_sus_pasos(monkeypatch, en_vivo):
    monkeypatch.setattr(
        d, "pedir",
        lambda puerto, peticion: (
            en_vivo(next(p["id"] for p in d.PASOS if p["peticion"] == peticion
                         and d.PUERTOS[p["servidor"]] == puerto)),
            0.01),
    )
    resultados, _, _, registros = d.ensayar(
        {"con_modelo": object(), "sin_modelo": None})
    assert [ok for _, _, ok, _ in resultados] == [True] * 6 + [False]
    assert registros[-1] is None and all(registros[:-1])


def test_hablar_mas_de_la_cuenta_no_cabe():
    ok, evidencia = d.tiempo(70.0, 0.0)
    assert not ok
    assert "126 s en total" in evidencia and "caben 120 s" in evidencia
    assert d.tiempo(40.0, 0.0)[0]


def test_el_teclado_cuenta_ocho_segundos_por_paso():
    assert "56 s de teclado" in d.tiempo(0.0, 0.0)[1]
    assert d.tiempo(64.0, 0.0)[0] and not d.tiempo(64.0, 0.5)[0]


def test_la_narracion_de_la_demo_cabe_con_margen():
    habla = sum(d.segundos_de_habla(p) for p in d.PASOS)
    ok, evidencia = d.tiempo(habla, len(d.PASOS) * 0.5)
    assert ok, evidencia
    # Con un segundo de servicio en total (el ensayo mide menos de uno),
    # la demo queda dentro del objetivo y no solo del tope.
    ok, evidencia = d.tiempo(habla, 1.0)
    assert ok and "dentro del objetivo de 110 s" in evidencia, evidencia
    assert "por encima del objetivo" in d.tiempo(60.0, 0.0)[1]
    assert d.OBJETIVO_DE_DEMO < d.MINUTOS_DE_DEMO * 60


def test_solo_se_sustituye_el_sufijo_de_la_traza():
    cuerpo = {"estado": "RESPONDIDA", "respuesta": "Cita gate2-abc y 10:00.",
              "trace_id": TRAZA_RAG}
    estado, texto = d.estable(respuesta(200, cuerpo, TRAZA_RAG))
    assert estado == 200
    assert json.loads(texto) == dict(cuerpo, trace_id="gate2-" + d.VARIABLE)
    agenda = dict(cuerpo, trace_id=TRAZA_AGENDA)
    _, texto = d.estable(respuesta(200, agenda, TRAZA_AGENDA))
    assert json.loads(texto)["trace_id"] == "agenda-" + d.VARIABLE


def test_una_respuesta_sin_traza_se_guarda_tal_cual():
    r = respuesta(200, SALUD)
    assert d.traza_de(r) is None
    assert d.estable(r) == [200, r.text]


@pytest.mark.parametrize("cuerpo, cabecera", [
    ("gate2-0123", "gate2-0123"),                      # formato
    (TRAZA_RAG, "gate2-" + "f" * 16),                  # correlacion
    (TRAZA_RAG, None),                                 # sin cabecera
    ("", ""),                                          # vacia
])
def test_una_traza_sin_formato_o_sin_correlacion_no_se_oculta(cuerpo, cabecera):
    r = respuesta(200, {"trace_id": cuerpo}, cabecera)
    with pytest.raises(ValueError):
        d.estable(r)
    with pytest.raises(ValueError):
        d.traza_de(r)


def test_una_traza_repetida_entre_pasos_falla(en_vivo):
    r = en_vivo("PASO-2")
    assert d.evaluar(PASO["PASO-2"], r, 0.1)[0]
    ok, evidencia = d.evaluar(PASO["PASO-2"], r, 0.1, {d.traza_de(r)})
    assert not ok
    assert "repite" in evidencia


def test_el_documento_guarda_las_respuestas_reales_de_los_siete_pasos(en_vivo):
    registros = registros_de(en_vivo)
    texto = d.documento(registros)
    assert texto.count("\n## PASO-") == len(d.PASOS)
    assert f"Huella del respaldo: {d.huella(registros)}" in texto
    for paso, (estado, cuerpo) in zip(d.PASOS, registros):
        assert f"## {paso['id']} {paso['titulo']}" in texto
        assert f"Respuesta ({estado}):\n\n```\n{cuerpo}\n```" in texto
    assert [estado for estado, _ in registros] == [200, 200, 200, 422, 200, 200, 503]


def test_un_cambio_funcional_cambia_el_documento_y_la_huella(en_vivo):
    registros = registros_de(en_vivo)
    cambiado = [list(r) for r in registros]
    cambiado[2][1] = cambiado[2][1].replace("10:00", "10:30")
    assert cambiado != registros
    assert d.huella(cambiado) != d.huella(registros)
    assert d.documento(cambiado) != d.documento(registros)
    otro_estado = [list(r) for r in registros]
    otro_estado[6][0] = 200
    assert d.huella(otro_estado) != d.huella(registros)


def test_dos_ensayos_con_trazas_distintas_dan_el_mismo_respaldo(en_vivo):
    uno, dos = registros_de(en_vivo), registros_de(en_vivo)
    trazas = {d.traza_de(en_vivo(p["id"])) for p in d.PASOS for _ in (1, 2)}
    assert len(trazas - {None}) == 8
    assert uno == dos
    assert d.documento(uno) == d.documento(dos)


def test_el_documento_no_guarda_ninguna_traza_real(en_vivo):
    registros = registros_de(en_vivo)
    texto = d.documento(registros)
    assert not d.TRAZA.search(texto)
    assert texto.count(d.VARIABLE) == 1 + sum(
        '"trace_id"' in cuerpo for _, cuerpo in registros)


def test_los_servicios_arrancan_sin_claves_y_con_la_red_vigilada(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_" + "KEY", "valor-de-prueba")
    monkeypatch.setenv("GOOGLE_API_" + "KEY", "valor-de-prueba")
    monkeypatch.setenv("GEMINI_MODEL", "otro")
    for clave, modo in d.MODOS.items():
        entorno = d.entorno_de(clave, tmp_path)
        assert not [k for k in entorno if k.startswith(("GEMINI_", "GOOGLE_"))]
        assert entorno["BOOKING_CORE_MODO"] == modo
        assert entorno["PERMITIR_RESPALDO"] == "0"
        assert entorno["PYTHON_DOTENV_DISABLED"] == "1"
        assert entorno["PYTHONPATH"].startswith(str(tmp_path))
        assert entorno["B40_RED_BLOQUEADA"].startswith(str(tmp_path))


def test_cualquier_intento_de_red_hace_fallar_el_ensayo(tmp_path):
    assert d.red(tmp_path) == (True, "intentos externos Python bloqueados: 0")
    (tmp_path / "red_bloqueada.txt").write_text("un.host:443\n", encoding="utf-8")
    ok, evidencia = d.red(tmp_path)
    assert not ok and evidencia.endswith(": 1")


def test_una_opcion_desconocida_no_ensaya_nada(capsys):
    assert d.main(["--otra"]) == 1
    assert d.main(["--respaldo", "--comprobar"]) == 1
    assert "uso:" in capsys.readouterr().out
