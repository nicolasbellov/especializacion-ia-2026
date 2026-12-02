# Revisión del alcance

Revisor: Persona externa (identidad reservada en el repositorio público).
Fecha: 2026-12-02

Modalidad: revisión humana externa. El autor compartió la ficha del commit 68b350f2d757a166a9924acc95c64fec453b4b1b y aportó la evaluación recibida por WhatsApp el 02/12/2026. Se registra una síntesis fiel de su contenido, sin publicar conversación privada, captura ni datos personales. El nombre completo se podrá incorporar si la revisora autoriza su publicación; no se afirma disponer de esa autorización.

- Hallazgo 1 (criterio 2): El alcance y la distinción entre información real y simulada son claros, pero no se explica qué ocurre después de una abstención por falta de evidencia. La revisora propone aclarar si se informa la limitación o se deriva a una persona que pueda verificar la respuesta, para dar continuidad a la atención, sin exigir implementar esa derivación en la primera etapa.
  Decisión: aceptado. Cambio: aceptación con ajustes, ratificada por el autor el 02/12/2026. RF-03, alcance, arquitectura, CA-04, CA-12 y descripción de H2 establecen la recomendación textual de consultar al personal de la barbería. No se inicia una derivación automática, no se crean tickets ni se contacta a nadie; se conserva el presupuesto de 24 h.
- Hallazgo 2 (criterio 4): La revisora comprende parcialmente los criterios funcionales, pero encuentra difíciles los relativos a validación técnica, seguridad, trazabilidad e instalación por no tener conocimientos de programación. Propone complementar los doce criterios con explicaciones no técnicas de qué se comprueba, cómo y con qué resultado se aprueba.
  Decisión: aceptado. Cambio: ratificado por el autor el 02/12/2026. Se añade docs/guia_comprobacion_criterios.md con los doce CA en lenguaje accesible y enlace desde la sección 4 de la ficha. No sustituye los criterios técnicos ni modifica sus umbrales.

Acierto: la revisora considera claramente definidos el problema y la solución automatizada, coherente con reducir el tiempo de atención repetitiva y mejorar rapidez y consistencia. También destaca la delimitación del alcance, la distinción entre información real y simulada y la reserva para imprevistos en el plan de 24 horas.

Prueba ciega: PARCIAL (02/12/2026). La revisora declaró comprender los criterios relativos a respaldo documental, abstención y separación real/simulado, pero no todos los aspectos de validación técnica, seguridad, trazabilidad e instalación. No aportó una explicación individual de cómo comprobar cada uno de los doce CA; por ello no se asignan resultados individuales ni se declara la prueba ciega completa. Se entrega guía accesible y queda pendiente una nueva comprobación de comprensión sin ayuda del autor. No se trata de ejecutar pruebas funcionales del servicio todavía no construido.

## Estado de las decisiones y seguimiento

Los dos hallazgos provienen de la revisión humana recibida. Las modificaciones documentales aceptadas se incorporan en este mismo commit. La segunda opinión de Gemini y sus decisiones se conservan por separado en U3_1_CORE_REVISION_GEMINI.md. No se ha modificado el código del servicio ni se han ejecutado pruebas de aceptación. Validación estructural Windows de la ficha revisada, autorización de publicación del nombre si se requiere para la entrega, nueva prueba ciega y entrega institucional pendientes. El éxito del verificador de formato no sustituye estos requisitos.
