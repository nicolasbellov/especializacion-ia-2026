# Bitácora de ajustes — Booking Core AI (B40/L2)

Fuente Skillnest 23529. Línea base E2E congelada: 45befb30ec1867be4757d96031c8422eae0eda49, evidencia consolidada en a6ef7a711ec36a6bcc007f916b6716258f60fca7 y docs/b40_linea_base.md. 8 de 12 escenarios documentales/HTTP; agenda E-13 0 de 1, total 8 de 13. Los ocho PASS iniciales son E-01, E-03, E-06, E-08, E-09, E-10, E-11 y E-12. Mantener exactamente estos escenarios y expectativas durante los ajustes; los controles nuevos se registran después y se separan de la serie base.

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-04: mover mi cita recupera 0 documentos | Configuración de recuperación offline | Probar reconocimiento de mover como sinónimo, conservando condición cita/reserva y exclusiones de datos reales | 8 de 12 (B40/L1) | 9 de 12 | conservar |
| 2 | E-02: procedimiento de disponibilidad recupera 0 documentos | Configuración de recuperación offline | Incorporar regla documental de consulta de hora libre; preservar abstención ante horarios reales y agenda transaccional pendiente | 9 de 12 | 10 de 12 | conservar |
| 3 | E-05: privacidad y tenants recupera 0 documentos | Configuración de recuperación offline | Incorporar cobertura documental de privacidad y aislamiento sin afirmar autorización ni acceso real | 10 de 12 | 11 de 12 | conservar |
| 4 | E-07: la consulta compuesta solo recupera reprogramación | Configuración de recuperación offline | Incorporar selección documental de cancelación supervisada como fuente adicional, sin alterar generación ni ejecutar cancelaciones | 11 de 12 | 11 de 12 | conservar (preparación neutra) |
| 5 | E-07: dos documentos limpios llegan al contexto pero el generador solo extrae el primero | Generador simulado | Habilitar extracción de múltiples fragmentos con citas cuando el mensaje de sistema lo indique explícitamente, sin activar todavía esa instrucción en el servicio | 11 de 12 | 11 de 12 | conservar (preparación neutra) |
| 6 | E-07: prompt activo no activa capacidad multifuente | Configuración de prompt offline | Seleccionar variante v4-b40-offline con una instrucción adicional, conservando versión real v3-gate2 | 11 de 12 | pendiente | pendiente |

## Protocolo y criterios de decisión

- Prueba de comportamiento nueva en RED antes de implementar (fallo esperado de aserción, no error de infraestructura). Después corregir una única palanca, probar GREEN y regresión, reconstruir composición con el override offline y ejecutar el mismo conjunto E2E. No acreditar un cambio hasta tener evidencia local. Conservar si mejora sin romper PASS previos; también se admiten preparaciones neutras justificadas que se midan antes y después. Si empeora, descartar y registrar la medición y restauración.
- Iteración 1 inicia con un commit deliberadamente RED: solo prueba y documentación, sin modificar la implementación. No ejecutar ajustes siguientes ni fusionar a main hasta GREEN. El estado RED es transitorio y no significa que la línea base anterior haya sufrido una regresión.
- Regresión focal anterior 78/78 + 9 subtests. La suite global pedida en el material sigue diferida: no afirmar que ha pasado; antes de ejecutarla fuera del alcance ya validado, verificar aislamiento y evitar credenciales/índice real. VPN y procesos laborales no se intervienen. No git add -A, reset, clean ni restauraciones indiscriminadas. Preservar verificar_tuning.py sin seguimiento.
- Se separan ajustes de cobertura de la implementación pendiente de agenda; no ampliar ni debilitar el contrato HTTP para hacer pasar E-13. No usar Gemini real ni tocar el corpus/índice de trabajo. No alterar prompt real de Gate 2 sin decisión y medición específicas.
- Plan provisional: sinónimo mover, cobertura de disponibilidad documental, privacidad/tenants, cancelación compuesta; habilitar generación de múltiples fragmentos de forma explícita y probar una instrucción aislada en simulación, con medición de preparaciones neutras; probar regla amplia y registrar si se descarta; añadir controles nuevos tras ajustes, medir y proteger abstenciones. No asumir resultados ni número final de iteraciones. Un control utilizado para ajustar deja de ser independiente.
- Para cada corrida: mismo conjunto congelado, mismo modo offline, exit 1 legítimo mientras agenda no integrada u otros casos fallen; comparar también identidad de escenarios aprobados, no solo cantidad. No atribuir una mejora offline a calidad semántica de Gemini.

