# Article 6 — Contrato y diccionario de M4

**Versión de implementación:** 0.5.0. **Especificación científica:** v0.1, secciones 6.9, 6.10 y 7. **Fecha:** 26 de septiembre de 2026, America/Bogota.

## 1. Alcance

M4 incorpora WOM, referidos con consentimiento, cambios de confianza y reputación al sistema M1–M3. Conecta estas actualizaciones con las decisiones comerciales posteriores, incluida la recompra y la reactivación que M2 ya definía. No añade un sorteo independiente de recompra ni altera las fórmulas de entrega y recuperación.

La unidad temporal sigue siendo el mes. Las decisiones comerciales utilizan reputación y confianza del cierre anterior. Los seguimientos y recuperaciones del mes anterior se procesan primero; la satisfacción corregida puede afectar la compra y el WOM posteriores del mismo mes. Al terminar el servicio, M4 procesa mensajes, acumula efectos sociales y actualiza la reputación una sola vez.

M5 queda pendiente para completar los indicadores longitudinales, los resúmenes por corrida y los lotes experimentales. Las ejecuciones incluidas en esta entrega son verificaciones técnicas.

## 2. Contrato de estado y secuencia

`article6.m4.SimulationState` contiene el estado comercial y de servicio de M3 en `core`, un episodio vigente por comprador, exposiciones acumuladas por persona, el primer referido que dio acceso a cada contacto y una evaluación vigente por comprador.

| Operación | Entrada | Salida y condición |
|---|---|---|
| `initial_state(env)` | Entorno M1 validado | Mes 0, sin compras, episodios, exposiciones ni evaluaciones |
| `run_month(...)` | Estado listo para el mes siguiente y reglas M2–M4 | Un mes completo, con `month_closed=true` y `M4_executed=true` |
| `run_simulation(...)` | Entorno inicial y número de meses | Secuencia desde el mes 1; no excede el horizonte |
| `export_simulation(...)` | Meses consecutivos cerrados y configuración | Archivos auditables en una carpeta nueva |

M4 llama a M3 para ejecutar servicio y actividad comercial. El resultado intermedio conserva la frontera `awaiting_M4`; el estado final vuelve a `ready_for_month`. No se usa `hold_social_inputs_for_verification`. La información `service` dentro de un resultado M4 describe exclusivamente la fase previa al cierre social y mantiene `month_closed=false` como frontera intermedia; el resultado exterior representa el cierre efectivo.

Al cierre t, `core.customers[].in_agenda` representa la agenda que se cargará en t+1. Los nuevos referidos incluyen `agenda_effective_month=t+1`; por ello, una persona registrada al cierre no aparece retroactivamente en los contactos del mes t. En el mes 60 puede quedar un referido disponible desde 61, sin ejecutar ese mes.

## 3. Reglas de WOM

Cada compra reemplaza el episodio de su comprador: energía 1, presupuesto de tres mensajes y conjunto de destinatarios vacío. Una recompra no acumula el presupuesto anterior. La recuperación actualiza la satisfacción vigente, pero conserva la identidad y el presupuesto del episodio cuando no hay una compra nueva.

Para cada episodio se ordenan por identificador los vecinos que aún no recibieron un mensaje suyo. El sorteo `wom_target`, preasignado al emisor y al mes, elige el índice `floor(U × número de vecinos elegibles)`. Un candidato no recibe una marca de contacto cuando el sorteo de emisión falla; la marca se añade únicamente al emitir.

Con satisfacción s, energía E y confianza del vínculo w:

- Si s ≥ 0,60: mensaje positivo con probabilidad E × s × w.
- Si s < 0,40: mensaje negativo con probabilidad E × (1−s) × w.
- Si 0,40 ≤ s < 0,60: no hay emisión.

Todas las decisiones Bernoulli usan la comparación estricta U < p. Cada emisor produce como máximo un mensaje por mes. El mensaje consume una unidad de presupuesto. Al cierre, la energía se multiplica por 0,80 incluso si no hubo emisión, no existía vecino elegible o se agotó el presupuesto. Con WOM desactivado se conservan las reglas de inicio y decaimiento del episodio, pero no se generan efectos sobre receptores.

Solo los compradores poseen episodios. Recibir un mensaje no convierte la experiencia de otra persona en una experiencia propia. Los mensajes no consumen horas del emprendedor en v0.1; un episodio existente puede emitir con tiempo comercial cero.

## 4. Confianza, consentimiento y origen de acceso

Los receptores de cualquiera de los signos conocen la oferta. Cada mensaje positivo aporta +0,10w a su confianza y cada negativo aporta −0,15w. Se suman todos los incrementos del mes y después se aplica clip una sola vez. Todos los emisores operan sobre la misma instantánea previa al WOM.

Cada mensaje positivo dirigido a una persona fuera de la agenda inicial del mes evalúa consentimiento con probabilidad 0,50, mediante `referral_consent` del emisor y del mes. Si varios mensajes producen consentimiento para la misma persona, se conserva un único origen: el emisor con menor identificador. Los demás mensajes siguen contando como exposiciones y cambios de confianza, pero no crean accesos adicionales. El primer origen se conserva en meses posteriores.

Un mensaje negativo no concede acceso. La reputación no crea contactos. Las compras requieren contacto comercial desde la agenda y siguen las reglas de M2.

`acquisition_by_referral` es verdadero únicamente para una primera compra cuyo `access_source` sea `referral`. Es una clasificación del origen del acceso, sin interpretación de causalidad exclusiva. Cada transacción registra las exposiciones positivas y negativas acumuladas antes de su mes comercial; los mensajes del cierre de ese mismo mes aún no formaban parte de la información disponible al comprar.

