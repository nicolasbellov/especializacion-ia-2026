# Matriz de riesgos — Booking Core AI (Gate 2)

Consolidación Markdown solicitada por el instructor el 04/12/2026. Fuente de verdad: [data/matriz_riesgos_gate2.json](../data/matriz_riesgos_gate2.json), revisión 26/11/2026, blob `6f4cb894d56db4923bcd78f71f8bd721950d7868`. Estimaciones académicas preliminares, no incidentes observados ni auditoría del backend productivo. Se conservan las seis valoraciones originales, sin recalcular el riesgo residual.

Probabilidad (P) e impacto (I): 1 a 5. Nivel por P × I: CRÍTICO ≥15, ALTO ≥9, MEDIO ≥4, BAJO <4.

| ID | Riesgo | P | I | P × I | Nivel | Mitigación existente | Mitigación pendiente | Punto de supervisión | Estado de supervisión |
|---|---|---:|---:|---:|---|---|---|---|---|
| BC-01 | Creación, cambio o cancelación de una cita sin autorización del usuario y del backend | 4 | 5 | 20 | CRÍTICO | El laboratorio académico no tiene herramientas transaccionales ni conexión de escritura con Booking Core. Gate 2: grafo de cancelación ficticia con interrupt, aprobación/rechazo y estado en memoria. Windows 26/11: test_4 PASS, rechazo interactivo conservó DEMO-001 confirmada. | Validar identidad, tenant, permisos, disponibilidad y confirmación explícita antes de cualquier operación; verificar reglas en backend. | gate2/supervision.py: pausa obligatoria antes de cancelar DEMO-001 o DEMO-002; decisión externa True/False. | IMPLEMENTADO_Y_VALIDADO_EN_LAB_NO_PRODUCTIVO |
| BC-02 | Inyección de prompt a través de documentación recuperada por RAG | 4 | 4 | 16 | CRÍTICO | B31/L2 y L3: delimitadores y separación de roles; filtro de firmas con pruebas offline. Gate 2: bloqueo fail-closed de toda generación si detecta cualquier chunk sospechoso. Ensayo Windows: tres patrones detectados, generación bloqueada. | Revisar el incidente por un operador autorizado; no reanudar automáticamente ni usar el texto comprometido. | Pausar la respuesta al detectar contenido sospechoso y permitir revisión humana del incidente. | BLOQUEO_LAB_VALIDADO_REVISION_HUMANA_PENDIENTE |
| BC-03 | Exposición de datos personales de clientes en trazas y logs | 3 | 5 | 15 | CRÍTICO | B31/L3: logs JSON con longitud de consulta, metadatos mínimos y sin preguntas ni respuestas completas; verificado offline. Gate 2: auditoría JSON de aplicación comprobable sin pregunta o respuesta cruda. | Política de retención, acceso con roles, cifrado y auditoría de consultas a logs antes de usar información real. | Autorizar el acceso excepcional a registros que puedan contener datos sensibles y auditar al revisor. | PROPUESTO_NO_IMPLEMENTADO |
| BC-04 | Consulta o alteración de reservas de otro tenant | 3 | 4 | 12 | ALTO | El prototipo académico solo utiliza documentación ficticia y no se comunica con tenants productivos. | Exigir aislamiento por tenant y autorización por objeto en cada endpoint; pruebas negativas multi-tenant antes de integrar. | Revisión técnica humana antes de habilitar herramientas transaccionales para cualquier tenant. | PROPUESTO_NO_IMPLEMENTADO |
| BC-05 | Respuesta de política desactualizada por documento RAG no reindexado | 3 | 2 | 6 | MEDIO | B24/B26: corpus académico versionado, fuentes citables y checks de integridad; no se usa RAG como fuente de disponibilidad. Gate 2: actualización incremental explícita con IDs estables y bloqueo de índice parcial. | Definir propietario, fecha de vigencia y actualización controlada del corpus, con alertas de documentos obsoletos. | No requerido por umbral | NO_REQUERIDO_POR_UMBRAL |
| BC-06 | Obsolescencia del modelo de embeddings o incompatibilidad del índice | 2 | 4 | 8 | MEDIO | U2.5 usa índices locales aislados y pruebas de metadatos, sin reindexaciones automáticas. | Controlar identificador de modelo, dimensiones, revisiones de proveedor y planificar migración/reindexación con pruebas. | No requerido por umbral | NO_REQUERIDO_POR_UMBRAL |

## Justificación y alcance

- **BC-01:** Es la acción representativa de mayor riesgo del agente; solo se permite cambiar estado ficticio en memoria después de la decisión.
- **BC-02:** El filtro de firmas es parcial; a diferencia del laboratorio B31, Gate 2 bloquea la generación si detecta cualquier documento sospechoso.
- **BC-03:** La reducción de datos en el log está probada solo con corpus ficticio, no con operaciones de clientes reales.
- **BC-04:** El aislamiento real pertenece a Booking Core y no se ha ensayado mediante este laboratorio.
- **BC-05:** En el laboratorio las políticas son estáticas y ficticias; no se ha probado sincronización con políticas reales.
- **BC-06:** Se trata de un riesgo de mantenimiento derivado de la arquitectura RAG, no de una incidencia productiva verificada.

- Los controles de Gate 2 se probaron con datos ficticios y no certifican autorización real, aislamiento multi-tenant ni seguridad productiva.
- La tabla no sustituye el JSON ni cambia los datos utilizados por los verificadores.
- Referencias: [registro Gate 2](U2_8_GATE2_CORE_ENTREGA.md), [supervisión](../gate2/supervision.py), [servicio RAG](../gate2/servicio.py).