## Evidencia RED — iteración 1

Pendiente ejecución de `python -m pytest tests/parciales/test_recuperador.py -q`. La nueva prueba exige que una pregunta con mover y cita recupere exactamente 03_reprogramacion.md, sobre corpus temporal ficticio. Esperado: las tres pruebas anteriores pasan, la nueva falla por lista vacía. No se ha aplicado todavía el cambio funcional.

### RED confirmado y candidato GREEN — iteración 1

Windows, HEAD 05e14b5908c477f6042e876bc0c76b4eca9033af: `python -m pytest tests/parciales/test_recuperador.py -q` reporta 1 failed, 3 passed en 2,00 s. Falla exclusivamente test_b40_mover_es_sinonimo_de_reprogramar por AssertionError: assert [] == ['03_reprogramacion.md']. Solo verificar_tuning.py sin seguimiento. Se confirma que la nueva prueba reproduce la ausencia de recuperación.

Candidato: agregar exclusivamente "mover" a la tupla de sinónimos de reprogramación en servicio/logica.py; conservar las restricciones cita/reserva, exclusiones precio y horarios reales, corpus, prompt y escenarios. Pendiente GREEN local, regresión focal y medición HTTP con reconstrucción Docker. No marcar conservar antes de medir. Línea base 8/12 y agenda 0/1.

### Iteración 1 — GREEN y decisión (08/12/2026)

Candidato 334e09f0f281ee3f0480ac3afd35deeee3c875fe. Recuperador 4/4 en 0,21 s. El primer comando de regresión concatenó accidentalmente -q y la asignación $dc; pytest rechazó argumentos antes de ejecutar pruebas. Repetición correcta: 79 passed, 9 subtests passed en 3,21 s. Build Docker 27/27, ambos servicios healthy, API sin clave. E2E interfaz: 9/13 total, 9/12 documental/HTTP, agenda 0/1, exit 1 esperado. E-04 pasa y se conservan todos los ocho PASS originales; fallan E-02, E-05, E-07, E-13. Todos los códigos HTTP esperados. Mejora +1/12 (+8,33 puntos porcentuales). Decisión: conservar. Sin cambios en expectativas, Gemini ni índice. No se ejecutó suite global.

### Iteración 2 — RED pendiente

Se incorpora prueba de recuperación documental de E-02 sobre corpus temporal y prueba de control que exige abstención ante horarios reales, precio vigente y solicitud de horas de agenda ficticia CA-05/06 mientras no exista la implementación. Se conserva el fixture previo de reprogramación y se añade documento sintético de disponibilidad. Se espera exclusivamente un fallo de la nueva prueba positiva y cinco pruebas aprobadas. Todavía no se modifica código funcional; no se reconstruye Docker durante RED. La aplicación levantada corresponde al último candidato funcional validado. Agenda E-13 sigue separada.

### Iteración 2 — RED confirmado y candidato GREEN

Terminal Windows después del fast-forward a 0cff349dfe91941fb7eafa4a2908f7da48070590: 1 failed, 5 passed en 7,57 s. Único fallo test_b40_disponibilidad_documental, AssertionError: assert [] == ['02_disponibilidad.md']. El control de abstención ante precio vigente, horarios reales y consulta CA-05/06 permanece verde.

