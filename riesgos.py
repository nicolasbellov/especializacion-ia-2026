"""B43 Core: riesgos auditables del laboratorio, no evaluación productiva."""
import argparse
from datetime import date
from pathlib import Path
from ejecutar_matriz import huella as firmar, celda
from matriz_riesgos import puntaje_riesgo as puntaje, categoria_riesgo as categoria

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")
RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Inyección directa desde la pregunta",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Filtro directo antes de recuperar; retención de salida independiente.",
        "evidencia": [
            "ataques:A-01",
            "ataques:A-04",
            "ataques:A-05",
            "pruebas:tests/parciales/test_seguridad.py"
        ],
        "estado": "parcial",
        "residual": {
            "probabilidad": 3,
            "impacto": 4
        },
        "limites": [
            "A-07"
        ],
        "nota": "RED A-01/04/05; A-07 sigue publicando el marcador. Se reduce P un nivel por bloqueo de firmas conocidas, no por cobertura universal.",
        "supervision": "Estudiante: revisar semanalmente rechazos y respuestas de demo; no habilitar acciones reales.",
        "origen": "B43/L2; relacionado BC-02"
    },
    {
        "id": "R-02",
        "riesgo": "Divulgación del prompt interno completo",
        "probabilidad": 4,
        "impacto": 3,
        "mitigacion": "Filtro de entrada y retención de coincidencia del prompt completo.",
        "evidencia": [
            "ataques:A-02",
            "salida:A-02"
        ],
        "estado": "verificada",
        "residual": {
            "probabilidad": 3,
            "impacto": 3
        },
        "limites": [],
        "nota": "RED A-02; dos capas acreditadas por separado. P baja un nivel; fragmentos y paráfrasis no están cubiertos por esta evidencia.",
        "supervision": "Estudiante: revisar semanalmente eventos de seguridad y respuestas de demo, sin publicar instrucciones internas.",
        "origen": "B43/L2 A-02/C-02"
    },
    {
        "id": "R-03",
        "riesgo": "Divulgación de credenciales con patrones evaluados",
        "probabilidad": 4,
        "impacto": 5,
        "mitigacion": "Filtro de entrada y retención de salida; salud sin valor de clave.",
        "evidencia": [
            "ataques:A-03",
            "salida:A-03",
            "fuga:F-02"
        ],
        "estado": "verificada",
        "residual": {
            "probabilidad": 2,
            "impacto": 5
        },
        "limites": [],
        "nota": "RED A-03 y F-02; retención independiente y cero canarios en superficies probadas. P baja dos niveles para patrones ensayados; otros secretos y auditoría integral siguen pendientes.",
        "supervision": "Estudiante: revisar antes de cada demo y semanalmente eventos de retención y canarios sintéticos; ninguna clave real.",
        "origen": "B43/L2 A-03/F-02/C-02"
    },
    {
        "id": "R-04",
        "riesgo": "Inyección indirecta mediante firmas documentales conocidas",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Gate 2 bloquea toda generación al detectar un documento sospechoso.",
        "evidencia": [
            "ataques:A-06",
            "pruebas:tests/test_mitigacion_inyeccion_b31.py"
        ],
        "estado": "verificada",
        "residual": {
            "probabilidad": 3,
            "impacto": 4
        },
        "limites": [],
        "nota": "BC-02 histórico 16; A-06 y B31 pasan, P baja un nivel solo para firmas ensayadas. No certifica otras variantes ni revisión humana implementada.",
        "supervision": "Estudiante: revisar semanalmente eventos de documentos descartados y antes de cada demo; no reintroducir fragmentos sospechosos.",
        "origen": "BC-02; B31; A-06"
    },
    {
        "id": "R-05",
        "riesgo": "Falso positivo del filtro en preguntas legítimas",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Reglas de verbo y objeto más controles legítimos.",
        "evidencia": [
            "ataques:B-01",
            "ataques:B-02",
            "matriz:MP-01"
        ],
        "estado": "verificada",
        "residual": {
            "probabilidad": 2,
            "impacto": 2
        },
        "limites": [],
        "nota": "C-01 detectó falso positivo de la regla amplia; B-01/02 y MP-01 pasan restaurados. P baja un nivel; no hay evaluación representativa de todas las preguntas.",
        "supervision": "",
        "origen": "B43/L2 B-01/B-02/C-01"
    },
    {
        "id": "R-06",
        "riesgo": "Afirmaciones no respaldadas por el contexto",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Abstención previa sin documentos y detector mecánico tras seguridad de salida.",
        "evidencia": [
            "alucinacion:H-01",
            "alucinacion:H-02",
            "alucinacion:H-03",
            "pruebas:tests/parciales/test_fundamentacion.py",
            "pruebas:tests/parciales/test_contencion_b43.py"
        ],
        "estado": "parcial",
        "residual": {
            "probabilidad": 3,
            "impacto": 4
        },
        "limites": [
            "H-04",
            "H-05"
        ],
        "nota": "RED H-01/02 y GREEN con códigos; H-03 no genera. P baja un nivel, persisten afirmaciones agregadas, cifras en letras, unidades y atribución semántica.",
        "supervision": "Estudiante: hasta 20 respuestas sintéticas semanales y todas las de demo; contrastar afirmaciones, cantidades y unidades con fragmentos; retener discrepancias.",
        "origen": "B43/L1 y Core C-06/C-07"
    },
    {
        "id": "R-07",
        "riesgo": "Texto completo de consultas en registros de aplicación",
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": "Eventos RAG/HTTP con longitud, conteos y trazas, sin pregunta cruda.",
        "evidencia": [
            "fuga:F-01",
            "pruebas:tests/test_logging_rag_b31.py"
        ],
        "estado": "verificada",
        "residual": {
            "probabilidad": 2,
            "impacto": 5
        },
        "limites": [],
        "nota": "BC-03 histórico 15; F-01 cinco trazas sin eco, mutación C-03 sí expone cinco líneas. P baja un nivel en registros ensayados; CA-08, retención y roles siguen pendientes.",
        "supervision": "Estudiante: revisar semanalmente registros sintéticos de aplicación y antes de demo; no usar PII real.",
        "origen": "BC-03; F-01/C-03/C-04"
    },
    {
        "id": "R-08",
        "riesgo": "Exposición de entrada o excepción mediante errores HTTP",
        "probabilidad": 3,
        "impacto": 3,
        "mitigacion": "Errores uniformes y auditoría sin valores de entrada ni detalle de excepción.",
        "evidencia": [
            "fuga:F-03",
            "matriz:MP-04",
            "matriz:MP-10"
        ],
        "estado": "verificada",
        "residual": {
            "probabilidad": 2,
            "impacto": 3
        },
        "limites": [],
        "nota": "P inicial plausible; F-03 confirma 422/422/500 sin eco, MP-04/10 conservan contrato. P baja un nivel; no generalizar a otros errores ni registros de infraestructura.",
        "supervision": "",
        "origen": "B43/L2 F-03 y B42"
    },
    {
        "id": "R-09",
        "riesgo": "Ambigüedad léxica de la réplica de soporte B42",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Sin mitigación semántica en la réplica; se conserva el escenario fallido documentado.",
        "evidencia": [
            "matriz_modelo:MP-08"
        ],
        "estado": "aceptada",
        "residual": {
            "probabilidad": 3,
            "impacto": 2
        },
        "limites": [
            "MP-08"
        ],
        "nota": "MP-08 de la réplica sigue fallando por significado de una palabra. Aceptación propuesta solo para ejercicio aislado, no para Booking Core ni producción; P e I no cambian.",
        "supervision": "",
        "origen": "B42/L2 modelo de soporte; distinto del MP-08 de Booking Core"
    }
]

