# Article 6 — Contrato de integración y diccionario de M3

**Versión del paquete:** 0.4.0. **Especificación científica:** v0.1, con adenda Python. **Fecha:** 26 de septiembre de 2026.

M3 implementa las secciones 6.6–6.8: entrega, errores, valor, brecha, satisfacción, seguimiento y recuperación. Los parámetros y ecuaciones de referencia se mantienen. Los nuevos 16 parámetros de implementación se guardan con valor, unidad, dominio, mecanismo y procedencia en `config/m3_baseline.json`. Los costes y los parámetros de error de servicio ya documentados en M2 se comparten, evitando dos valores distintos para promesa y entrega.

## Fronteras de los módulos

M2 conserva su comportamiento aislado y añade dos puntos de integración: un presupuesto compartido y una llamada de entrega después de cada compra aceptada. M3 consume exactamente la reserva de esa compra, registra entrega y experiencia y devuelve el control a M2 antes del siguiente contacto.

El presupuesto del mes se inicializa una sola vez. M3 registra los costes previos de seguimiento y recuperación; M2 recibe ese mismo presupuesto y comprueba que coincide con los servicios realizados. Esos costes no se descuentan otra vez. Al finalizar la fase integrada, las compras coinciden con las entregas y las reservas vigentes son cero.

La función mensual termina en `awaiting_M4`. La ejecución de diagnóstico puede avanzar manteniendo reputación, confianza y agenda fijas mediante una transición explícita. Los archivos señalan `M4_executed=false`, `month_closed=false` y `execution_mode=M3_verification_fixed_social_inputs`. M3 completa las actividades de servicio; el cierre del modelo completo requiere M4.

## Historia y satisfacción vigente

`Transaction` conserva un registro inmutable de cada compra: promesa, valor realizado, error, brecha y satisfacción inicial. `TransactionState` conserva satisfacción vigente, fecha prevista de seguimiento, resultado de seguimiento, estado de recuperación y mes de procesamiento.

Una recuperación exitosa actualiza únicamente la satisfacción vigente de la transacción y, cuando corresponde a la última compra, la del cliente. No modifica los datos iniciales de la transacción ni eventos de servicio previos. M4 deberá utilizar esta separación al actualizar evaluaciones públicas; su contabilidad de WOM histórico se verificará en ese módulo.

Una recompra usa la satisfacción vigente tras el servicio del inicio del mes. Al entregarse la nueva compra, su experiencia pasa a ser la última del cliente, manteniendo accesibles todas las transacciones anteriores. La condición activa se calcula con la ventana de tres meses ya definida en M2. Antes de una primera compra, satisfacción y experiencia permanecen ausentes.

## Oportunidades y estados de servicio

Una compra en t crea una sola oportunidad en t+1. Solo se revisan las oportunidades pendientes de ese mes, ordenadas por `priority_followup` e identificador. La probabilidad de seguimiento es 0,20+0,60V. Una oportunidad omitida o bloqueada queda resuelta como expirada y no entra en una cola posterior.

| Seguimiento | Significado |
|---|---|
| `pending` | Compra realizada; su mes de seguimiento aún no se ha procesado |
| `completed` | Seguimiento realizado y coste pagado |
| `omitted_expired` | El sorteo no activó el seguimiento; oportunidad expirada |
| `blocked_expired` | Sorteo favorable, pero tiempo insuficiente; oportunidad expirada |

| Recuperación | Significado |
|---|---|
| `not_evaluated` | Seguimiento aún pendiente |
| `not_reached_followup_omitted` | No se llegó a evaluar por seguimiento omitido |
| `not_reached_followup_blocked` | No se llegó a evaluar por seguimiento bloqueado |
| `not_eligible` | Seguimiento realizado sin problema elegible |
| `not_attempted_draw` | Problema elegible, pero el sorteo no activó el intento |
| `blocked_time` | Intento seleccionado sin capacidad suficiente |
| `failed` | Intento pagado, sin éxito |
| `succeeded` | Intento pagado, con mejora según la fórmula |

