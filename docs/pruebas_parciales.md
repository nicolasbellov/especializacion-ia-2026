# Plan de pruebas parciales — Booking Core AI (B39/L3)

Fuente Skillnest 23527. Alcance: camino de consulta offline y lógica común de Gate 2. No incluye indexación/actualización Chroma, Gemini real, transporte HTTP/Docker, supervisión de cancelación separada ni agenda simulada aún no integrada. No equivale a certificación integral del MVP. La extracción de construir_mensajes en gate2/servicio.py conserva exactamente la plantilla y roles originales; no cambia la API.

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| config.entorno / modelo_configurado / clave_modelo / logica.modo_actual | Variables controladas | str, bool, str o excepción | monkeypatch | tests/parciales/test_config.py | No exige clave ausente | sí |
| logica._recuperar_offline | Pregunta str | list[Document] con fuente y origen | Corpus temporal ficticio | tests/parciales/test_recuperador.py | Renombra metadata.fuente | sí |
| logging_rag.filtrar_documentos_sospechosos | Document y logger | Tupla de limpios y descartados con patrones | Document y logger local | tests/parciales/test_filtro.py | Omite rechazo de inyección | sí |
| citas_demo.formatear_contexto | Iterable de Document | str y dict[int, str] | Document manuales | tests/parciales/test_contexto.py | Citas empiezan en cero | sí |
| gate2.servicio.construir_mensajes / prompt_activo | Pregunta, contexto, prompt versionado | list de SystemMessage y HumanMessage | Contexto y prompt manuales; registro académico | tests/parciales/test_prompt.py | Elimina contexto del prompt | sí |
| servicio_rag.generador_ensayo | Mensajes LangChain | AIMessage con usage_metadata | Mensajes manuales; se prueba generador real offline | tests/parciales/test_modelo.py | Cita siempre la fuente uno | sí |
| citas_demo.mapear_citas | Texto y mapa de fuentes | list de tuplas int, str | Texto y mapa manuales | tests/parciales/test_citas.py | Acepta referencia desconocida | sí |
| logging_rag.registrar_consumo | AIMessage, logger y simulado | dict de tokens y estado | AIMessage y logger local | tests/parciales/test_consumo.py | Pierde total observado | sí |
| gate2.medicion.estimar_costo_generacion | dict de uso o None | dict de costo ficticio o None | Uso manual | tests/parciales/test_costo.py | Omite costo de salida | sí |
| gate2.servicio.ServicioRAG.consultar | Pregunta y dependencias | ResultadoGate2 con estado y traza | Recuperador, modelo, helpers y logger controlados | tests/parciales/test_orquestador.py | No detiene generación ante descarte | sí |
| servicio.logica.responder | Pregunta; resultado del motor | dict estado, respuesta, fuentes, trace_id, modo | Motor espía y modo controlado | tests/parciales/test_empaquetar.py | Duplica fuentes citadas | sí |
| servicio.logica._obtener_motor | Modo | Motor con consultar; cache por modo | Constructor espía y cache aislada | tests/parciales/test_motor.py | Reconstruye motor en cada consulta | sí |

## Reproducción

Desde raíz con venv Capstone: `python verificar_defectos.py --all` (cada defecto del manifiesto practicas/u3_4/b39_mutaciones.json) y `python verificar_defectos.py --extra` (defecto distinto del plan). Cada entrada admite también el comando `python verificar_defectos.py ARCHIVO TEXTO_ACTUAL TEXTO_NUEVO PRUEBA`, copiando los valores exactos del manifiesto. Los scripts no copian .env, vectorstore, .local, .git ni archivos sin relación con la actividad.

`python verificar_parciales.py --comparar-entorno` ejecuta la suite con clave ausente y ficticia, bloquea intentos de conexión y resolución DNS mediante auditoría Python y desactiva plugins automáticos. No es una desconexión física de red ni prueba de ausencia de todas las posibles llamadas nativas. `python -m pytest tests/parciales -q` se ejecutará adicionalmente con red desconectada cuando no interfiera con trabajo/VPN. `python verificar_parciales.py` verifica PAR-1 a PAR-5; La columna Detectado se actualizó con la evidencia de Windows del 08/12/2026. La ejecución final de PAR-1 a PAR-5 queda pendiente de confirmación local.

La recuperación offline es fixture por palabras clave; el generador de ensayo se prueba como implementación existente, no se reemplaza por otro doble. La orquestación se aísla con helpers inyectados. La selección/cache de motor usa constructor falso; no instancia proveedor externo. La prueba de contrato verifica formas y variantes, no pertinencia semántica.

## Evidencia de ejecución Windows — 08/12/2026