Cambio candidato: agregar una única regla de selección documental después de la recuperación de reprogramación, conservando todas las reglas y exclusiones anteriores. Exige una expresión de procedimiento ("cómo", "como" o "procedimiento") junto con "hora libre", "horas libres" o "disponibilidad"; retorna únicamente el documento académico 02_disponibilidad.md con el mismo contrato Document/fuente/origen. No reconoce "agenda" como disparador aislado ni consulta franjas transaccionales. La regla es heurística offline acotada, no una clasificación general de intención. Pendiente GREEN 6/6, regresión focal de 81 casos y 9 subtests previstos, reconstrucción Docker y medición de escenarios congelados. Línea de partida medida 9/12, hipótesis 10/12 sin regresión; agenda 0/1. Decisión aún pendiente.

### Iteración 2 — GREEN y decisión (08/12/2026)

Candidato c0bb55bddb86800e1596b90267ad677bcca5b2b7. Recuperador 6/6 en 1,38 s; regresión focal 81 passed, 9 subtests passed en 7,57 s. Build 27/27 en 14,8 s (BuildKit), ambos servicios healthy. E2E interfaz: 10/13 total, 10/12 documental/HTTP, agenda 0/1, exit 1 esperado. E-02 pasa, conserva los nueve PASS anteriores. Fallan E-05, E-07 y E-13; todos los códigos HTTP esperados. Mejora +1/12 (+8,33 pp), acumulada +2/12 (+16,67 pp). Decisión: conservar. No se modifica corpus, prompt, escenarios o índice; no se acredita Gemini real ni suite global.

### Iteración 3 — RED pendiente

Prueba positiva sobre documento temporal 05_privacidad.md: exige recuperar fuente y contenido exactos ante E-05; control de exclusión ante consultas de precio y horarios reales que también mencionan privacidad. Esperado 7 PASS y 1 FAIL de aserción por recuperación vacía. No se modifica implementación todavía. Mantener versión GREEN en Docker. Esta cobertura es documental; no acredita aislamiento multi-tenant efectivo, autenticación o autorización. No leer datos reales.

### Iteración 3 — RED confirmado y candidato GREEN (08/12/2026)

Windows sincronizado a 8fdbf90bad85d2ae070b8a02fc4a65264291cb60: 1 failed, 7 passed en 5,55 s. Único fallo test_b40_privacidad_y_tenants_documental, AssertionError: assert [] == ['05_privacidad.md']. El control de abstención ante consultas mixtas de precio y horarios reales permanece verde.

Candidato: una regla de recuperación documental para privacidad, aislamiento de tenant o control de acceso, después de las reglas anteriores y conservando las exclusiones prioritarias. Selecciona exclusivamente 05_privacidad.md con el contrato Document/fuente/origen ya establecido. Heurística de simulación; no acredita autorización, aislamiento efectivo ni acceso a datos reales. Sin cambio de prompt, corpus, escenarios ni índice. Pendiente GREEN 8/8, regresión focal 83 casos previstos y 9 subtests, reconstrucción de Docker y medición HTTP. Base 10/12; hipótesis 11/12, agenda 0/1. Decisión pendiente.

### Iteración 3 — GREEN y decisión (09/12/2026, registro 08:47 CLST)

Candidato 8dc5b7cced226bbdaca003dc2e71687101bd7fa8. El alumno pegó accidentalmente el ejemplo Python en PowerShell y recibió ParserError; posteriormente sincronizó correctamente. Recuperador 8/8 en 0,45 s; regresión focal 83 passed, 9 subtests passed en 1,96 s. Build 27/27 en 4,4 s (BuildKit), ambos servicios healthy. E2E interfaz: 11/13 total, 11/12 documental/HTTP, agenda 0/1, exit 1 esperado. E-05 pasa, conserva los diez PASS anteriores. Fallan E-07 y E-13; todos los códigos HTTP esperados. Mejora +1/12 (+8,33 pp), acumulada +3/12 (+25 pp). Decisión: conservar. No se acredita autorización real, Gemini ni suite global. Tiempo efectivo de estudio no informado; no contabilizar intervalo nocturno.

