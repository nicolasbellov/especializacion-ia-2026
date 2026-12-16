"""U3.7: las excepciones del escaner son dos lineas sinteticas, no archivos.

SEC-1 marcaba como secretos dos fixtures revisados: la clave ficticia del
entorno de la suite protegida y la mutacion M4 de las contrapruebas del README.
La excepcion identifica el archivo y la huella de la linea exacta; estas
pruebas fijan que una credencial nueva se sigue detectando en esos mismos
archivos y que la excepcion no se puede trasladar a otro lugar.
"""
from pathlib import Path

import buscar_secretos as b

RAIZ = Path(b.__file__).resolve().parent
ARCHIVOS = sorted({ruta for ruta, _ in b.FIXTURES_SINTETICOS})
# Valores construidos por fragmentos: este archivo tampoco debe parecer un secreto.
NOMBRE = "GEMINI_API_" + "KEY"
NUEVA = NOMBRE + ' = "' + "valor-nuevo-no-revisado" + '"'
GOOGLE = "clave = '" + "AI" + "za" + "b" * 35 + "'"


def texto(ruta):
    return (RAIZ / ruta).read_text(encoding="utf-8")


def linea_exceptuada(ruta):
    huellas = {h for r, h in b.FIXTURES_SINTETICOS if r == ruta}
    return [l for l in texto(ruta).splitlines() if b.huella_linea(l) in huellas]


def test_las_excepciones_son_dos_lineas_de_dos_archivos_concretos():
    assert ARCHIVOS == ["verificar_contrapruebas_readme.py", "verificar_suite_global.py"]
    assert len(b.FIXTURES_SINTETICOS) == 2
    for ruta, huella in b.FIXTURES_SINTETICOS:
        assert (RAIZ / ruta).is_file() and "*" not in ruta and not ruta.endswith("/")
        assert len(huella) == 64 and set(huella) <= set("0123456789abcdef")


def test_cada_fixture_conocido_se_exceptua_una_sola_vez():
    for ruta in ARCHIVOS:
        hallazgos, exceptuados = b.hallazgos_en_texto(ruta, texto(ruta))
        assert hallazgos == []
        assert exceptuados == 1
        assert len(linea_exceptuada(ruta)) == 1


def test_sin_la_excepcion_los_fixtures_se_detectan(monkeypatch):
    monkeypatch.setattr(b, "FIXTURES_SINTETICOS", {})
    for ruta in ARCHIVOS:
        hallazgos, exceptuados = b.hallazgos_en_texto(ruta, texto(ruta))
        assert len(hallazgos) == 1 and exceptuados == 0


def test_una_credencial_nueva_en_el_mismo_archivo_se_detecta():
    for ruta in ARCHIVOS:
        original = texto(ruta).rstrip("\n")
        n = len(original.splitlines()) + 1
        hallazgos, exceptuados = b.hallazgos_en_texto(ruta, original + "\n" + NUEVA + "\n")
        assert hallazgos == [f"{ruta}:{n} valor ***"]
        assert exceptuados == 1


def test_una_clave_con_formato_google_en_el_mismo_archivo_se_detecta():
    ruta = "verificar_suite_global.py"
    hallazgos, _ = b.hallazgos_en_texto(ruta, texto(ruta) + "\n" + GOOGLE + "\n")
    assert len(hallazgos) == 1 and "formato Google" in hallazgos[0]


def test_la_linea_exceptuada_modificada_deja_de_estar_exceptuada():
    ruta = "verificar_suite_global.py"
    (linea,) = linea_exceptuada(ruta)
    cambiada = linea.replace("clave-ficticia", "clave-distinta")
    assert cambiada != linea
    hallazgos, exceptuados = b.hallazgos_en_texto(ruta, texto(ruta).replace(linea, cambiada))
    assert len(hallazgos) == 1 and exceptuados == 0


def test_la_misma_linea_en_otro_archivo_se_detecta():
    (linea,) = linea_exceptuada("verificar_suite_global.py")
    hallazgos, exceptuados = b.hallazgos_en_texto("servicio/config.py", linea + "\n")
    assert len(hallazgos) == 1 and exceptuados == 0


def test_el_valor_no_aparece_en_el_hallazgo():
    hallazgos, _ = b.hallazgos_en_texto("docs/nota.md", NUEVA + "\n")
    assert hallazgos == ["docs/nota.md:1 valor ***"]
    assert "valor-nuevo" not in hallazgos[0]


def test_sin_imagen_solo_se_omite_la_quinta_y_solo_si_se_pide():
    completas = [c[0] for c in b.COMPROBACIONES]
    assert completas == ["SEC-1", "SEC-2", "SEC-3", "SEC-4", "SEC-5"]
    assert [c[0] for c in b.seleccion([])] == completas
    assert [c[0] for c in b.seleccion(["booking-core-ai:0.4"])] == completas
    assert [c[0] for c in b.seleccion([b.SIN_IMAGEN])] == completas[:4]
    assert [c[0] for c in b.seleccion([b.SIN_IMAGEN, "otra"])] == completas
