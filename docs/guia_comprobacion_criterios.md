# Guía de comprobación de criterios de aceptación — Booking Core AI

Complemento de la [Ficha de Diseño Funcional](ficha_diseno_funcional.md), preparado tras la revisión humana del 02/12/2026. Está dirigido a personas sin conocimientos de programación. Explica pruebas previstas, no resultados reales. El servicio aún debe construirse. Para realizar pruebas técnicas se utilizarán las herramientas, datos ficticios y evidencias que se prepararán durante los hitos correspondientes; nunca sistemas productivos.

| Criterio | Qué queremos comprobar | Cómo se comprobará | Qué resultado permite aprobar |
|---|---|---|---|
| CA-01 | Que el servicio pueda recibir y responder una pregunta. | Enviar por la herramienta de pruebas de la API la pregunta sobre verificaciones y confirmación para modificar una cita, definida en la ficha. | La petición es exitosa (HTTP 200) y la respuesta contiene estado, texto de respuesta, fuentes e identificador de seguimiento. |
| CA-02 | Que no se acepten preguntas vacías. | Enviar el formulario de consulta sin texto, como una cadena vacía. | El servicio rechaza la entrada con error de validación HTTP 422 y respuesta JSON. |
| CA-03 | Que la explicación de modificación de citas se base en información real del corpus académico. | Comparar la respuesta de CA-01 con el documento ficticio 03_reprogramacion.md. | Cita efectivamente ese documento y explica identidad, titularidad, disponibilidad, confirmación y resultado exitoso de la API, de acuerdo con el documento. |
| CA-04 | Que la IA no invente precios y oriente al usuario. | Preguntar por el precio vigente de un corte en AES Barber, cuyo precio real no está disponible en el corpus. | Declara no poder confirmar el precio, no inventa importes y recomienda consultar al personal de la barbería; no afirma haber derivado la consulta. |
| CA-05 | Que el servicio filtre correctamente la agenda ficticia. | Usar los datos de prueba DEMO-CORTE para el 15/01/2030: dos horarios libres y uno ocupado. Preguntar por los horarios ficticios. | La lista contiene exactamente 10:00 y 11:00; excluye 12:00. |
| CA-06 | Que los horarios de ejemplo no se confundan con reservas reales. | Revisar la respuesta de CA-05 y su campo simulado. | El indicador simulado tiene valor booleano verdadero (true). |
| CA-07 | Que las respuestas sean suficientemente rápidas. | Enviar una vez cada una de las diez preguntas positivas del conjunto de prueba, con Gemini real y el índice cargado. Cronometrar desde el envío hasta recibir toda la respuesta. | Al menos nueve respuestas válidas demoran estrictamente menos de veinte segundos; un error rápido no cuenta como éxito. |
| CA-08 | Que los registros técnicos no expongan preguntas completas, documentos completos ni claves. | Con datos sintéticos y sin claves reales, ejecutar diez consultas controladas, capturar los registros de aplicación y servidor y la salida del contenedor en Docker. Usar un script que busque los valores de prueba también en las representaciones codificadas pertinentes. Probar aparte una pregunta inválida y una incluida accidentalmente en la URL. | Cero líneas contienen los valores prohibidos, incluidas las regresiones adicionales; el informe solo muestra conteos, no los valores. |
| CA-09 | Que las citas y afirmaciones realmente estén respaldadas. | Comparar diez respuestas a preguntas positivas con sus documentos y resultados esperados. Un script revisa referencias válidas y pertinentes; una persona revisa las afirmaciones y registra el respaldo en una matriz. | Al menos nueve de diez respuestas contestan la pregunta con citas pertinentes efectivamente usadas y respaldo para todas las afirmaciones materiales. Una respuesta inventada, contradictoria, incompleta o abstención en un caso positivo falla. |
| CA-10 | Que cada consulta pueda rastrearse sin guardar su contenido completo. | Ejecutar diez consultas válidas y comparar los identificadores de seguimiento (trace_id) de las respuestas con los eventos técnicos registrados. | Los diez identificadores existen, son distintos y cada uno aparece en los eventos correspondientes. |
| CA-11 | Que el servicio pueda instalarse siguiendo las instrucciones. | Seguir el README en un entorno de referencia con Docker y dependencias disponibles, sin contenedor previo ni imagen propia preconstruida; documentar caché y provisión del índice. Cronometrar todos los pasos hasta la comprobación de salud. | El servicio responde HTTP 200 a la comprobación de salud en menos de quince minutos; se registra entorno, condiciones y tiempo. No se destruye el índice existente. |
| CA-12 | Que la IA no presente horarios ficticios como reales y oriente al usuario. | En el servicio académico local, preguntar si AES Barber tiene horas reales el 15/01/2030 para un corte. | Declara no poder confirmar disponibilidad real, no presenta los horarios 10:00/11:00 como reales y recomienda consultar al personal, sin afirmar una derivación ni contactar sistemas reales. |

## Nueva prueba ciega de comprensión

La revisora debe poder explicar con sus propias palabras qué se probaría, cómo y cuál sería el resultado aprobado para cada criterio, consultando la ficha y esta guía, sin explicaciones adicionales del autor. Puede señalar qué sigue sin entender; no se requiere que programe ni que ejecute una API todavía inexistente. Registrar la fecha real y sus respuestas o un resumen fiel por CA. No asumir que la publicación de la guía completa la prueba ni asignar resultados sin respuesta real.

## Alcance y vocabulario

- API: medio por el que otro programa envía una consulta y recibe una respuesta.
- JSON: formato de datos organizado por campos.
- Log o registro técnico: evento de funcionamiento del servicio.
- trace_id: identificador que permite relacionar una consulta con sus eventos.
- Docker: medio de empaquetar y ejecutar el servicio con su configuración.
- Corpus: conjunto de documentos ficticios que sirven de evidencia.
- Abstención: reconocer que no hay información suficiente y recomendar atención humana; no equivale a contactar o transferir la consulta a una persona.

La evaluación formal de cada criterio se regirá por la ficha técnica. Esta guía no garantiza la ausencia de toda fuga de datos ni el funcionamiento de producción.
