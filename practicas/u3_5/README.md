# Bloque 42 / L2 — réplica aislada del asistente de soporte

Fuente: material Skillnest 25349 proporcionado como texto. El ZIP oficial no fue adjuntado. Se reconstruye solamente el comportamiento necesario para los nueve escenarios; no es el proyecto de referencia original ni Booking Core AI. Los RF/CA de matriz_modelo pertenecen al ejemplo de soporte. No se cambian las rutas, pruebas ni README principal de Booking Core AI.

La fase inicial conserva las expectativas del curso. La fase expectativa corrige MP-09 conforme al patrón obligatorio; la recuperación corregida aplica exactamente la estrategia NFD y eliminación de marcas de la lección. La réplica conserva ambos estados para reproducir RED y GREEN sin editar archivos. No se aplica esa normalización a Booking Core AI.

## Limitaciones conocidas

**La recuperación por palabras no distingue el sentido.** La pregunta «¿Cómo envío una reclamación?» devuelve el plazo de envío. MP-08 permanece FALLA y se declara como limitación en el registro de la réplica. No es un hallazgo medido sobre Booking Core AI.

Desde raíz, con las dependencias existentes, ejecutar:
- python -m pytest tests/test_matriz_modelo_b42.py -q
- python verificar_modelo_b42.py --red --escribir
- python ejecutar_matriz.py --matriz matriz_modelo

El segundo comando ejecuta memoria y, con --red, transporte real en un puerto loopback efímero de la propia réplica. Nunca detiene el servicio académico existente. El tercero debe terminar con exit 1 mientras MP-08 siga en FALLA. El verificador de laboratorio termina con exit 0 si se confirma la progresión completa. El registro docs/matriz_modelo.md debe generarse localmente y publicarse después de revisar evidencia. No se afirman resultados antes de medirlos.

Adaptaciones del ejecutor: cliente cerrado, loopback restringido, excepción de transporte separada del evaluador, comprobación de objeto JSON y Content-Type, campos exactos opcionales, salida sin cuerpos de respuestas, y escapado de tablas. La huella sigue el algoritmo oficial; textos/implementación y entorno pueden diferir del ejemplo.
