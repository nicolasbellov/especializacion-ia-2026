# Fe de erratas y verificación posterior a la publicación

Este documento se agregó a la rama `release/gate3-academico` **después** de la etiqueta `gate3-academico-1.0`. La etiqueta no se movió: sigue apuntando al commit `f4152ea`, que es la versión que muestra la película. Lo agregado después de la etiqueta es solo documentación: no cambia la aplicación, las pruebas, la rúbrica ni los verificadores.

## Errata 1 — Auditoría de publicación

| | |
|---|---|
| Dónde | [auditoria_publicacion.md](auditoria_publicacion.md), fila «Correos, RUT, teléfonos reales, nombres de comercios o de clientes». |
| Lo que decía | «Ninguno». |
| Lo correcto | Hay **un** nombre de comercio real, dentro de un identificador de código: la línea 102 de `gate3_academico/herramientas/extraer_edicion_academica.py` usa como ancla de texto el nombre de una constante del código original de Booking Core, y esa constante lleva el nombre de un comercio que utiliza la plataforma. |
| Alcance | Es solo el nombre, una vez, en una herramienta que no se ejecuta al levantar la demostración. No hay textos, fotografías, datos de contacto, reservas ni datos de clientes de ese comercio: la herramienta existe precisamente para dejar vacío el registro de sitios de comercios reales en la edición académica. Correos, RUT, teléfonos y datos de clientes: ninguno, como decía la auditoría. |
| Cuándo se detectó | El 18/12/2026, en la auditoría previa a la publicación, cuando la etiqueta ya estaba creada y la película grabada sobre ella. |
| Decisión | Nicolás Bello decidió publicar la etiqueta tal cual y declararlo aquí, en lugar de reescribir el commit certificado: corregir la línea habría cambiado el commit de la aplicación (`665c992`) que aparece en la película y en la certificación. |

La fila de la auditoría quedó corregida en la rama, con un enlace a esta errata. En la etiqueta se conserva el texto original.

## Verificación posterior a la publicación (18/12/2026)

Se repitió la certificación partiendo de GitHub, en una carpeta independiente de los entornos de desarrollo y sin credenciales.

| Comprobación | Resultado |
|---|---|
| Rama y etiqueta en GitHub, leídas sin autenticación | `release/gate3-academico` y `gate3-academico-1.0` apuntaban a `f4152ea9bd9c2c9f108dd86e18d50126c8b35bde` al publicar. Sin force-push; `main` y la rama del candidato `daa03b4`, sin cambios. |
| Clon público de la etiqueta | Mismo commit y mismo árbol (`5d247c3e148d73de9212e548bf312d5164c01791`) que el certificado localmente. Ningún archivo fuera de Git. |
| Construcción, siguiendo solo el README | `docker compose build --no-cache`: 96 s. Las imágenes base (`node`, `postgres`, `python`) ya estaban descargadas en el equipo. |
| Instalación, desde el inicio del clon | Primer servicio disponible a los 105 s; los cinco servicios sanos a los 115 s. CA-11 pide menos de 900 s. |
| `docker compose run --rm verificar` | Código 0: 3 pasos del Capstone y 9 interacciones del asistente, todo coincide. |
| `docker compose run --rm pruebas` | Código 0: 56 de interpretación y 47 de integración, 0 fallos. |
| Agenda con el asistente, en un navegador | Las 9 interacciones de la película, a mano: servicios y precios, disponibilidad, contexto conservado, elección de las 18:00 y paso al resumen de la agenda (el formulario no se envió), respuesta documental con su fuente, abstención y solicitud retenida. Al pedirle al asistente que confirmara la reserva, no lo hizo. Reservas y clientes en la base de demostración: 7 y 7, antes y después. |
| Interfaz web del Capstone, en un navegador | HTTP 200, estado RESPONDIDA y fuente `03_reprogramacion.md`. |
| Puertos | Publicados solo en `127.0.0.1`. |

Verificadores del Capstone, ejecutados en el mismo clon con un entorno nuevo de Python 3.12 creado según el [README](../../README.md) (`requirements-dev.txt`), sin modificarlos:

| Verificador | Resultado |
|---|---|
| `python medir_guion.py` | 9 de 9. |
| `python ensayo_demo.py` y `python ensayo_demo.py --comprobar` | 9 de 9; `docs/demo_respaldo.md` está al día con la demo. |
| `python verificar_gate3.py --con-docker --escribir` | Código 0: 96.8 de 100, APRUEBA; sigue siendo una autoevaluación automática. Pendientes: DEC-7, CA-07 y CA-09. NC-3 lo confirma quien evalúa. El informe que escribe se guardó fuera del repositorio y el clon volvió al estado de la etiqueta. |
| `python verificar_registros_trazas.py` | 10 de 10. |
| `python buscar_secretos.py --sin-imagen` | 4 de 4. |
| `python verificar_suite_global.py` | APROBADA: 806 pruebas, 92 subtests, 3 omisiones declaradas. |
| `python verificar_registro.py` | 6 de 6. |
| `python verificar_contrapruebas_readme.py` | 5 de 5 detectadas. |
| `python verificar_contrapruebas_api_md.py` | 3 de 3. |
| `python verificar_contrapruebas_b40.py`, con la composición offline del README levantada | 3 de 3 detectadas; original 5 de 5. Con la solución apagada el script termina con código 1, porque esa es su precondición. |
| `python verificar_contrapruebas_registro.py` | **Código 1.** Es el fallo histórico descrito en [U3_CHECKPOINT.md](../U3_CHECKPOINT.md), presente también en el candidato `daa03b4`: detecta las cuatro primeras mutaciones (REG-2, REG-4, REG-3 y REG-6) y se detiene en la precondición de la quinta, que exige un registro generado con respaldo. No se modificó el script. |

Plataforma de esta verificación: macOS en Apple Silicon con Docker Engine sobre Linux arm64. Linux nativo y Windows siguen sin probar.

Nada de lo anterior es una aprobación académica.
