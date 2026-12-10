"""B41/L1: pruebas locales del generador; sin Docker ni API externa."""
import pytest
import registrar_ejecucion as re


def test_zonas_conservan_bytes_manuales():
    a = "Prefacio\r\n" + re.INICIO + "\r\nviejo\r\n" + re.FIN + "\r\nNotas á\r\n"
    b = re.armar("nuevo", a)
    assert re.separar(a)[::2] == re.separar(b)[::2]
    assert re.separar(b)[1] == "\nnuevo\n"


@pytest.mark.parametrize("texto", ["sin marcas", re.FIN + re.INICIO,
                                   re.INICIO + re.INICIO + re.FIN])
def test_marcas_invalidas_no_sobrescriben(texto):
    with pytest.raises(RuntimeError):
        re.armar("nuevo", texto)


def test_secreto_impide_escritura(tmp_path):
    ruta = tmp_path / "registro.md"
    ruta.write_bytes(b"original")
    ficticio = "DEMO_" + "KEY" + "=" + "valor-ficticio-no-valido"
    assert re.con_forma_de_secreto(ficticio)
    with pytest.raises(RuntimeError):
        re.guardar(ruta, ficticio)
    assert ruta.read_bytes() == b"original"


def test_estado_git_distingue_archivo_local():
    assert "con cambios sin confirmar" in re.describir_git(("abc", 1, 1, "huella"))
    assert "sin cambios versionados" in re.describir_git(("abc", 0, 1, "huella"))
    assert "1 archivos no seguidos" in re.describir_git(("abc", 0, 1, "huella"))


def test_salud_invalida_no_escribe(monkeypatch, tmp_path):
    ruta = tmp_path / "registro.md"
    monkeypatch.setattr(re, "REGISTRO", ruta)
    monkeypatch.setattr(re.ve, "solucion_responde", lambda: (False, "no disponible"))
    assert re.main() == 1
    assert not ruta.exists()
