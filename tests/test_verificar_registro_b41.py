"""Contratos REG independientes de la ejecución y de Git remoto."""
import pytest
from escenarios import ESCENARIOS_ENTREGA
import verificar_registro as vr


@pytest.fixture
def registro(tmp_path, monkeypatch):
    revision = "a" * 40
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/respaldos.md").write_text("Inventario de respaldo", encoding="utf-8")
    monkeypatch.setattr(vr, "git", lambda raiz, *args: (0, ""))
    filas = "\n".join(f"| {e['id']} | {e['categoria']} | {e['estado']} | pasa |" for e in ESCENARIOS_ENTREGA)
    texto = f"""# Registro
{vr.INICIO}
| Commit del código | {revision} (sin cambios versionados; 0 cambios versionados; 1 archivos no seguidos; registro excluido) |
| Modelo | respaldo | Cadena determinista |
- Escenarios: 15 de 15 cumplidos (por la interfaz).
- Pruebas automáticas: 574 pasan, 0 fallan; 92 subtests pasan, 0 errores, 3 omitidos.
- CA-12 adicional: pasa; fuera del denominador de entrega.
{filas}
{vr.FIN}

## Qué se observó

La consulta de agenda devuelve únicamente horarios ficticios libres.

## Qué no se probó

El modelo real Gemini no se probó; se utilizó respaldo determinista.

## Siguiente paso

Preparar la matriz de pruebas válidas, inválidas y de borde.
"""
    return texto, tmp_path


def test_reg_positivo(registro):
    texto, raiz = registro
    assert all(vr.comprobar(texto, raiz).values())


@pytest.mark.parametrize("cambio,regla", [
    (lambda t: t.replace(vr.FIN, ""), "REG-1"),
    (lambda t: t.replace("Preparar la matriz de pruebas válidas, inválidas y de borde.", "[COMPLETAR]"), "REG-2"),
    (lambda t: t.replace("sin cambios versionados; 0", "con cambios sin confirmar; 1"), "REG-3"),
    (lambda t: t.replace("| E-01 | frecuente | 200 | pasa |", "| E-01 | frecuente | 200 | falla |"), "REG-4"),
    (lambda t: t.replace("3 omitidos.", "4 omitidos."), "REG-4"),
    (lambda t: t.replace("se utilizó respaldo determinista", "se utilizó una cadena determinista"), "REG-5"),
    (lambda t: t + "\nDEMO_" + "KEY" + "=" + "valor-ficticio-no-valido", "REG-6"),
])
def test_reg_detecta_defecto(registro, cambio, regla):
    texto, raiz = registro
    assert not vr.comprobar(cambio(texto), raiz)[regla]


def test_reg_commit_cambiado(registro, monkeypatch):
    texto, raiz = registro
    monkeypatch.setattr(vr, "git", lambda raiz, *args: (0, "servicio/logica.py\0" if args[0] == "diff" else ""))
    assert not vr.commit_vigente(texto, raiz)[0]


def test_reg_commit_documental_admitido(registro, monkeypatch):
    texto, raiz = registro
    monkeypatch.setattr(vr, "git", lambda raiz, *args: (0, "docs/registro_ejecucion.md\0" if args[0] == "diff" else ""))
    assert vr.commit_vigente(texto, raiz)[0]