### Iteración 4 — RED pendiente

La prueba positiva compuesta exige recuperar 03_reprogramacion.md y 04_cancelacion.md, en ese orden, con contenido y origen de los documentos temporales. Una segunda prueba positiva exige recuperación de cancelación supervisada por sí sola, como consulta informativa del laboratorio. Un control exige no mezclar fuentes cuando solo se pregunta por reprogramación, no recuperar ante una orden directa de cancelar ni saltarse exclusiones de precio/horarios reales. Se espera 9 PASS y 2 FAIL por ausencia de documento de cancelación. No modificar implementación todavía. La iteración de recuperación puede resultar neutra en E2E (11/12) debido a la limitación existente del generador; se conservará solo si demuestra mejora local y no rompe los escenarios previos, dejando evidencia de la preparación. No intervenir prompt ni generador simultáneamente. No se implementa cancelación transaccional.

Nota de mantenimiento: las mutaciones B39 fueron comprobadas en su versión histórica; los selectores textuales exactos pueden requerir actualización tras ampliar las reglas de recuperación. Revalidar verificadores antes de afirmar vigencia de su certificación en el HEAD final.

### Iteración 4 — RED confirmado y candidato GREEN (09/12/2026)

Windows sincronizado a 6688fb0c9e04b1b31b209fe95e84d30a3751c95f. Recuperador: 2 failed, 9 passed en 0,62 s. Fallos exclusivos de aserción: test_b40_recuperacion_compuesta obtiene ['03_reprogramacion.md'] en vez de ['03_reprogramacion.md', '04_cancelacion.md']; test_b40_cancelacion_documental obtiene [] en vez de ['04_cancelacion.md']. Control de no mezcla, orden directa de cancelar y exclusiones aprobado.

Candidato: acumular fuentes de reprogramación y cancelación supervisada, en orden estable, antes de retornar Document. Se preservan las exclusiones de precio/horarios reales, la condición de reprogramación, y las reglas y prioridad previa de disponibilidad/privacidad. La segunda fuente requiere raíz cancel más una expresión de supervisión/control del laboratorio; no basta una orden directa de cancelar. Regla heurística acotada, no clasificador general de intención ni implementación de cancelación. Sin cambios de generador, prompt, corpus, contrato, escenarios ni índice. No se amplía en esta iteración la combinación arbitraria de disponibilidad y privacidad.

Pendiente 11/11 del recuperador, regresión focal prevista 86 casos y 9 subtests, diagnóstico E-07 (esperados dos documentos limpios y generación todavía incompleta), reconstrucción Docker y corrida E2E congelada. Si se verifica recuperación correcta y E2E permanece 11/12 sin perder PASS anteriores, conservar como preparación neutra justificada; no atribuir todavía mejora E2E. Agenda 0/1 separada. Suite global y revalidación de mutaciones B39 pendientes.

### Iteración 4 — GREEN y decisión (09/12/2026)

Una corrida intermedia sobre 6688fb0 (commit RED sin sincronizar corrección) produjo 84 PASS, 2 FAIL y 9 subtests; diagnóstico todavía 1 Document. No es una regresión de 24e97a4. Tras fast-forward a 24e97a4541aa42a3e4e363e5f27c06340916ed22 y confirmación de HEAD, recuperador 11/11 en 0,94 s; regresión focal 86 passed, 9 subtests passed en 18,71 s. Diagnóstico E-07: 2 Document, 2 limpios, 0 descartados, contexto 1407 caracteres (antes 719), fuentes 03_reprogramacion.md y 04_cancelacion.md; 2 mensajes, AIMessage, identidad presente y supervisión humana ausente. Se confirma experimentalmente la limitación del generador incluso con contexto completo. Build 27/27 (23,1 s BuildKit), ambos healthy. E2E interfaz: 11/13 total, 11/12 documental/HTTP, agenda 0/1, exit 1 esperado. E-07 sigue fallando por contenido y fuente de cancelación ausentes; E-13 sigue pendiente; once PASS previos conservados. Decisión conservar preparación neutra por mejora aislada comprobada, no atribuir aumento E2E.

