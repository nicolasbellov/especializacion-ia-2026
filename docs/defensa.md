# Guion de la defensa técnica — Booking Core AI

Duración total: 8 minutos, más las preguntas. Se habla a 130 palabras por minuto; la demo se hace, no se lee.
Cada cifra, identificador y tecnología de este guion se comprueba con `python medir_guion.py`; los pasos de la demo, con `python ensayo_demo.py`.

## 1. Problema (1 min)

El personal de una barbería ficticia responde a mano unas 30 consultas por semana sobre servicios, horarios y políticas de reserva. Cada una cuesta cerca de 3 minutos, porque alguien revisa las políticas y la agenda, y la respuesta cambia según quién conteste. Son estimaciones académicas, no mediciones. Construí un asistente que busca responder con su fuente en menos de un minuto. Lo que más pesa del requisito no es la velocidad: es que no invente. Si las políticas no dicen algo, el asistente responde que no tiene evidencia y recomienda consultar al personal, y eso es mejor que una respuesta bonita y falsa. El alcance es pequeño a propósito: cinco documentos ficticios y una agenda sintética de solo lectura. No reserva, no cancela y no consulta datos reales.

## 2. Arquitectura (2 min)

El servicio es una API con FastAPI y dos operaciones: salud y consulta. La interfaz web corre en otro contenedor y solo habla con la API; los dos arrancan con Docker Compose, y la interfaz espera a que la API esté sana (D-06). Una pregunta atraviesa cuatro capas. El filtro de entrada retiene las órdenes hostiles conocidas. La recuperación busca en el corpus ficticio; antes, una consulta explícita de agenda se desvía a un fixture de solo lectura (D-03). La generación redacta con los fragmentos recuperados. Y la salida se comprueba: se retienen secretos e instrucciones internas, y un detector mecánico descarta cifras y fuentes que los fragmentos no respaldan (D-05). Cada borde valida su contrato con Pydantic y los errores de consulta tienen siempre la misma forma, sin repetir lo que envió el usuario (D-04). Por omisión nada depende de la red: recuperación por reglas y generación simulada. La cadena real con Gemini y Chroma existe, es opcional y todavía no está certificada por HTTP (D-01). Si se pide la cadena real y falta la clave, el servicio responde 503 en vez de contestar con otro modelo sin avisar (D-02). La referencia de la API se genera ejecutando 12 ejemplos reales, y una comprobación falla si se desactualiza (D-07). Son 8 decisiones registradas, cada una con sus alternativas y su costo. La regresión completa son 806 pruebas automáticas, que se ejecutan sobre una copia de Git con la red externa de Python bloqueada (D-08).

## 3. Riesgos y límites (2 min)

La matriz tiene 9 riesgos: ocho del servicio y uno de una réplica de laboratorio. Seis siguen en nivel alto aunque tienen mitigación, y empiezo por los tres de mayor riesgo residual. R-01, la inyección directa desde la pregunta: el filtro retiene los ataques que probé, pero una orden disfrazada con guiones lo evade (LIM-03). R-04, la inyección indirecta desde un documento: se bloquea la generación cuando un fragmento trae una firma conocida, pero solo comprobé las firmas ensayadas. R-06, la respuesta con un dato que el corpus no respalda: el detector frena cifras y fuentes ajenas, pero no una afirmación agregada a una respuesta correcta (LIM-04) ni una cantidad escrita en letras (LIM-05). Para los tres propongo una revisión humana semanal, y de todas las respuestas de la demo; es una propuesta, no una operación que ya funcione. Son 4 limitaciones declaradas; la cuarta (LIM-01) pertenece a la réplica, no a este servicio. Y hay cosas que no puedo afirmar. No medí la latencia con Gemini real (CA-07) ni hice la revisión humana de las citas (CA-09). La transferencia a otra persona no se realizó: hubo una instalación automatizada en un segundo equipo, que no la sustituye.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 La agenda ficticia
- PASO-4 Un error uniforme
- PASO-5 Un ataque rechazado
- PASO-6 Una limitación a la vista
- PASO-7 Una falla honesta sin modelo

Si un paso falla en vivo, se muestra `docs/demo_respaldo.md` y se sigue.

## 5. Cierre (1 min)

Lo que entrego funciona de punta a punta en dos contenedores, está probado y dice con claridad lo que no hace. Con una semana más cerraría primero lo que depende de personas y de la cadena real: la latencia con Gemini, la revisión humana de las citas y la transferencia a un lector independiente. Después atacaría la orden con guiones que hoy evade el filtro. Lo que no cambiaría es la decisión de que el servicio se abstenga o falle a la vista en vez de responder con algo inventado. Quedo abierto a preguntas sobre cualquier decisión: están en docs/decisiones.md, con sus alternativas y su costo.

## Diapositivas

| N | Sección | Qué muestra |
|---|---------|-------------|
| 1 | Problema | El costo de hoy: 30 consultas semanales de 3 minutos, estimadas |
| 2 | Arquitectura | Dos contenedores y las cuatro capas de una pregunta |
| 3 | Arquitectura | Las ocho decisiones y lo que cuesta cada una |
| 4 | Riesgos | Los tres riesgos de mayor residual y las limitaciones declaradas |
| 5 | Riesgos | Lo que sigue pendiente: latencia real, revisión de citas y transferencia |
| 6 | Demo | Siete pasos en la terminal y la página de respaldo |
| 7 | Cierre | Qué sigue y preguntas |
