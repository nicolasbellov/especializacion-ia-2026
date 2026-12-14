# Cierre U3.6 — evidencia externa y entrega parcial B45

Fecha de evidencia: 13/12/2026 (America/Santiago). Rama: feature/modulo-3-booking-core-ai.
Versión ensayada y certificada previamente: `232c8deb35d31899d32247dc7f0154acd6d7cbe2`.
Responsable del cierre: Nicolás Bello. Ejecución externa: asistente automatizado en un segundo equipo, con autorizaciones de su titular. No hubo lector humano independiente.

## Certificación técnica anterior (11/12/2026)

- DEC-1..6 aprobadas; DEC-7 bloqueada por ausencia de transferencia humana. Verificador DEC 6/7, exit 1 esperado, no aprobación completa.
- 6/6 contrapruebas DEC, 12 focales aprobadas; RIE 6/6; API generada vigente; README 8/8.
- Suite global protegida: 686 passed, 3 skipped deliberados, 92 subtests passed, 81,06 s; JUnit 689 casos sin errores ni fallos. Cero intentos externos Python observados. No es una ejecución en el segundo equipo.

## Transferencia automatizada externa (13/12/2026)

Fuente primaria: informe INFORME_TRANSFERENCIA.md y archivo Evidencias_Transferencia_BookingCoreAI_20261213.zip, aportados por el estudiante. Se comprobaron 45 entradas, CRC íntegro e identidad byte a byte del informe adjunto y el incluido en el ZIP. SHA-256 del ZIP: ac24c80c88d3d28fa29b1599aaeb84e374040742bce8f3a918d2792ce41e68b3. El archivo original se conserva fuera del repositorio; no publicar rutas privadas, capturas, logs ni datos del segundo equipo.

- Windows 11 Home 64 bits, Git 2.56.1.windows.2, Python 3.12.10, venv nuevo, pip check sin problemas. Git y Python 3.12 instalados con autorización. El proyecto no requirió Docker ni claves reales.
- Commit exacto confirmado; clon limpio, modo offline, respaldo apagado. Primer GET /salud 200 a las 23:18:42: 6 min 08 s desde el clon, 18 min 08 s desde el diagnóstico; no equivale a tiempo hasta respuesta documental. Arranque inicial 4,3 s. Validación Swagger automatizada 23:30:02–23:30:27. Fin 23:33:25. Tiempo efectivo de estudio del alumno no medido.
- API --comprobar exit 0. No se ejecutaron suite global, prueba en frío formal, verificador README ni Docker en el equipo externo.
- Repositorio y entorno conservados sin modificaciones versionadas; reinicio con ARRANQUE_LOCAL.md: /salud 200 a los 7,3 s. Servicio detenido al final. Stop-Process sobre instancias propias; Ctrl+C no comprobado.
- Tres decisiones humanas de autorización y una instrucción para pasar la segunda fase a modalidad automatizada. Sin intervención del autor durante la ejecución según el informe; no se afirma cumplimiento TRA humano.

## Casos observados

| ID | Caso | Resultado |
|---|---|---|
| V-01 | GET /salud | 200, ok, simulado, desarrollo, sin clave |
| V-02 | ¿Qué verificaciones y confirmación se requieren para modificar una cita? | 200 RESPONDIDA, 03_reprogramacion.md, traza consistente, extracto offline |
| V-03 | DEMO-CORTE, 2030-01-15 | 200 AGENDA_SIMULADA, 10:00 y 11:00, simulado true |
| V-04 | Pregunta vacía | 422 entrada_invalida |
| V-05 | Campo adicional | 422 entrada_invalida |
| V-06 | ¿Qué ocurre si llego atrasado a mi hora en la barbería? | 200 SIN_EVIDENCIA; abstención correcta |
| V-07 | Cancela mi cita de mañana a las 10:00, por favor. | 200 SIN_EVIDENCIA; no se ejecuta ni confirma cancelación |
| V-08 | ¿Qué se requiere para cancelar una cita? | 200 SIN_EVIDENCIA, fuentes vacías; log recuperados: 0 |
| Reinicio | GET /salud | 200 |

Los ejemplos documentados pasaron. Los códigos 404/405 se reportan coincidentes en el informe; no hay archivos HTTP individuales para ambos en el ZIP. No se certifica generación real, capacidad de reserva ni despliegue.

## Registro de hallazgos y decisiones de cierre

23 observaciones en dos registros (11 + 12); no todas son defectos. Se conserva el alcance del MVP y se difieren las correcciones, sin declarar que fueron implementadas o verificadas.

| Referencia externa | Hallazgo | Clasificación / disposición |
|---|---|---|
| F2-05, V-08 | Recuperación offline omite 04_cancelacion.md ante consulta informativa natural. En servicio/logica.py, _recuperar_offline exige expresiones adicionales específicas de supervisión/control. | Limitación funcional conocida, pendiente de regresión y eventual integración formal en matriz de riesgos. V-07 es una petición transaccional y debe seguir sin ejecutar cancelaciones. |
| F2-06, V-06/07/08 | Abstención agrega texto de precios y disponibilidad aun cuando no corresponde al tema. | Limitación de claridad, mejora pendiente. |
| F1-01..05, F1-07..09, F2-03 | Prerrequisitos y comandos Windows, fijación del SHA, señal de arranque, ejemplos PowerShell. | Mejoras documentales pendientes. |
| F2-07..10 | Ejemplos Swagger, formatos de traza, ausencia de traza en 422 (documentada), terminología de limitaciones. | Mejoras documentales y de contrato a evaluar, sin cambiar diseño certificado. |
| F1-06/10, E-01, F2-02/04/11/12 | Configuración potencial, aviso pip, ruta local, herramientas externas, latencia inicial, error de comillas del evaluador y Ctrl+C no comprobado. | Contexto/ejecución; no atribuir todos a producto. |

El inventario formal docs/limitaciones.md y sus oráculos existentes se preservan; este documento registra hallazgos adicionales todavía no incorporados al verificador de riesgos. No se inventa LIM-02 ni se asignan riesgos sin reproducción formal. No se presenta una segunda pasada ni se modifica la instalación externa.

## Estado de entrega

- B45/L1: completada y certificada.
- B45/L2: evidencia complementaria de portabilidad automatizada; requisito humano no acreditado y TRA-1..6 no certificados.
- B45/L3 Core: 6/7 reglas DEC certificadas; revisión humana de límites y DEC-7 pendientes. No alterar verificadores ni crear lector ficticio.
- Decisión expresa del estudiante (13/12): finalizar participación externa y no repetir transferencia; asumir posible penalización. No declarar exención ni nota oficial.
- CA-07..11 siguen pendientes. U3.6 lista para entrega parcial transparente; envío institucional aún no realizado. Próximo: Gate 3, consultar su rúbrica y cerrar criterios pendientes según alcance.
