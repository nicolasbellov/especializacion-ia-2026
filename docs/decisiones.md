# Decisiones de arquitectura — Booking Core AI

Vigentes al 11/12/2026. Registro retrospectivo del diseño implementado, no acta de deliberación: las alternativas se explicitan como justificación técnica actual; no se afirma que fueron ensayadas si no hay evidencia. Se conservan [decisiones históricas](DECISIONES_TECNICAS.md) y [ADR Gate 1](decision-arquitectura.md). Los identificadores D-nn no se reutilizan.

## D-01 Cadena documental offline reproducible y real opt-in

- **Estado:** vigente
- **Contexto:** El laboratorio necesita respuestas repetibles sin credenciales, pero Gate 2 conserva una cadena semántica académica.
- **Decisión:** En offline se usa el recuperador léxico acotado y generador de extractos; en real explícito se usa Gemini y el índice académico persistido. El corpus es ficticio.
- **Alternativas descartadas:** Obligar a ejecutar Gemini en toda prueba haría depender la regresión de cuota, red e índice. Sustituir toda la arquitectura por una búsqueda léxica eliminaría la capacidad semántica histórica de Gate 2.
- **Costo:** El resultado offline no representa calidad semántica ni latencia de Gemini; la ambigüedad de la réplica B42 está registrada como LIM-01, no extrapolada al Capstone.

Evidencia: servicio/logica.py; docs/U2_8_GATE2_CORE_ENTREGA.md.

## D-02 Selección explícita y respaldo de cadena completa

- **Estado:** vigente
- **Contexto:** Un fallo de prerrequisitos del modo real no debe confundirse con una respuesta real.
- **Decisión:** Offline por omisión; real requiere clave presente e índice local no bloqueado. Respaldo solo ante prerrequisitos ausentes, autorizado en desarrollo; de lo contrario HTTP 503. No equivale a comprobar conectividad.
- **Alternativas descartadas:** Respaldo automático ocultaría el modo efectivo y los fallos; exigir cadena real impediría reproducir la demo sin clave. No se usa el respaldo como captura indiscriminada de excepciones del proveedor.
- **Costo:** Puede devolver 503 en vez de contestar. Hay que mantener configuraciones y pruebas separadas; la cadena real HTTP aún no está certificada.

Evidencia: servicio/respaldo.py; docs/respaldos.md; docs/api.md.

## D-03 Agenda ficticia separada y autonomía de solo lectura

- **Estado:** vigente
- **Contexto:** Una explicación documental de disponibilidad no autoriza una modificación de una reserva.
- **Decisión:** La agenda explícita se enruta antes del RAG con fixture; ante agenda real no verificable, abstenerse. No hay escritura ni integración transaccional.
- **Alternativas descartadas:** Permitir que el modelo ejecute reservas sin backend autorizado introduciría efectos irreversibles y requisitos de identidad. Usar el texto RAG como fuente de horas reales confundiría política con disponibilidad.
- **Costo:** No permite reservar, cancelar ni consultar disponibilidad comercial; la demo solo admite el fixture y los formatos implementados.

Evidencia: servicio/agenda.py; servicio/logica.py; docs/ficha_diseno_funcional.md.

## D-04 Validación de contratos y errores seguros

- **Estado:** vigente
- **Contexto:** Los clientes necesitan distinguir fallos de transporte, validación y resultado funcional sin exponer entrada sensible.
- **Decisión:** Pydantic valida pregunta y respuestas; errores 422/404/405/500 y 503 de consulta tienen códigos seguros. Salud 503 conserva su contrato particular. Los estados funcionales y trazas se documentan.
- **Alternativas descartadas:** Aceptar JSON libre trasladaría errores a capas internas; exponer excepciones crudas divulgaría datos. Usar solo HTTP 200 para señalar éxito de generación ocultaría abstenciones.
- **Costo:** Más esquemas y manejo explícito de estados; el consumidor debe interpretar HTTP, estado y modo. El 503 de salud exige tratamiento particular.

Evidencia: servicio/esquemas.py; servicio/errores.py; docs/api.md.

## D-05 Defensa en capas y auditoría acotada

- **Estado:** vigente
- **Contexto:** Una instrucción de sistema aislada no garantiza seguridad ni fundamentación.
- **Decisión:** Filtrar entrada y documentos, separar roles, validar citas, retener salidas sensibles y aplicar detector mecánico; eventos con trazas y metadatos acotados en las superficies ensayadas.
- **Alternativas descartadas:** Depender solo del prompt o de un filtro previo dejaría sin defensa la salida o la inyección indirecta. Aceptar toda cita como verdad omitiría el respaldo semántico.
- **Costo:** Persisten LIM-03, LIM-04 y LIM-05. La revisión semanal y antes de demo es propuesta, no operación acreditada. CA-08 sigue pendiente.

Evidencia: gate2/servicio.py; servicio/fundamentacion.py; docs/matriz_riesgos.md.

## D-06 API e interfaz en dos contenedores

- **Estado:** vigente
- **Contexto:** La demostración web necesita consumir el contrato sin acceder al modelo o su clave.
- **Decisión:** Compose define API e interfaz separadas, comunicación interna y puertos loopback. El override offline fija el modo y el arranque espera la salud de API.
- **Alternativas descartadas:** Una sola imagen acoplaría presentación y lógica y perdería el ejercicio de integración. Publicar directamente a Internet sin autenticación no satisface el alcance académico.
- **Costo:** Dos imágenes, un salto HTTP y potencial indisponibilidad de upstream; CA-11 de instalación limpia Docker permanece pendiente.

Evidencia: compose.yaml; compose.b40-offline.yaml; interfaz/main.py; Dockerfile.

## D-07 Referencia API generada y reproducible

- **Estado:** vigente
- **Contexto:** OpenAPI y ejemplos manuales pueden divergir de los resultados reales del servicio.
- **Decisión:** Generar docs/api.md con TestClient, cobertura de operaciones y estados declarados; normalizar solo sufijo variable de traza tras validar correlación. Comprobar desfase y conservar LF mediante regla Git.
- **Alternativas descartadas:** Solo Swagger no muestra todos los escenarios ejecutados; editar a mano crea divergencias que no se detectan automáticamente. Fijar UUID en runtime alteraría trazabilidad.
- **Costo:** Cada cambio de contrato exige ejemplos y regeneración; los casos ASGI no equivalen a HTTP real externo ni revisión humana.

Evidencia: generar_api_md.py; ejemplos_api.py; docs/cierre_b45_l1.md.

## D-08 Evidencia versionada y regresión protegida

- **Estado:** vigente
- **Contexto:** La entrega debe distinguir una ejecución observada de una afirmación documental.
- **Decisión:** Suite global desde copia Git, entorno mínimo, guardia Python, oráculos y contrapruebas; guardar SHA probado y resultados. Conservar registros históricos de Gates.
- **Alternativas descartadas:** Ejecutar contra el árbol de trabajo incluiría archivos no versionados; aceptar un PASS sin contraprueba ocultaría verificadores vacíos. Reescribir registros previos eliminaría trazabilidad.
- **Costo:** Requiere tiempo de ejecución y regeneración cuando cambia el alcance. Guardia Python no equivale a aislamiento nativo; transferencia independiente pendiente.

Evidencia: verificar_suite_global.py; docs/cierre_b44_l3.md; docs/cierre_b45_l1.md.
