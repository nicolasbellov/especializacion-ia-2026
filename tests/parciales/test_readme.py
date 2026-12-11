"""B44/L3: siete pruebas oficiales y controles de la adaptación."""
from types import SimpleNamespace

import verificar_readme as v

BASE = """# Proyecto

## Requisitos
x
## Instalación
x
## Configuración
x
## Cómo arrancar
x
## Cómo comprobar
x
## Pruebas
x
## Decisiones técnicas
x
## Limitaciones
x
## Estructura del repositorio
x
## Problemas frecuentes
x
"""


def test_secciones_completas_pasan():
    assert v.secciones_presentes(BASE)[0]


def test_secciones_dice_cuales_faltan():
    ok, evidencia = v.secciones_presentes(BASE.replace("## Decisiones técnicas\nx\n", ""))
    assert not ok and "Decisiones" in evidencia


def test_normal_ignora_tildes_y_mayusculas():
    assert v.normal("Cómo ARRANCAR") == "como arrancar"


def test_ruta_inexistente_se_nombra(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ok, evidencia = v.rutas_validas("Mira \x60docs/no_existe.md\x60.")
    assert not ok and "docs/no_existe.md" in evidencia


def test_sin_rutas_no_pasa_en_vacio():
    assert not v.rutas_validas("Sin nada que citar.")[0]


def test_comando_a_archivo_inexistente_falla(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ok, evidencia = v.comandos_validos("~~~\npython no_existe.py\n~~~")
    assert not ok and "no_existe.py" in evidencia


def test_secreto_en_el_readme_se_detecta():
    valor = "abcdefgh" + "1234"
    ok, evidencia = v.sin_secretos("GEMINI_API_" + "KEY=" + valor)
    assert not ok and valor not in evidencia


def test_sin_comandos_no_pasa_en_vacio():
    assert not v.comandos_validos("Sin comandos.")[0]


def test_link_relativo_inexistente(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ok, evidencia = v.rutas_validas("[manual](docs/ausente.md)")
    assert not ok and "docs/ausente.md" in evidencia


def test_titulo_en_bloque_no_cuenta():
    texto = BASE.replace("## Decisiones técnicas\nx\n", "~~~md\n## Decisiones técnicas\nx\n~~~\n")
    assert not v.secciones_presentes(texto)[0]


def test_variables_compose_y_getenv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "servicio").mkdir()
    (tmp_path / "interfaz").mkdir()
    (tmp_path / ".env.example").write_text("MODO=offline\n", encoding="utf-8")
    (tmp_path / "servicio/config.py").write_text('import os\nos.getenv("MODO")\n', encoding="utf-8")
    (tmp_path / "interfaz/main.py").write_text('import os\nos.environ.get("API_URL")\n', encoding="utf-8")
    (tmp_path / "compose.yaml").write_text('      API_URL: ${OVERRIDE_URL:-http://api:8000}\n', encoding="utf-8")
    texto = "## Configuración\n- \x60MODO\x60 (configuración)\n- \x60API_URL\x60 (configuración)\n- \x60OVERRIDE_URL\x60 (configuración)\n"
    assert v.variables(texto)[0]
    (tmp_path / "servicio/config.py").write_text('import os\nos.getenv("MODO")\nos.getenv("REGION")\n', encoding="utf-8")
    ok, evidencia = v.variables(texto)
    assert not ok and "REGION" in evidencia


def test_puertos_loopback(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "compose.yaml").write_text('ports:\n  - "127.0.0.1:8000:8000"\n  - "127.0.0.1:8080:8000"\n', encoding="utf-8")
    assert v.puertos("http://127.0.0.1:8000 http://127.0.0.1:8080")[0]
    ok, evidencia = v.puertos("http://127.0.0.1:8000 http://127.0.0.1:9090")
    assert not ok and "8080" in evidencia and "9090" in evidencia


def test_python_host_no_oculta_version_imagen(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "interfaz").mkdir()
    for ruta in ("Dockerfile", "interfaz/Dockerfile"):
        (tmp_path / ruta).write_text("FROM python:3.11-slim\n", encoding="utf-8")
    assert v.version_de_python("## Requisitos\nPython 3.11 (imagen); Python 3.12 host")[0]
    (tmp_path / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    assert not v.version_de_python("## Requisitos\nPython 3.11 (imagen); Python 3.12 host")[0]


def test_pruebas_no_ejecuta_comandos_arbitrarios(monkeypatch):
    def no(*args, **kwargs):
        raise AssertionError("no debe ejecutar")
    monkeypatch.setattr(v.subprocess, "run", no)
    assert not v.pruebas_ejecutan("## Pruebas\n~~~\npython otro.py\n~~~")[0]


def test_pruebas_propaga_fallo(monkeypatch):
    monkeypatch.setattr(v.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    ok, evidencia = v.pruebas_ejecutan("## Pruebas\n~~~\n" + v.PRUEBA + "\n~~~")
    assert not ok and "exit 1" in evidencia