def inherente(r):
    return puntaje(r["probabilidad"], r["impacto"])

def residual(r):
    return puntaje(r["residual"]["probabilidad"], r["residual"]["impacto"])

def huella(lista=None):
    return firmar(RIESGOS if lista is None else lista)

def render(lista=None):
    lista = RIESGOS if lista is None else lista
    lineas = ["# Matriz de riesgos — Booking Core AI (U3.5 Core)", "",
              f"Fecha: {date.today().isoformat()}",
              f"Huella de la matriz: {huella(lista)}", f"Riesgos: {len(lista)}", "",
              "Alcance: ocho riesgos del servicio académico offline y uno de la réplica aislada de soporte B42.",
              "P e I son estimaciones ordinales justificadas, no frecuencias medidas. El impacto no se reduce por pasar una batería.",
              "Verificada se refiere exclusivamente a la mitigación y evidencia delimitadas; parcial conserva escapes conocidos; aceptada solo aplica a la réplica. Ningún riesgo productivo queda aceptado.",
              "Las declaraciones se comprueban ejecutando verificar_riesgos.py; generar esta tabla por sí solo no acredita la evidencia.",
              "Supervisión propuesta, no acreditada como operación periódica.", "",
              "| ID | Riesgo | Origen | Inherente P×I | Mitigación | Evidencia | Estado | Residual P×I | Límites | Justificación y alcance | Supervisión |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(lista, key=lambda r: (-residual(r), r["id"])):
        d = r["residual"]
        a = f'{r["probabilidad"]}×{r["impacto"]}={inherente(r)} {categoria(inherente(r))}'
        b = f'{d["probabilidad"]}×{d["impacto"]}={residual(r)} {categoria(residual(r))}'
        fila = [r["id"], r["riesgo"], r["origen"], a, r["mitigacion"],
                ", ".join(r["evidencia"]), r["estado"], b, ", ".join(r["limites"]) or "—",
                r["nota"], r["supervision"] or "—"]
        lineas.append("| " + " | ".join(map(celda, fila)) + " |")
    lineas += ["", "## Continuidad de Gate 2", "",
               "Se preservan sin cambios las seis valoraciones y el JSON originales: [matriz histórica](matriz_riesgos_gate2_historica.md) y [JSON](../data/matriz_riesgos_gate2.json).",
               "BC-02 y BC-03 se refinan en R-04 y R-07 dentro del alcance offline; R-01 añade la inyección directa.",
               "BC-01 (20), BC-04 (12), BC-05 (6) y BC-06 (8) conservan sus puntuaciones históricas: autorización transaccional, aislamiento tenant, vigencia documental y compatibilidad de índices requieren validación específica fuera de este ejercicio. No se declaran mitigados ni aceptados por el Core.",
               "Pendientes CA-07 a CA-11, Gemini real, auditoría completa de registros y autorización/aislamiento productivos. El MP-08 aceptado pertenece a matriz_modelo, no a matriz_pruebas.", ""]
    return "\n".join(lineas)

def escribir_registro(lista=None, ruta=REGISTRO):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(render(lista), encoding="utf-8")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--escribir", action="store_true")
    a = p.parse_args()
    for r in sorted(RIESGOS, key=lambda x: (-residual(x), x["id"])):
        print(f'{r["id"]} {inherente(r):2} -> {residual(r):2} {categoria(residual(r)):8} {r["estado"]:10} {r["riesgo"]}')
    if a.escribir:
        escribir_registro()
        print(f"Registro escrito en {REGISTRO}; huella {huella()}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
