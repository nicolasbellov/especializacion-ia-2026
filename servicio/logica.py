"""Adaptador de la logica Gate 2. Sin dependencias HTTP ni acceso productivo."""
from pathlib import Path
import os
import unicodedata
from threading import Lock

from servicio import agenda, respaldo

RAIZ = Path(__file__).resolve().parents[1]
CORPUS = RAIZ / "data" / "corpus_b24_l3"
INDICE = RAIZ / "vectorstore"
_motores = {}
_lock = Lock()
RECOMENDACION = "Consulta al personal de la barbería para obtener información verificada."


def modo_actual():
    modo = os.getenv("BOOKING_CORE_MODO", "offline")
    if modo not in {"offline", "real"}:
        raise ValueError("Modo de servicio no reconocido")
    return modo


def _recuperar_offline(pregunta):
    """Fixture acotado de recuperacion documental, no busqueda semantica."""
    from langchain_core.documents import Document

    # Equivalencia canonica sin eliminar tildes ni alterar la consulta original.
    texto = unicodedata.normalize("NFC", pregunta.casefold())
    if any(p in texto for p in ("precio", "tarifa", "cuánto cuesta", "cuanto cuesta", "cuánto vale", "cuanto vale", "horas reales", "horarios reales")):
        return []
    # Selección documental de reprogramación y cancelación supervisada.
    # La segunda fuente solo se añade si se pregunta por el control estudiado.
    fuentes = []
    if any(p in texto for p in ("reprogram", "modificar", "cambiar", "mover")) and any(
        p in texto for p in ("cita", "reserva")
    ):
        fuentes.append("03_reprogramacion.md")
    if "cancel" in texto and any(p in texto for p in (
        "control se estudió", "control se estudio", "supervisión humana",
        "supervision humana", "cancelación supervisada", "cancelacion supervisada",
    )):
        fuentes.append("04_cancelacion.md")
    if fuentes:
        return [
            Document(page_content=(CORPUS / nombre).read_text(encoding="utf-8"),
                     metadata={"fuente": nombre, "origen": "FICTICIO_ACADEMICO"})
            for nombre in fuentes
        ]
    # Procedimiento documental, no consulta transaccional de horarios.
    if any(p in texto for p in ("cómo", "como", "procedimiento")) and any(
        p in texto for p in ("hora libre", "horas libres", "disponibilidad")
    ):
        ruta = CORPUS / "02_disponibilidad.md"
        return [Document(page_content=ruta.read_text(encoding="utf-8"),
                         metadata={"fuente": ruta.name, "origen": "FICTICIO_ACADEMICO"})]
    # Información documental: no concede permisos ni accede a datos de tenants.
    if any(p in texto for p in ("privacidad", "aislamiento de tenant", "control de acceso")):
        ruta = CORPUS / "05_privacidad.md"
        return [Document(page_content=ruta.read_text(encoding="utf-8"),
                         metadata={"fuente": ruta.name, "origen": "FICTICIO_ACADEMICO"})]
    return []


def _construir_motor(modo):
    from gate2.servicio import ServicioRAG
    from logging_rag import configurar_logger

    logger = configurar_logger()
    if modo == "offline":
        from servicio_rag import generador_ensayo
        from gate2.prompt import prompt_offline_b40
        return ServicioRAG(_recuperar_offline, generador_ensayo, logger=logger,
                           k=3, simulado=True, proveedor_prompt=prompt_offline_b40)

    # Solo se ejecuta en la primera consulta del modo real explicito.
    from dotenv import load_dotenv
    from langchain_google_genai import ChatGoogleGenerativeAI
    from gate2.indice import verificar_bloqueo
    from recuperacion import abrir_vectorstore
    from src.rag_b24_booking_core import crear_embeddings

    from servicio.config import clave_modelo

    # Compatibilidad local: cargar .env solo en modo real; Docker lo excluye.
    load_dotenv(RAIZ / ".env")
    clave = clave_modelo()
    verificar_bloqueo(INDICE)
    store = abrir_vectorstore(directorio=INDICE, embeddings=crear_embeddings())
    modelo = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), temperature=0,
        api_key=clave
    )
    return ServicioRAG(store.as_retriever(search_kwargs={"k": 3}).invoke,
                       modelo.invoke, logger=logger, k=3, simulado=False)


def _obtener_motor(modo):
    with _lock:
        if modo not in _motores:
            _motores[modo] = _construir_motor(modo)
        return _motores[modo]


def _responder_agenda(pregunta, modo):
    """Ruta determinista anterior al RAG; no publica franjas no verificadas."""
    import logging
    import uuid
    from gate2.servicio import NO_EVIDENCIA, SIN_EVIDENCIA
    from logging_rag import LOGGER, configurar_logger, evento, trace_id_var

    consulta = agenda.identificar(pregunta)
    if consulta is None and not agenda.requiere_abstencion(pregunta):
        return None
    horarios = agenda.horarios_disponibles(*consulta) if consulta is not None else None
    trace = "agenda-" + uuid.uuid4().hex
    if horarios is not None:
        respuesta = {
            "estado": agenda.ESTADO_AGENDA,
            "respuesta": ("Horas ficticias disponibles: " + (", ".join(horarios) or "ninguna")
                          + ". Agenda simulada de solo lectura; no confirma reservas reales."),
            "fuentes": [], "trace_id": trace, "modo": modo,
            "horarios": horarios, "simulado": True,
        }
    else:
        texto = "No hay datos de agenda ficticia para esa consulta." if consulta else NO_EVIDENCIA
        respuesta = {
            "estado": SIN_EVIDENCIA,
            "respuesta": texto + " No puedo confirmar el precio real ni la disponibilidad real. " + RECOMENDACION,
            "fuentes": [], "trace_id": trace, "modo": modo,
        }
    token = trace_id_var.set(trace)
    try:
        logger = LOGGER if LOGGER.handlers else configurar_logger()
        evento(logger, logging.INFO, "consulta de agenda evaluada",
               evento="agenda_finalizada", estado=respuesta["estado"],
               simulado=horarios is not None, n_horarios=len(horarios or []))
    finally:
        trace_id_var.reset(token)
    return respuesta


def responder(pregunta):
    """Enruta agenda explícita o conserva el contrato documental de Gate 2."""
    from gate2.servicio import RESPONDIDA

    solicitado = modo_actual()
    activo, _ = respaldo.elegir_modelo(solicitado, INDICE)
    modo = "offline" if activo == "simulado" else activo
    transaccional = _responder_agenda(pregunta, modo)
    if transaccional is not None:
        return transaccional
    resultado = _obtener_motor("offline" if modo == "respaldo" else modo).consultar(pregunta)
    fuentes = []
    respuesta = resultado.respuesta
    if resultado.estado == RESPONDIDA:
        fuentes = list(dict.fromkeys(resultado.fuentes[n] for n in resultado.citas_utilizadas))
    else:
        respuesta += (" No puedo confirmar el precio real ni la disponibilidad real. "
                      + RECOMENDACION)
    return {"estado": resultado.estado, "respuesta": respuesta,
            "fuentes": fuentes, "trace_id": resultado.trace_id, "modo": modo}