Código evaluado: `f3ac0371f598287cdfcef09cd644abac2e966d05`; Python 3.12.8, pytest 9.1.1. Salida de terminal aportada por el estudiante: 39/39 pruebas en 3,27 s; mutaciones principales 12/12; extra 1/1; ambos controles de reversión 39/39 y fuentes intactas True.

- config: 2/4 fallos esperados; ausencia/vacío y contrato.
- recuperador: 2/3; recuperación y contrato.
- filtro: 1/3; separación de documentos.
- contexto: 2/3; numeración y fuente ausente.
- prompt: 1/4; inclusión de contexto y pregunta.
- modelo: 1/3; extracción de primera fuente recuperada.
- citas: 1/3; rechazo de cita inválida.
- consumo: 1/3; tokens observados.
- costo: 1/3; tarifa ficticia.
- orquestador: 1/4; bloqueo ante documento descartado.
- empaquetar: 1/3; fuentes únicas citadas.
- motor: 1/3; reutilización por modo.
- config-extra: 1/4; ausencia/vacío.

Comparación: clave ausente 39/39 y ficticia 39/39, con bloqueo de conexiones/DNS Python. Regresión Gate 2 y API: 33 passed, 9 subtests passed en 10,45 s. Git status inicial y final solo verificar_tuning.py sin seguimiento (preservado). Pendiente ejecución final del verificador y prueba con desconexión de red real; no se afirma que se hayan ejecutado. El 100% corresponde a estas mutaciones, no cobertura exhaustiva de defectos ni calidad semántica.

## Verificación final — 08/12/2026

En Windows, después del fast-forward a 116315289a2bf9bd14df7c1d34f0f03bda569681, se ejecutó dos veces `python verificar_parciales.py`, con resultado idéntico y código de salida 0 en ambas ocasiones:

```text
PASA PAR-1 -> 12 componentes y archivos
PASA PAR-2 -> 12 archivos con 3+ pruebas y contrato
PASA PAR-3 -> sin patrones prohibidos; bloqueo de red Python en ejecución
PASA PAR-4 -> pasan 39/39 pruebas
PASA PAR-5 -> 12 defectos documentados como detectados
5 de 5 comprobaciones cumplidas
Código de salida: 0
```

**Limitación explícita:** la desconexión física de red solicitada en la consigna se difiere por procesos laborales activos dependientes de la VPN. No se modifica VPN, firewall ni configuración de red. Evidencia alternativa: 39/39 con clave ausente y 39/39 con clave ficticia, bloqueo programático de conexiones/DNS Python. No equivale a desconexión física ni acredita aislamiento de llamadas nativas. Los cinco criterios del verificador adaptado están aprobados. Entrega académica pendiente de confirmación del estudiante.

## Revalidación tras B40/L2 — preparación (09/12/2026)

La evidencia histórica anterior permanece vigente para su revisión original, no se sobrescribe. Tras los ajustes B40, el selector de mutación de recuperación tenía dos coincidencias y el de generación ninguna. Se actualizan a los puntos únicos equivalentes (metadata.fuente en acumulación de fuentes por nombre y número de cita de cada fragmento); se conserva el defecto que se pretende detectar. La copia aislada incluye el archivo v4 del registro compartido y únicamente los dos Markdown ficticios de reprogramación/cancelación usados en la prueba de integración local del prompt. No incluye datos reales ni índices. Nuevo argumento --completo ejecuta 12 defectos principales y extra con una sola línea base y revalidación; --all/--extra conservan comportamiento. Se espera 54 pruebas parciales, 13/13 mutaciones detectadas, fuentes intactas, comparación de clave ausente/ficticia y PAR 5/5; resultados todavía no medidos. PAR-5 comprueba el registro documental, no sustituye el experimento de mutación. La desconexión física sigue diferida por VPN. Suite global del repositorio pendiente de inspección/ejecución segura.

## Revalidación tras B40/L2 — evidencia (09/12/2026)

HEAD 80da60561f2ae66a1123a5617433627737913ee7. BASE y REVERSION 54/54 PASS, fuentes intactas True, 13/13 mutaciones detectadas (12 principales + extra). Fallos deliberados por mutación: config 2/4, recuperador 7/13, filtro 1/3, contexto 2/3, prompt 2/6, modelo 3/6, citas 1/3, consumo 1/3, costo 1/3, orquestador 1/4, empaquetar 1/3, motor 1/3, config-extra 1/4; 24 fallos de aserción/ejecución de pruebas contabilizados por el verificador, no 24 defectos independientes. Comparación clave ausente/ficticia 54/54 en cada corrida con guardia Python; PAR-1 a PAR-5 5/5. Solo verificar_tuning.py sin seguimiento, preservado. Revalidación B39 aprobada para el código evolucionado; desconexión física pendiente por VPN. No extrapolar a cobertura exhaustiva o pertinencia semántica.