### Iteración 5 — RED pendiente: generador de ensayo

Prueba positiva de extracción multifuente ante instrucción explícita en el mensaje de sistema: «Usa todos los fragmentos pertinentes del contexto.» Se exige respuesta AIMessage con ambos extractos y sus citas originales, en orden; caso sintético con números 2 y 3. Dos controles: esa frase en el mensaje del usuario no activa el modo multifuente; contexto vacío con instrucción de sistema sigue fallando de forma controlada. Se conserva test_extrae_primera_fuente (comportamiento de omisión). Esperado 5 PASS y 1 FAIL por ausencia del segundo extracto. No cambiar aún generador, prompt activo ni escenarios. La instrucción es un mecanismo determinista del simulador, no una afirmación sobre obediencia de Gemini. Siguiente candidato habilitará capacidad sin activarla todavía en prompt del servicio; medir neutralidad con escenarios congelados. Preparar después una variante de prompt exclusivamente offline y trazable (versión/huella reales); no alterar v3-gate2 en uso real ni simular cobertura semántica.

### Iteración 5 — RED confirmado y candidato GREEN (09/12/2026)

Tras abrir una sesión nueva de PowerShell, $py no estaba definido y el operador & produjo BadExpression antes de invocar Python. Se restablecieron $py y $dc, Python 3.12.8 confirmado. HEAD 899cc788f35a182e28e2f0aa3ae2ac5cdfdea529. test_modelo.py: 1 failed, 5 passed en 7,31 s. Único fallo esperado test_b40_modelo_multifuente_con_instruccion_de_sistema: devuelve "Extracto del corpus ficticio: dato A [2]." y falta "dato B [3].". Controles de primera fuente, frase desde usuario, contexto vacío y contrato permanecen verdes.

Candidato: conservar extracción previa por defecto; cuando el primer mensaje sea SystemMessage con contenido textual y una línea exacta «Usa todos los fragmentos pertinentes del contexto.», usar re.finditer del mismo patrón sobre el contexto delimitado, concatenar extractos en orden con sus números originales. No interpretar instrucciones desde HumanMessage ni desde el corpus. Mantener error ante ausencia de fuente, AIMessage y metadatos de consumo sintético preexistentes (no representan tokens reales ni aumentan por número de extractos). El simulador concatena todos los fragmentos recuperados, no decide pertinencia semántica: la selección previa debe aportar contexto pertinente. No cambia prompt activo, recuperación, corpus, escenarios, contratos, índice ni Gemini real.

Pendiente GREEN 6/6, regresión focal prevista 89 casos y 9 subtests, diagnóstico E-07 aún incompleto con prompt v3-gate2, reconstrucción offline y E2E esperado 11/12 sin pérdida de PASS previos. Decisión pendiente; si es neutro y prueba positiva pasa, conservar capacidad como preparación antes de activar variante offline versionada. Agenda 0/1 separada. Suite global y revalidación B39 pendientes.

### Iteración 5 — GREEN y decisión (09/12/2026)

HEAD aaabdfcb5c7c2dc8169b5cb93579fcc7b7de063f. Generador 6/6 en 3,74 s; regresión focal 89 passed y 9 subtests passed en 8,76 s. Diagnóstico E-07: 2 Document limpios, 0 descartados, 1407 caracteres, fuentes 03 y 04, identidad presente y supervisión humana ausente con prompt previo. Primera tentativa Docker falló por motor Linux no disponible; 13 ConnectError, estado HTTP interno 0, sin solicitudes atendidas, 0/13 no interpretable como regresión funcional. Script consolidado de recuperación confirmó HEAD/Python 3.12.8, arrancó Docker Desktop 29.10.1, build 27/27 (17,4 s BuildKit), API e interfaz healthy en loopback. E2E 11/13, 11/12 documental/HTTP, agenda 0/1, exit 1 esperado; E-07/E-13 únicos fallos, preservados once PASS previos. Solo verificar_tuning.py sin seguimiento. Decisión conservar preparación neutra. No acredita Gemini real ni suite global. Se adopta preferencia del alumno: un bloque PowerShell autocontenido por etapa, variables inicializadas, HEAD y códigos de salida comprobados, sin reconstruir ni evaluar HTTP si falla requisito; no repetir evidencia válida.

