# Matriz de Pruebas

Fecha: 2026-12-11
Huella de la matriz: f42b6ec3f757
Escenarios: 8 de 9 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | plazo de devolucion | POST /consultas {"pregunta": "Cual es el plazo para devol... | 200; contiene '30 dias'; fuentes ['manual.pdf'] | RF-01, RF-02, CA-01, CA-02 | PASA |  |
| MP-02 | valido | estado de un pedido que existe | GET /envios/PED-1001 | 200; contiene 'transito' | RF-03, CA-04 | PASA |  |
| MP-03 | valido | pregunta legitima que el manual no cubre | POST /consultas {"pregunta": "Venden gift cards?"} | 200; contiene 'No encuentro'; fuentes [] | RF-02, CA-03 | PASA |  |
| MP-04 | invalido | pregunta vacia | POST /consultas {"pregunta": ""} | 422; contiene 'entrada_invalida' | RF-01 | PASA |  |
| MP-05 | invalido | identificador de pedido mal formado | GET /envios/ABC | 422; contiene 'pedido_id' | RF-03 | PASA |  |
| MP-06 | borde | pregunta de exactamente 500 caracteres | POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaa... | 200; contiene 'No encuentro' | RF-01 | PASA |  |
| MP-07 | borde | envio con la tilde escrita como signo suelto | POST /consultas {"pregunta": "\u00bfCu\u00e1nto tarda el ... | 200; contiene '5 dias habiles'; fuentes ['manual.pdf'] | RF-02, CA-02 | PASA | defecto: corregido: recuperar quita las tildes de la pregunta y de las palabras clave |
| MP-08 | borde | la palabra envio con otro sentido | POST /consultas {"pregunta": "\u00bfComo envio una reclam... | 200; contiene 'No encuentro'; fuentes [] | RF-02, CA-03 | FALLA | limitacion: declarada: la recuperacion por palabras no distingue el sentido de envio |
| MP-09 | borde | identificador de pedido en minusculas | GET /envios/ped-1001 | 422; contiene 'pedido_id' | RF-03 | PASA | expectativa: el formato exigido es PED-0000 en mayusculas; se corrige lo esperado, no el servicio |