## 5. Evaluaciones y reputación

La evaluación pública corresponde a la satisfacción vigente de la transacción más reciente de cada comprador. Una recompra reemplaza la evaluación anterior; una recuperación corrige la evaluación que sigue vigente. Las evaluaciones de clientes inactivos se conservan.

R = [10 × 0,50 + Σ(wᵢ × sᵢ)] / [10 + Σwᵢ].

En referencia, todos los pesos son 1. El parámetro de sensibilidad `negative_evaluation_weight` permite asignar otro peso a satisfacciones menores que 0,40. El valor previo de referencia se toma de `initial-reputation` de M1, igual a 0,50 en la configuración entregada. Sin evaluaciones, R conserva ese valor.

Los mensajes WOM no se añaden como evaluaciones independientes. `evaluation_changes.csv` registra cambios entre cierres: primera evaluación, reemplazo por recompra o corrección por recuperación. Cuando una recuperación es seguida de recompra en el mismo mes, el cierre registra el reemplazo; la recuperación intermedia permanece íntegra en `service_events.csv` y en el estado de su transacción. La reputación se calcula con la nueva experiencia vigente al cierre.

## 6. Parámetros M4

| Parámetro | Referencia | Función |
|---|---:|---|
| `wom_enabled` | true | Activación de mensajes y efectos sobre receptores |
| `episode_message_budget` | 3 | Máximo de mensajes por episodio |
| `energy_decay` | 0,80 | Energía conservada tras cada cierre |
| `positive_trust_increment` | 0,10 | Incremento por unidad de confianza del vínculo |
| `negative_trust_decrement` | 0,15 | Reducción por unidad de confianza del vínculo |
| `referral_consent_probability` | 0,50 | Probabilidad de consentir un referido positivo |
| `reputation_prior_weight` | 10 | Peso inicial en la reputación |
| `negative_evaluation_weight` | 1 | Peso de evaluaciones insatisfechas |

Los umbrales de satisfacción se comparten con M3. La configuración completa conserva los parámetros M1, los 38 de M2, los 16 de M3 y los ocho de M4, con fuente, dominio y justificación. Los coeficientes son supuestos de modelación sin calibración empírica.

## 7. Archivos y campos

Todas las tablas incluyen corrida, escenario, perfil, réplica, versión y modo de ejecución.

| Archivo | Unidad y contenido |
|---|---|
| `monthly.csv` | Corrida–mes; actividad comercial, servicio, WOM, reputación y tamaño de agenda |
| `transactions.csv` | Transacción; historia inicial inmutable más origen de acceso y exposiciones previas |
| `transaction_state.csv` | Transacción al último mes; satisfacción vigente y seguimiento/recuperación |
| `service_events.csv` | Oportunidad de seguimiento; intento, costes y recuperación |
| `interactions.csv` | Contacto comercial; probabilidades, etapas y bloqueos |
| `time_events.csv` | Operación de presupuesto; gasto, reserva, liberación o consumo |
| `wom_attempts.csv` | Episodio–mes; candidato, energía, presupuesto, sorteo y motivo de no emisión |
| `wom_events.csv` | Mensaje emitido; subconjunto de intentos con `emitted=true` |
| `referrals.csv` | Primer acceso por referido; evento de origen y mes efectivo |
| `trust_changes.csv` | Receptor–mes con mensajes; suma de incrementos y confianza final |
| `evaluation_changes.csv` | Cambio de evaluación entre cierres y motivo |
| `evaluations.csv` | Una evaluación por comprador al último cierre, con peso y transacción |
| `customer_month.csv` | Persona–mes; relación, confianza inicial/final, exposiciones y episodio vigente |
| `pending_followups.csv` | Seguimientos pendientes después del último mes ejecutado |
| `configuration.json` | Parámetros y versiones de componentes |
| `state_after_M4.json` | Estado final para inspección; no es una interfaz de reanudación de la CLI |
| `initial_inputs/` | Seis archivos M1: red, mercado, sorteos y datos de inicialización |
| `manifest.json` | Versiones, semillas, huellas de entradas, código y archivos; fecha y duración |

`receiver_trust_before` y `receiver_trust_after_month` son límites mensuales, no valores intermedios por mensaje. `trust_delta` es la contribución del mensaje antes de clip. `referral_winner` identifica el consentimiento que conserva el origen del acceso. Los destinatarios del episodio se exportan como una lista JSON ordenada.

`new_referrals` cuenta personas que adquieren acceso, mientras `referral_consents` cuenta mensajes positivos con consentimiento; pueden diferir. `wom_positive`, `wom_negative` y `wom_messages` cuentan emisiones. `acquisitions_by_referral` cuenta primeras compras. Las recompras no incrementan ese indicador.

`evaluated_customers` cuenta compradores distintos, incluso inactivos. `evaluation_weight_sum` expresa el denominador variable de la reputación antes de sumar el peso previo. `commercial_conversion` conserva el denominador ofertas, y `mean_current_satisfaction_active` conserva el denominador clientes activos con experiencia. La ausencia de observaciones se exporta vacía, sin convertirla en cero.

## 8. Límites de esta entrega

El programa conserva red, mercado y sorteos preasignados por réplica; no introduce formación de vínculos ni cascadas de compra dentro del mes. Mantiene una transacción máxima por persona y mes, entrega inmediata y tiempo mensual sin acumulación. El horizonte se respeta y las oportunidades posteriores permanecen pendientes.

La verificación no establece validez empírica ni confirma las hipótesis sobre perfiles. El próximo módulo debe completar indicadores de cohortes, condiciones temporales de crecimiento/declive, resúmenes por corrida, ejecución por lotes y las comprobaciones necesarias para iniciar el piloto factorial emparejado.
