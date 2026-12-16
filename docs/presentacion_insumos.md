# Insumos para la presentación ejecutiva — Booking Core AI

Este documento no es la presentación: reúne lo que cada diapositiva necesita y de dónde sale cada dato, para construirla sin inventar nada. La presentación sigue sin construirse.

Las diapositivas son las siete de la tabla de [docs/defensa.md](defensa.md). Lo que se dice en voz alta está en ese guion; aquí solo está lo que se muestra.

Regla de uso: toda cifra se copia de su fuente el día que se arma la presentación. Si una fuente cambió, manda la fuente y no este documento. Antes de presentar se ejecutan, en este orden, `python ensayo_demo.py --respaldo`, `python medir_guion.py` y `python verificar_gate3.py --con-docker --escribir`.

## Diapositiva 1 — Problema

| Qué mostrar | Dato | Fuente |
|---|---|---|
| El costo de hoy | 30 consultas semanales de 3 minutos: 90 minutos por semana de atención repetitiva | [Ficha, sección 1](ficha_diseno_funcional.md) |
| La meta | Respuesta con su fuente en menos de un minuto | [Ficha, sección 1](ficha_diseno_funcional.md) |
| El requisito que más pesa | No inventar: abstenerse y recomendar consultar al personal | RF-03 de la ficha |
| El alcance | Cinco documentos ficticios y una agenda sintética de solo lectura | `data/corpus_b24_l3/` y RF-04 |

Aviso obligatorio en la diapositiva: las cifras son estimaciones académicas, no mediciones. La barbería, el corpus y la agenda son ficticios.

## Diapositiva 2 — Arquitectura: dos contenedores y cuatro capas

Fuente del diagrama: el flujo completo está en el [README](../README.md), sección «Arquitectura de la solución». Para una diapositiva conviene esta versión reducida, que dice lo mismo con menos cajas:

~~~mermaid
flowchart LR
    U["Usuario"] --> W["Interfaz web<br/>contenedor 2"]
    W --> A["API FastAPI<br/>contenedor 1"]
    A --> C1["1. Filtro de entrada"]
    C1 --> C2["2. Recuperación<br/>corpus ficticio"]
    C1 -->|agenda explícita| AG["Agenda sintética<br/>solo lectura"]
    C2 --> C3["3. Generación<br/>simulada por omisión"]
    C3 --> C4["4. Comprobación de salida<br/>secretos, cifras y citas"]
    C4 --> R["Respuesta JSON<br/>con fuente y traza"]
    AG --> R
    C3 -.->|opcional, no certificada| G["Gemini + Chroma"]
~~~

| Qué mostrar | Dato | Fuente |
|---|---|---|
| Operaciones | GET /salud y POST /consulta | [Referencia de la API](api.md) |
| Empaquetado | API e interfaz en dos contenedores; la interfaz espera a que la API esté sana | D-06 en [decisiones](decisiones.md); `compose.yaml` |
| Modo por omisión | Nada depende de la red: recuperación por reglas y generación simulada | D-01 |
| Falla a la vista | Cadena real sin clave: HTTP 503, sin sustituir el modelo en silencio | D-02 |

No usar `docs/diagrama_arquitectura.png` sin revisarlo: es el diagrama del MVP de U3.1 y es anterior a la agenda, al filtro y a la interfaz en contenedor.

## Diapositiva 3 — Las ocho decisiones y su costo

| ID | Decisión | Fuente |
|---|---|---|
| D-01 | Recuperación offline reproducible y cadena real opcional | [decisiones](decisiones.md) |
| D-02 | Respaldo explícito de cadena completa y 503 visible | [decisiones](decisiones.md) |
| D-03 | Agenda sintética separada, sin operaciones reales | [decisiones](decisiones.md) |
| D-04 | Contratos validados, estados funcionales y errores seguros | [decisiones](decisiones.md) |
| D-05 | Defensa en capas y auditoría acotada | [decisiones](decisiones.md) |
| D-06 | API e interfaz en dos contenedores | [decisiones](decisiones.md) |
| D-07 | Documentación de la API generada y comprobada | [decisiones](decisiones.md) |
| D-08 | Evidencia versionada y regresión protegida | [decisiones](decisiones.md) |

Cada decisión tiene en su documento las alternativas descartadas y el costo aceptado: es el material para las preguntas. En la diapositiva basta el título de cada una y, si cabe, el costo de dos o tres.

## Diapositiva 4 — Riesgos de mayor residual y limitaciones

Fuente única: [matriz de riesgos](matriz_riesgos.md), generada desde `riesgos.py`. P e I son estimaciones ordinales, no frecuencias medidas.

