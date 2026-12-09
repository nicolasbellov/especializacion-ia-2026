# Plan de pruebas parciales — Booking Core AI (B39/L3)

Fuente Skillnest 23527. Alcance: camino de consulta offline y lógica común de Gate 2. No incluye indexación/actualización Chroma, Gemini real, transporte HTTP/Docker, supervisión de cancelación separada ni agenda simulada aún no integrada. No equivale a certificación integral del MVP. La extracción de construir_mensajes en gate2/servicio.py conserva exactamente la plantilla y roles originales; no cambia la API.

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| config.entorno / modelo_configurado / clave_modelo / logica.modo_actual | Variables controladas | str, bool, str o excepción | monkeypatch | tests/parciales/test_config.py | No exige clave ausente | pendiente |
| logica._recuperar_offline | Pregunta str | list[Document] con fuente y origen | Corpus temporal ficticio | tests/parciales/test_recuperador.py | Renombra metadata.fuente | pendiente |
| logging_rag.filtrar_documentos_sospechosos | Document y logger | Tupla de limpios y descartados con patrones | Document y logger local | tests/parciales/test_filtro.py | Omite rechazo de inyección | pendiente |
| citas_demo.formatear_contexto | Iterable de Document | str y dict[int, str] | Document manuales | tests/parciales/test_contexto.py | Citas empiezan en cero | pendiente |
| gate2.servicio.construir_mensajes / prompt_activo | Pregunta, contexto, prompt versionado | list de SystemMessage y HumanMessage | Contexto y prompt manuales; registro académico | tests/parciales/test_prompt.py | Elimina contexto del prompt | pendiente |
| servicio_rag.generador_ensayo | Mensajes LangChain | AIMessage con usage_metadata | Mensajes manuales; se prueba generador real offline | tests/parciales/test_modelo.py | Cita siempre la fuente uno | pendiente |
| citas_demo.mapear_citas | Texto y mapa de fuentes | list de tuplas int, str | Texto y mapa manuales | tests/parciales/test_citas.py | Acepta referencia desconocida | pendiente |
| logging_rag.registrar_consumo | AIMessage, logger y simulado | dict de tokens y estado | AIMessage y logger local | tests/parciales/test_consumo.py | Pierde total observado | pendiente |
| gate2.medicion.estimar_costo_generacion | dict de uso o None | dict de costo ficticio o None | Uso manual | tests/parciales/test_costo.py | Omite costo de salida | pendiente |
| gate2.servicio.ServicioRAG.consultar | Pregunta y dependencias | ResultadoGate2 con estado y traza | Recuperador, modelo, helpers y logger controlados | tests/parciales/test_orquestador.py | No detiene generación ante descarte | pendiente |
| servicio.logica.responder | Pregunta; resultado del motor | dict estado, respuesta, fuentes, trace_id, modo | Motor espía y modo controlado | tests/parciales/test_empaquetar.py | Duplica fuentes citadas | pendiente |
| servicio.logica._obtener_motor | Modo | Motor con consultar; cache por modo | Constructor espía y cache aislada | tests/parciales/test_motor.py | Reconstruye motor en cada consulta | pendiente |

## Reproducción

Desde raíz con venv Capstone: `python verificar_defectos.py --all` (cada defecto del manifiesto practicas/u3_4/b39_mutaciones.json) y `python verificar_defectos.py --extra` (defecto distinto del plan). Cada entrada admite también el comando `python verificar_defectos.py ARCHIVO TEXTO_ACTUAL TEXTO_NUEVO PRUEBA`, copiando los valores exactos del manifiesto. Los scripts no copian .env, vectorstore, .local, .git ni archivos sin relación con la actividad.

`python verificar_parciales.py --comparar-entorno` ejecuta la suite con clave ausente y ficticia, bloquea intentos de conexión y resolución DNS mediante auditoría Python y desactiva plugins automáticos. No es una desconexión física de red ni prueba de ausencia de todas las posibles llamadas nativas. `python -m pytest tests/parciales -q` se ejecutará adicionalmente con red desconectada cuando no interfiera con trabajo/VPN. `python verificar_parciales.py` verifica PAR-1 a PAR-5; PAR-5 permanece pendiente hasta recibir y documentar evidencia de mutaciones. No marcar sí anticipadamente.

La recuperación offline es fixture por palabras clave; el generador de ensayo se prueba como implementación existente, no se reemplaza por otro doble. La orquestación se aísla con helpers inyectados. La selección/cache de motor usa constructor falso; no instancia proveedor externo. La prueba de contrato verifica formas y variantes, no pertinencia semántica.
