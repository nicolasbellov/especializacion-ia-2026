"""Ocho pruebas del curso y cuatro extensiones por citas y limites semanticos."""
from servicio.fundamentacion import problemas_de_respaldo

SIN_INFO = "No encuentro esa informacion en el manual."
PLAZO = [{"fuente": "manual.pdf", "texto": "Tienes 30 dias."}]

def codigos(respuesta, fragmentos):
    return [c for c, _ in problemas_de_respaldo(respuesta, fragmentos, SIN_INFO)]

def test_copiar_el_fragmento_no_tiene_problemas():
    assert codigos("Tienes 30 dias.", PLAZO) == []

def test_una_cifra_que_no_esta_en_el_apoyo_se_detecta():
    assert codigos("Tienes 45 dias.", PLAZO) == ["cifra_inventada"]

def test_un_documento_que_no_se_recupero_se_detecta():
    assert codigos("Tienes 30 dias segun reglas.pdf.", PLAZO) == ["fuente_inventada"]

def test_las_cifras_del_nombre_de_un_documento_no_cuentan():
    assert codigos("Tienes 30 dias segun reglas_2024.pdf.", PLAZO) == ["fuente_inventada"]

def test_responder_sin_fragmentos_se_detecta():
    assert codigos("Si, vendemos.", []) == ["sin_respaldo"]

def test_admitir_que_no_hay_informacion_es_correcto():
    assert codigos(SIN_INFO, []) == []

def test_contrato_cada_problema_es_codigo_y_detalle_de_texto():
    problemas = problemas_de_respaldo("Si, 45 dias.", [], SIN_INFO)
    assert problemas
    assert all(len(p) == 2 and all(isinstance(v, str) for v in p) for p in problemas)

def test_limite_no_ve_una_cifra_escrita_con_letras():
    assert codigos("Tienes quince dias.", PLAZO) == []

def test_citas_validas_no_son_cifras_de_negocio():
    assert codigos("Tienes 30 dias [1, 2].", PLAZO + PLAZO) == []

def test_cita_inexistente_no_es_cifra_inventada():
    assert codigos("Tienes 30 dias [99].", PLAZO) == ["fuente_inventada"]

def test_limite_no_ve_afirmacion_agregada():
    assert codigos("Tienes 30 dias y el reembolso es inmediato [1].", PLAZO) == []

def test_limite_no_ve_numero_correcto_con_unidad_incorrecta():
    assert codigos("Tienes 30 horas [1].", PLAZO) == []