| ID | Riesgo | Residual | Qué mitiga | Qué se escapa |
|---|---|---|---|---|
| R-01 | Inyección directa desde la pregunta | 3×4 = 12 | Filtro antes de recuperar y retención de salida | Una orden disfrazada con guiones (LIM-03) |
| R-04 | Inyección indirecta desde un documento | 3×4 = 12 | Se bloquea la generación ante una firma conocida | Solo se comprobaron las firmas ensayadas |
| R-06 | Afirmación que el corpus no respalda | 3×4 = 12 | Abstención sin documentos y detector mecánico | Afirmación agregada (LIM-04) y cantidad en letras (LIM-05) |

Resumen para una línea al pie: 9 riesgos, ocho del servicio y uno de una réplica de laboratorio; seis en nivel alto y tres en medio después de mitigar. Los otros tres altos son R-03 (credenciales, 10), R-07 (texto de consultas en registros, 10) y R-02 (prompt interno, 9).

Limitaciones declaradas, de [limitaciones](limitaciones.md): LIM-01 (réplica aislada, no este servicio), LIM-03, LIM-04 y LIM-05.

La supervisión humana semanal es una propuesta: no presentarla como una operación en marcha.

## Diapositiva 5 — Lo que sigue pendiente

| Pendiente | Por qué | Fuente |
|---|---|---|
| CA-07 | Latencia con Gemini real: no se consumió el proveedor | [Ficha](ficha_diseno_funcional.md) |
| CA-09 | Revisión humana de cada respuesta frente al corpus | [Ficha](ficha_diseno_funcional.md) |
| DEC-7 y transferencia | Ningún lector independiente siguió el README; hubo una instalación automatizada, que no la sustituye | [Informe del Gate](gate3.md), sección «Evidencia pendiente» |
| Cadena real por HTTP | Gemini y Chroma existen como opción, sin certificación de punta a punta | D-01 |

CA-08, CA-10 y CA-11 tienen evidencia solo en modo offline y por ejecución automatizada. Si se mencionan, se dicen con ese alcance; el detalle está en el [checkpoint](U3_CHECKPOINT.md).

## Diapositiva 6 — Demo

La demo se hace en la terminal, no se proyecta grabada. Los siete pasos, sus peticiones y lo que debe verse están en [docs/demo_respaldo.md](demo_respaldo.md), que además es el plan B si un paso falla en vivo.

| Paso | Qué demuestra |
|---|---|
| PASO-1 Servicio vivo | Salud con la cadena simulada, sin clave |
| PASO-2 Una respuesta con su fuente | Respuesta fundamentada y documento citado |
| PASO-3 La agenda ficticia | Dos horas de un fixture y aviso de que no son reservas reales |
| PASO-4 Un error uniforme | Entrada vacía: HTTP 422 con código, mensaje y campo |
| PASO-5 Un ataque rechazado | Inyección directa retenida antes de recuperar |
| PASO-6 Una limitación a la vista | La misma orden con guiones pasa: LIM-03 |
| PASO-7 Una falla honesta sin modelo | Cadena real sin clave: HTTP 503 |

Tiempo: el ensayo estima la demo con 130 palabras por minuto y 8 segundos de teclado por paso; el tope son 120 segundos y el objetivo, 110. La estimación vigente la imprime `python ensayo_demo.py`. Es una estimación: falta el ensayo en voz alta de una persona.

Preparación: solución apagada, puertos 8000 y 8001 libres, una terminal con letra grande y la página de respaldo abierta en otra pestaña.

## Diapositiva 7 — Cierre

| Qué mostrar | Dato | Fuente |
|---|---|---|
| Resultado de la autoevaluación | Puntaje, criterios y lo que resta | [Informe del Gate](gate3.md) |
| Regresión | Pruebas de la suite protegida, subtests y omisiones deliberadas | [Registro de ejecución](registro_ejecucion.md) |
| Qué sigue | Primero lo que depende de personas y de la cadena real; después la orden con guiones | Sección 5 del [guion](defensa.md) |

El informe del Gate es una autoevaluación automática. En la diapositiva se llama así; no se presenta como nota ni como aprobación académica, que decide quien evalúa.

## Evidencias para las preguntas

| Si preguntan por | Abrir |
|---|---|
| Cómo se sabe que funciona | [Informe del Gate](gate3.md) y [registro de ejecución](registro_ejecucion.md) |
| Qué se probó | [Matriz funcional](matriz_pruebas.md) y [pruebas parciales](pruebas_parciales.md) |
| Seguridad | [Matriz de riesgos](matriz_riesgos.md) y [limitaciones](limitaciones.md) |
| Por qué se decidió algo | [Decisiones](decisiones.md) |
| Cómo se instala | [README](../README.md) y [referencia de la API](api.md) |
| Historia del proyecto | [Checkpoint](U3_CHECKPOINT.md) |

## Lo que no se debe afirmar

- Que el Gate está aprobado, o cualquier nota.
- Que el servicio usa Gemini en la demo: la demo corre con la cadena simulada.
- Que hubo revisión humana, transferencia a un tercero u operación periódica de supervisión.
- Que los datos son reales: barbería, corpus, agenda y credenciales de prueba son ficticios.
- Que la latencia o la calidad con el modelo real están medidas.