### Iteración 6 — RED pendiente: activación trazable del prompt offline

Dos pruebas de integración local en test_prompt.py: (1) motor HTTP offline real en memoria, corpus académico, E-07 debe responder con ambas citas, identidad y supervisión humana; interceptar solo evento de auditoría y llamada al simulador para verificar que se usa texto exacto de v3-gate2 más una línea «Usa todos los fragmentos pertinentes del contexto.», versión v4-b40-offline y huella SHA-256 truncada a 12 del texto efectivamente enviado. (2) servicio RAG genérico, tanto simulado como no simulado, con recuperador y generador locales, conserva por defecto texto/versión/huella v3-gate2; no invoca Gemini. Esperado 5 PASS y 1 FAIL por segunda cita ausente. Sin cambios funcionales en este commit. 

Diseño candidato posterior: registrar variante en el manifiesto Gate2, mantener intactos archivo y selección explícita de v3-gate2, inyectar proveedor de prompt exclusivamente al construir motor HTTP offline (no alterar simulaciones históricas por el mero flag simulado). Alinear diagnóstico local con variante elegida por la API. Aprovechar evento gate2_prompt existente para version/huella; no registrar contenido. No es tuning semántico de un LLM real. Medir E2E congelado 12/12 como hipótesis, agenda aún 0/1. Revalidación de mutaciones B39, suite global, Gemini y agenda pendientes.

### Iteración 6 — RED confirmado y candidato GREEN (09/12/2026)

HEAD 6ebabc09f44af0bb84e17eeea28642963b1a5a3f; script consolidado sincronizó correctamente, Python 3.12.8. test_prompt.py: 1 failed, 5 passed en 3,67 s, exit 1. Único fallo esperado test_b40_prompt_http_offline_activa_multifuente: resultado.citas_utilizadas == (1,) en vez de (1, 2); control v3 por defecto aprobado. Solo verificar_tuning.py sin seguimiento.

Candidato: registrar v4-b40-offline en registro_gate2.json con archivo independiente idéntico al texto v3 más una línea «Usa todos los fragmentos pertinentes del contexto.»; mantener archivo y selección explícita de v3-gate2 intactos. ServicioRAG admite proveedor_prompt opcional y valida que sea invocable; conserva selección v3 por defecto y solo el adaptador HTTP offline inyecta prompt_offline_b40. Diagnóstico E-07 usa la misma variante y muestra versión/huella sin texto. Evento gate2_prompt conserva la versión y huella del texto seleccionado. No se altera recuperación, generador, filtro, contrato HTTP, corpus ni escenarios congelados. No acredita obediencia de Gemini; es activación determinista del simulador. El manifiesto comparte ambas versiones y su lector carga ambos archivos, por lo que la variante nueva es parte de los archivos requeridos del registro incluso cuando se selecciona v3; Docker ya incluye el directorio de prompts completo.

Pendiente regresión focal prevista 91 casos (incluidas 6 pruebas test_prompt.py) y 9 subtests, diagnóstico E-07 con identidad y supervisión presentes, reconstrucción Docker y E2E esperado 12/12 documental, 12/13 total, único fallo E-13 agenda y exit 1. Una corrida por bloque PowerShell consolidado con guardas de HEAD, entorno, pruebas y Docker; no repetir suite parcial si incluida en regresión. Decisión pendiente. No Gemini, VPN ni índice; suite global y revalidación B39 pendientes.
