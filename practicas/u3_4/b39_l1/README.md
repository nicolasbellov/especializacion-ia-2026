# U3.4 / B39-L1 — Pruebas parciales antes que la cadena completa

Fuente: Skillnest 23525. Laboratorio aislado del asistente de soporte, no se modifica servicio/logica.py ni Gate 2. Los nombres de archivos son exclusivos de B39 para evitar colisiones de pytest. Desde la raíz del repositorio, con el venv Capstone:

```powershell
& $py -m pytest practicas/u3_4/b39_l1/tests/parciales -q
& $py -m pytest practicas/u3_4/b39_l1/tests -q
& $py practicas/u3_4/b39_l1/verificar_defectos.py
& $py -m pytest tests/test_api.py -q
```

Esperado, no ejecutado todavía: 19 pruebas de componentes/par/cadena, 22 incluyendo tres pruebas HTTP didácticas con TestClient ASGI en proceso; la matriz existente del Capstone tiene 15 casos y se ejecuta por separado. No son los 33 casos del ejemplo oficial. Los cinco defectos se introducen individualmente en copias temporales, se exige el patrón de fallos de cada nivel y se comprueba la reversión tras cada uno. No usa Gemini, red, claves ni Docker. Los casos HTTP de este laboratorio tienen un oráculo deliberadamente limitado, no son una certificación funcional.

## Tabla preliminar de contratos del Capstone (inspección de código)

| Componente | Recibe | Devuelve | Doble o fixture propuesto |
|---|---|---|---|
| servicio.logica._recuperar_offline | str | lista de Document con page_content y metadata.fuente | corpus ficticio local; no modelo |
| logging_rag.filtrar_documentos_sospechosos | documentos y logger | limpios y descartados | Document escritos a mano; logger en memoria |
| citas_demo.formatear_contexto | documentos limpios | contexto str y mapa de fuentes | Document escritos a mano |
| gate2.prompt.prompt_activo + construcción de mensajes en ServicioRAG | configuración de prompt, contexto, pregunta | lista de SystemMessage y HumanMessage | contexto sintético, generador espía para observar mensajes |
| servicio_rag.generador_ensayo / adaptador Gemini | mensajes LangChain | AIMessage | mensajes escritos a mano para ensayo; proveedor simulado cuando corresponda |
| citas_demo.mapear_citas + validación de ServicioRAG | texto y mapa de fuentes | citas mapeadas y estado | texto con citas válidas, inválidas y ausentes |
| servicio.logica.responder | pregunta; resultado de ServicioRAG internamente | dict estado, respuesta, fuentes, trace_id, modo | ServicioRAG inyectado en prueba; citas duplicadas y abstención |

La recuperación offline es un fixture por palabras clave, no una evaluación semántica real. La construcción de mensajes y validación final son secciones internas del servicio, no nuevas funciones públicas. La tabla es preliminar para B39/L3; se revisará con la consigna de esa actividad. No se modifica el contrato real ni se reindexa el corpus.

## Patrones esperados (no evidencia ejecutada)

| Defecto | Parciales del componente | Cadena | HTTP didáctico |
|---|---:|---:|---:|
| D1 recuperador vacío | 2 | 3 | 1 |
| D2 pierde contexto | 2 | 3 | 0 |
| D3 devuelve dict | 2 | 1 | 1 |
| D4 duplica fuentes | 1 | 0 | 0 |
| D5 cambia campo | 3 | 3 | 1 |

El defecto D1 también revela que el chequeo de forma del recuperador pasa vacíamente si no hay documentos; las pruebas de comportamiento sí detectan la pérdida. No inferir pertinencia de fuentes ni cumplimiento de Gate 3.