La elegibilidad usa satisfacción inicial menor de 0,40 y la condición adicional de error o brecha estrictamente mayor de 0,20. Todas las decisiones Bernoulli usan `U < p`. Un seguimiento no genera satisfacción adicional por sí solo. Los intentos de recuperación fallidos también consumen 0,50 horas. Las mejoras por recuperación se exportan separadas del valor entregado.

Las oportunidades de t=60 con vencimiento en 61 permanecen pendientes. El ejecutor rechaza un paso 61 cuando el horizonte es 60. La misma regla se aplica al detener un diagnóstico antes del horizonte: las oportunidades futuras se guardan, sin inventar su resultado.

## Diccionario de salidas

Las tablas incluyen corrida, escenario, perfil, réplica, versión y modo de ejecución. Los CSV usan UTF-8, punto decimal, `true/false` y celdas vacías para ausentes. Los identificadores de transacción son `m{mes}:c{cliente}`, únicos dentro de una corrida.

| Archivo | Unidad y campos principales |
|---|---|
| `transactions.csv` | Transacción entregada: persona, mes, ordinal, primera/recompra/reactivación, promesa, inflación, parámetros y sorteos de entrega, valor potencial y realizado, pérdida, brecha, satisfacción y experiencia iniciales, horas y enlace al evento de entrega |
| `transaction_state.csv` | Estado de cada transacción al último mes exportado: `as_of_month`, satisfacción vigente, vencimiento, estados de seguimiento/recuperación y mes procesado |
| `service_events.csv` | Oportunidad de seguimiento: transacción de origen, prioridad, probabilidades y sorteos utilizados, resultados, horas, satisfacción antes/después y variación |
| `interactions.csv` | Candidato comercial y etapa alcanzada; conserva los campos de M2 y añade el mes |
| `time_events.csv` | Movimiento de capacidad: gasto, reserva, liberación, consumo de reserva o bloqueo, con secuencia dentro del mes |
| `monthly_M3.csv` | Mes del diagnóstico: actividad comercial, entregas, compras, clientes adquiridos/activos, valor, satisfacción, servicio y tiempo; M4 pendiente |
| `customer_month.csv` | Persona al terminar M3: historia comercial, relación, satisfacción y experiencia vigentes, última transacción y seguimiento pendiente; frontera `after_M3_before_M4` |
| `pending_followups.csv` | Oportunidades futuras pendientes al detener la ejecución; transacción, persona, mes de compra y vencimiento |
| `state_after_M3.json` | Estado estructurado completo del último mes, con frontera pendiente de M4 |
| `configuration.json` | Configuración completa de M1, M2 y M3 y modo de diagnóstico |
| `manifest.json` | Versiones, semillas, modo, alcance, meses ejecutados, huellas del código/archivos y fecha |
| `initial_inputs/` | Seis archivos originales de inicialización de M1 |

`consume_reservation` suma gasto y elimina la reserva por el mismo importe; no gasta dos veces. `blocked` registra horas necesarias, sin consumirlas. En `monthly_M3.csv`, las medias de valor, brecha y satisfacción inicial usan las transacciones nuevas del mes; la satisfacción vigente usa únicamente clientes activos. Sin observaciones, la media queda ausente. Los totales de valor e incremento por recuperación son magnitudes distintas.

Los indicadores de WOM, referidos y reputación dinámica no se presentan como resultados simulados de M3. La reputación al inicio del mes se registra para demostrar la condición fija del diagnóstico.

## Pruebas aplicables

M3 completa la comprobación de compra–entrega y coste de V07, la parte de valor realizado de V08, brechas de V09 y las reglas de seguimiento y recuperación de V15–V16. Amplía V05, V06, V10, V12–V14, V21–V24 en el alcance de M1–M3. V24 comprueba pendientes del horizonte sin ejecutar meses ocultos. WOM, reputación y el cierre global de la secuencia se verificarán con M4; el piloto requiere después la integración y verificación restantes.
