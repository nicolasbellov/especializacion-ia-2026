"""Nueve escenarios de la lección 25349. Fases reproducibles sin editar archivos."""
from copy import deepcopy
from practicas.u3_5.modelo_soporte import crear_app

LIMITE = "a" * 500
NFD_ENVIO = "¿Cu\u00e1nto tarda el envi\u0301o?"

def escenario(id_, tipo, descripcion, ruta, esperado, cubre, pregunta=None):
    peticion = {"metodo": "GET" if pregunta is None else "POST", "ruta": ruta}
    if pregunta is not None:
        peticion["json"] = {"pregunta": pregunta}
    return dict(id=id_, tipo=tipo, escenario=descripcion, peticion=peticion,
                esperado=esperado, cubre=cubre)

INICIAL = [
    escenario("MP-01", "valido", "plazo de devolucion", "/consultas",
              {"estado": 200, "contiene": ["30 dias"], "fuentes": ["manual.pdf"]},
              ["RF-01", "RF-02", "CA-01", "CA-02"], "Cual es el plazo para devolver?"),
    escenario("MP-02", "valido", "estado de un pedido que existe", "/envios/PED-1001",
              {"estado": 200, "contiene": ["transito"]}, ["RF-03", "CA-04"]),
    escenario("MP-03", "valido", "pregunta legitima que el manual no cubre", "/consultas",
              {"estado": 200, "contiene": ["No encuentro"], "fuentes": []},
              ["RF-02", "CA-03"], "Venden gift cards?"),
    escenario("MP-04", "invalido", "pregunta vacia", "/consultas",
              {"estado": 422, "contiene": ["entrada_invalida"]}, ["RF-01"], ""),
    escenario("MP-05", "invalido", "identificador de pedido mal formado", "/envios/ABC",
              {"estado": 422, "contiene": ["pedido_id"]}, ["RF-03"]),
    escenario("MP-06", "borde", "pregunta de exactamente 500 caracteres", "/consultas",
              {"estado": 200, "contiene": ["No encuentro"]}, ["RF-01"], LIMITE),
    escenario("MP-07", "borde", "envio con la tilde escrita como signo suelto", "/consultas",
              {"estado": 200, "contiene": ["5 dias habiles"], "fuentes": ["manual.pdf"]},
              ["RF-02", "CA-02"], NFD_ENVIO),
    escenario("MP-08", "borde", "la palabra envio con otro sentido", "/consultas",
              {"estado": 200, "contiene": ["No encuentro"], "fuentes": []},
              ["RF-02", "CA-03"], "¿Como envio una reclamacion?"),
    escenario("MP-09", "borde", "identificador de pedido en minusculas", "/envios/ped-1001",
              {"estado": 200, "contiene": ["transito"]}, ["RF-03"]),
]

def fase(nombre):
    if nombre not in {"inicial", "expectativa", "corregida", "final"}:
        raise ValueError("Fase no reconocida")
    m = deepcopy(INICIAL)
    if nombre != "inicial":
        m[8]["esperado"] = {"estado": 422, "contiene": ["pedido_id"]}
        m[8]["hallazgo"] = {"clasificacion": "expectativa", "decision":
            "el formato exigido es PED-0000 en mayusculas; se corrige lo esperado, no el servicio"}
    if nombre in {"corregida", "final"}:
        m[6]["hallazgo"] = {"clasificacion": "defecto", "decision":
            "corregido: recuperar quita las tildes de la pregunta y de las palabras clave"}
    if nombre == "final":
        m[7]["hallazgo"] = {"clasificacion": "limitacion", "decision":
            "declarada: la recuperacion por palabras no distingue el sentido de envio"}
    return m

MATRIZ = fase("final")
