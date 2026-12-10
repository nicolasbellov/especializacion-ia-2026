# Booking Core AI — U3.4, Bloque 41, actividad Core

**Registro de la evidencia de ejecución completa**

- Repositorio: https://github.com/nicolasbellov/especializacion-ia-2026
- Rama: `feature/modulo-3-booking-core-ai`
- Commit ejecutado: `324215efcf8cb6c351afe232eda35e00510e333c`
- Commit del registro publicado: `a6aa46f7919b8cd656a2bed241514d3ed4011f15`
- Fecha del registro: 2026-12-10T02:19:00.496846+00:00 (9 de diciembre de 2026, 23:19 en Chile).
- Modo de la ejecución registrada: respaldo autorizado, sin clave Gemini; posteriormente restaurado el modo offline normal.

## Entregables

- [Registro de ejecución](registro_ejecucion.md)
- [Bitácora de ajustes](bitacora_ajustes.md)
- [Escenarios de evaluación](../escenarios.py)
- [Inventario de respaldos](respaldos.md)
- [Generador del registro](../registrar_ejecucion.py)
- [Verificador EJE](../verificar_ejecucion.py)
- [Verificador REG](../verificar_registro.py)

## Resultados observados de los verificadores

Ejecución en respaldo autorizado, antes de generar el registro:

```text
PASA EJE-1 -> 15 escenarios en 7 categorías
PASA EJE-2 -> 11 filas, 6 mejoras comparables conservadas
PASA EJE-3 -> API e interfaz responden en /salud; API sin clave
PASA EJE-4 -> 15 de 15; fallan []
PASA EJE-5 -> dos corridas iguales; 15 de 15 como en la bitácora
Duración corrida 1: 5.373 s; corrida 2: 0.479 s
5 de 5 comprobaciones cumplidas
```

Verificación documental posterior al commit de evidencia:

```text
PASA REG-1 -> zona automática y tres secciones manuales
PASA REG-2 -> las tres secciones están escritas
PASA REG-3 -> 324215efcf8c sigue siendo el código actual (cambios docs permitidos)
PASA REG-4 -> 15 de 15; 584 pruebas pasan, 92 subtests, 3 omitidas deliberadamente
PASA REG-5 -> componentes de respaldo declarados; inventario presente
PASA REG-6 -> sin coincidencias de secretos; .env no versionado
6 de 6 comprobaciones cumplidas
```

## Evidencia complementaria

Suite global aislada: 584 pruebas aprobadas y 92 subtests, sin fallos ni errores, tres contratos reales omitidos deliberadamente. Contrapruebas del registro: seis defectos detectados y original intacto. CA-12 adicional aprobado. Restauración del modo normal: EJE 5/5, corridas de 1,912 y 0,164 segundos. El registro identifica las imágenes y las huellas de los archivos desplegados cotejados con el commit.

## Reproducción

Desde la raíz del repositorio, usando el entorno Python y Docker descrito en el registro y las dependencias del proyecto. Para reproducir la ejecución de respaldo, usar la composición académica con clave vacía y permiso explícito en desarrollo; en PowerShell:

```powershell
$dc = @('compose', '--env-file', 'practicas/u3_4/b40_offline.env', '-f', 'compose.yaml', '-f', 'compose.b40-offline.yaml')
$dcr = $dc + @('-f', 'compose.b41-respaldo.yaml')
$previo = $env:PERMITIR_RESPALDO
try {
    $env:PERMITIR_RESPALDO = '1'
    docker @dcr up -d --build --wait --wait-timeout 120
    if ($LASTEXITCODE -ne 0) { throw 'Composición no disponible' }
    python verificar_ejecucion.py --respaldo
    if ($LASTEXITCODE -ne 0) { throw 'EJE no aprobado' }
    python verificar_registro.py
    if ($LASTEXITCODE -ne 0) { throw 'REG no aprobado' }
} finally {
    $env:PERMITIR_RESPALDO = $previo
    docker @dc up -d --no-build --wait --wait-timeout 120
}
```

Para generar una evidencia nueva, confirmar primero el código, ejecutar `python registrar_ejecucion.py` durante el modo elegido, revisar las tres secciones manuales sin alterar la zona automática y verificar con `python verificar_registro.py`. Las cifras anteriores son las observadas en la ejecución identificada, no resultados prometidos de una nueva ejecución.

## Límites y pendientes

No se acredita Gemini real ni búsqueda semántica vectorial por HTTP. La agenda y recuperación usan datos ficticios y reglas deterministas. Los tres contratos reales están omitidos, no aprobados. La auditoría de red Python no certifica aislamiento nativo ni desconexión física. CA-07 a CA-11 y Gate 3 permanecen pendientes. La revisión cruzada por un compañero y la entrega en Skillnest aún no están confirmadas. El verificador acredita coherencia documental, no la verdad independiente de las afirmaciones.
