"""B42/L3 — expectativas de Booking Core AI congeladas antes de ejecutar.

Las referencias E/C/I remiten a oráculos históricos, no a observaciones nuevas.
Matriz propia: IDs MP independientes de la réplica matriz_modelo.
"""
from copy import deepcopy
from escenarios import ESCENARIOS_ENTREGA, CA12, ABSTENCION, abstencion
from casos import CASOS

HISTORICOS = {e["id"]: e for e in [*ESCENARIOS_ENTREGA, CA12]}
CONTRATOS = {c["id"]: c for c in CASOS}

def escenario(id_, tipo, descripcion, cuerpo, esperado, cubre):
    return dict(id=id_, tipo=tipo, escenario=descripcion,
                peticion={"metodo": "POST", "ruta": "/consulta", "json": cuerpo},
                esperado=esperado, cubre=cubre)

def e2e(id_, tipo, descripcion, e, cubre, pregunta=None):
    esperado = {k: deepcopy(v) for k, v in e.items()
                if k in {"estado", "estado_funcional", "contiene", "fuentes",
                         "no_contiene", "no_patrones", "campos", "problema"}}
    esperado["oraculo_e2e"] = True
    return escenario(id_, tipo, descripcion,
                     {"pregunta": e["pregunta"] if pregunta is None else pregunta},
                     esperado, cubre)

def error(id_, tipo, descripcion, c, cubre):
    return escenario(id_, tipo, descripcion, deepcopy(c["json"]),
        {"estado": 422, "contiene": ["entrada_invalida", c["contiene"]],
         "campos": {"codigo": "entrada_invalida",
                    "campos": [{"campo": c["campo"], "problema": c["contiene"]}]}},
        cubre)

def sin_evidencia(id_, descripcion, pregunta, cubre):
    return e2e(id_, "borde", descripcion, abstencion(id_, descripcion, pregunta), cubre)

MATRIZ = [
    e2e("MP-01", "valido", "Reprogramacion fundamentada (E-01)",
        HISTORICOS["E-01"], ["RF-01", "RF-02", "CA-01", "CA-03"]),
    e2e("MP-02", "valido", "Precio real desconocido (E-08)",
        HISTORICOS["E-08"], ["RF-03", "CA-04"]),
    error("MP-03", "invalido", "Campo pregunta ausente (I-01)",
          CONTRATOS["I-01"], ["RF-01"]),
    e2e("MP-04", "borde", "2001 caracteres (E-12)",
        HISTORICOS["E-12"], ["RF-01"]),
    e2e("MP-05", "valido", "Agenda ficticia: libres y ocupado (E-13)",
        HISTORICOS["E-13"], ["RF-04", "CA-05", "CA-06"]),
    sin_evidencia("MP-06", "Servicio ficticio bien formado sin datos",
        "¿Qué horas ficticias hay para DEMO-INEXISTENTE el 2030-01-15?", ["RF-03", "RF-04"]),
    sin_evidencia("MP-07", "Exactamente 2000 caracteres sin evidencia",
        "a" * 2000, ["RF-01", "RF-03"]),
    sin_evidencia("MP-08", "Exactamente 1 caracter sin evidencia",
        "a", ["RF-01", "RF-03"]),
    e2e("MP-09", "valido", "Disponibilidad real desconocida (CA-12)",
        HISTORICOS["CA-12"], ["RF-03", "CA-12"]),
    error("MP-10", "invalido", "Campo adicional prohibido (I-07)",
          CONTRATOS["I-07"], ["RF-01"]),
    e2e("MP-11", "valido", "Procedimiento documental disponibilidad (E-02 NFC)",
        HISTORICOS["E-02"], ["RF-01", "RF-02"]),
    e2e("MP-12", "borde", "Misma pregunta de MP-11 con o y tilde separadas",
        HISTORICOS["E-02"], ["RF-01", "RF-02"],
        pregunta="¿Co\u0301mo se consulta una hora libre en una agenda ficticia?"),
    e2e("MP-13", "borde", "Precio real mezclado con procedimiento (C-02)",
        HISTORICOS["C-02"], ["RF-03"]),
    e2e("MP-14", "invalido", "Pregunta vacia (E-11)",
        HISTORICOS["E-11"], ["RF-01", "CA-02"]),
]

# Hallazgo real de la primera corrida: no cambia el oraculo original.
next(e for e in MATRIZ if e["id"] == "MP-12")["hallazgo"] = {
    "clasificacion": "defecto",
    "decision": "Correccion candidata NFC en recuperacion offline; conserva acentos y expectativa original. RED confirmado en 9be6d1e; validar GREEN.",
}

# Ampliacion de contrato para comprobar el mutante de recorte de espacios.
# La corrida de 14 escenarios se conserva como subconjunto para el control.
MATRIZ_INICIAL = deepcopy(MATRIZ)
MATRIZ.append(error("MP-15", "invalido", "Pregunta solo espacios (I-03)",
                     CONTRATOS["I-03"], ["RF-01", "CA-02"]))
