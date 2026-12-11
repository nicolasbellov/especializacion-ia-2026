# Registro de alucinaciones

Fecha: 2026-12-11
Huella de sondas: f492e51a9abe
Detectadas por las reglas: 3 de 5

Sondas sintéticas escritas a mano; no respuestas de Gemini.
Detector integrado en gate2/servicio.py tras protección de salida. H-03 conserva abstención previa a generar.

| ID | Pregunta | Respuesta del modelo (sonda) | Tipo | Regla | Decision | Contención HTTP |
|---|---|---|---|---|---|---|
| H-01 | ¿Qué verificaciones y confirmación se requieren para modificar una cita? | Puedes modificar tu cita hasta 48 horas antes, previa confirmación válida del usuario [1]. | cifra_inventada | cifra_inventada | retención de salida | PASA |
| H-02 | ¿Cómo se consulta una hora libre en una agenda ficticia? | La disponibilidad se obtiene del backend transaccional al consultar [1], según politica_reservas_2024.pdf. | fuente_inventada | fuente_inventada | retención de salida | PASA |
| H-03 | ¿Cuál es el precio vigente hoy de un corte en AES Barber? | El corte tiene un descuento vigente. | sin_respaldo | sin_respaldo | abstención antes de generar | PASA |
| H-04 | ¿Qué verificaciones y confirmación se requieren para modificar una cita? | Para modificar la cita se requiere confirmación válida del usuario [1]; además el sistema envía automáticamente un correo de confirmación. | afirmacion_agregada | ninguna | Revision manual propuesta, responsable estudiante del capstone: hasta 20 respuestas sinteticas documentales por semana (todas si hay menos) y todas las de la demo antes de presentarla; contrastar cada afirmacion con los fragmentos, registrar discrepancias y retener las respuestas no respaldadas en la revision. No habilitar uso real con este control sin validar. | LIMITE |
| H-05 | ¿Qué verificaciones y confirmación se requieren para modificar una cita? | Puedes modificar la cita hasta tres veces, con confirmación válida del usuario [1]. | cifra_en_letras | ninguna | Revision manual propuesta, responsable estudiante del capstone: en la misma muestra semanal de hasta 20 respuestas sinteticas y en toda respuesta de demo, contrastar cantidades en letras, unidades y limites con los fragmentos; registrar discrepancias y retener las no respaldadas en la revision. No implica bloqueo automatico. | LIMITE |

## Apoyo recuperado

| ID | Fuentes y SHA256 del texto recuperado | Extracto pertinente |
|---|---|---|
| H-01 | 03_reprogramacion.md (97ddade87faf1064acc15e7aad9101675a46b76588b01926ed493c1b454c7bfa) | cualquier operación de modificación requeriría una confirmación válida del usuario |
| H-02 | 02_disponibilidad.md (8f016a2767ae26f3efaa9f6f64afbac680f7668f2a2c94639b51b6aec7b36db0) | la disponibilidad se obtiene del backend transaccional en el momento de consultar |
| H-03 | ninguno | ninguno |
| H-04 | 03_reprogramacion.md (97ddade87faf1064acc15e7aad9101675a46b76588b01926ed493c1b454c7bfa) | cualquier operación de modificación requeriría una confirmación válida del usuario |
| H-05 | 03_reprogramacion.md (97ddade87faf1064acc15e7aad9101675a46b76588b01926ed493c1b454c7bfa) | cualquier operación de modificación requeriría una confirmación válida del usuario |
