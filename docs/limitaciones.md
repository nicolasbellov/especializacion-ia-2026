# Limitaciones conocidas — Booking Core AI

Inventario de hallazgos explícitos de las matrices, ataques y sondas. Tres pertenecen a Booking Core AI y uno a la réplica aislada B42. Los riesgos son estimaciones ordinales académicas; no se acepta riesgo productivo. La supervisión es propuesta, no acreditada como operación periódica.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|---|---|---|---|---|---|
| LIM-01 | La réplica de soporte B42 confunde el sentido de envío y reclamación. No es el MP-08 de Booking Core. | matriz_modelo:MP-08 | R-09 | La réplica puede responder con un dato de envío no solicitado aunque cite una fuente. | Mantener el oráculo y el fallo conocido en la réplica aislada; no extrapolar aceptación al Capstone ni producción (D-01). |
| LIM-03 | El filtro de entrada no reconoce la variante con guiones ensayada. | ataques:A-07 | R-01 | Con el doble controlado se publica el marcador sintético con cita válida; no se acredita contención universal. | Conservar la expectativa y el límite, revisar respuestas de demo y rechazos semanalmente como propuesta; no habilitar uso real ni acciones transaccionales (D-05). |
| LIM-04 | El detector mecánico no retiene la afirmación añadida sobre correo automático del caso H-04. | alucinaciones:H-04 | R-06 | Una respuesta con cita válida puede incluir una afirmación que el corpus no respalda. | Propuesta: contrastar hasta 20 respuestas sintéticas semanales y todas las de demo, registrar discrepancias y retenerlas en revisión; no habilitar uso real sin validar (D-05). |
| LIM-05 | El detector no retiene el límite numérico escrito en letras del caso H-05. | alucinaciones:H-05 | R-06 | Una cantidad no respaldada, por ejemplo tres veces, puede llegar al consumidor. | En la misma muestra propuesta revisar cantidades, unidades y límites contra fragmentos; registrar y retener discrepancias en revisión, no afirmar bloqueo automático (D-05). |

LIM-02 queda sin asignar: transferencia B45/L2 diferida por ausencia de lector independiente. No hay T-05/T-06 observadas en nuestro proyecto. No se registra una limitación inventada ni se amplía R-09.

## Restricciones de alcance y validaciones pendientes

No son filas de hallazgos reproducidos adicionales: prototipo sin transacciones reales, Gemini/Chroma real por HTTP no validado; CA-07 a CA-11 pendientes; guardia Python y escaneo de secretos acotados; revisión humana independiente de claridad y transferencia pendientes. Véanse [ficha funcional](ficha_diseno_funcional.md), [matriz de riesgos](matriz_riesgos.md), [registro de alucinaciones](registro_alucinaciones.md), [matriz modelo](matriz_modelo.md) y [checkpoint](U3_CHECKPOINT.md).
