# Article 6 — Contrato y diccionario de M5

**Implementación:** 0.6.0. **Especificación:** v0.1, secciones 8–13. **Fecha:** 27 de septiembre de 2026, America/Bogota.

## 1. Alcance

M5 observa las trayectorias generadas por M1–M4, calcula indicadores y coordina ejecución y exportación. No cambia reglas comerciales, experiencias, WOM ni sorteos. Se conservan los archivos de mecanismos anteriores. Las configuraciones y los manifiestos identifican la versión integrada 0.6.0 y las versiones históricas de sus componentes.

La correspondencia técnica con la especificación queda documentada. La revisión académica de supuestos continúa pendiente; no se atribuye a los profesores una aprobación no realizada. La verificación no constituye calibración o validación empírica.

## 2. Unidades y denominadores

| Indicador | Definición |
|---|---|
| `first_purchases` | Primeras compras; coincide con personas distintas adquiridas |
| `transactions` | Primeras compras + recompras; no equivale al número de personas |
| `reactivations` | Subconjunto de recompras de personas previamente inactivas |
| `commercial_conversion` | Compras/ofertas; ausente cuando no hay ofertas |
| `low_fit_sales` | Compras con ajuste verdadero f < 0,30 |
| `intermediate_fit_sales` | Compras con 0,30 ≤ f < 0,60 |
| `high_fit_sales` | Compras con f ≥ 0,60 |
| `value_sum` | Valor inicialmente entregado acumulado; unidades ilustrativas, no ingresos |
| `mean_realized_value` | Valor acumulado/transacciones |
| `mean_gap` | Suma de brechas firmadas/transacciones |
| `positive_gap_share` | Transacciones con e > 0/transacciones |
| `large_gap_share` | Transacciones con e > 0,20/transacciones |
| `mean_initial_satisfaction` | Satisfacción inicial sumada/transacciones, antes de recuperación |
| `mean_current_satisfaction_active` | Última satisfacción media de clientes activos al cierre |
| `mean_satisfaction_active_customer_months` | Suma de satisfacciones de clientes activos/suma de observaciones cliente–mes; distinta de la media al cierre |
| `wom_positive`, `wom_negative`, `wom_net` | Emisiones por signo; neto = positivos − negativos |
| `aware_customers` | Personas únicas que conocen la oferta al cierre; incluye contactos inicialmente informados |
| `wom_unique_recipients_cumulative` | Receptores únicos de al menos un mensaje WOM hasta el cierre |
| `communities_acquired` | Comunidades con al menos una primera compra hasta el cierre |
| `acquisitions_by_referral` | Primeras compras cuyo acceso se originó en un referido; no es una atribución causal exclusiva |
| `capacity_utilization` | Horas gastadas/horas disponibles del periodo; ausente si el denominador es cero |

El ajuste verdadero sirve para clasificar resultados, sin incorporarse al filtro comercial del emprendedor. No se promedian conversiones o satisfacciones mensuales sin ponderar sus denominadores. Una media sin observaciones se exporta vacía, nunca como cero.

Las horas se suman únicamente en eventos `spend` o `consume_reservation`. Reservar capacidad no constituye gasto adicional al entregar. Se separan contacto, diagnóstico, oferta, entrega, seguimiento y recuperación. Los eventos bloqueados se cuentan sin gasto. `recovery_failures` cuenta intentos realizados y fallidos, sin incluir oportunidades omitidas, bloqueadas o no elegibles.

## 3. Ventanas de reporte

Las ventanas de referencia son 1–12, 13–36 y 37–60. `window_summary.csv` contiene una fila por corrida y ventana. `summary.csv` conserva una fila por corrida y agrega medidas de esas ventanas bajo prefijos `w1_12_`, `w13_36_` y `w37_60_`.

- Los flujos —transacciones, WOM, horas— se suman en la ventana.
- Los estados —adquiridos, activos, alcance, reputación— se toman del último cierre observado.
- Las medias por transacción se reconstruyen con sumas y números de transacciones.
- `months_observed`, `observed_end_month` y `complete` identifican ventanas parciales.
- Una ventana no iniciada tiene valores ausentes; no equivale a observar cero ventas.

El resumen total cubre todos los meses ejecutados. Si el horizonte supera 60, las ventanas predeterminadas no se amplían silenciosamente: intervalos adicionales deben declararse en `reporting_windows`. Los nuevos parámetros son observacionales y no alteran las trayectorias.

## 4. Cohortes y continuidad

La cohorte m comprende primeras compras del mes m. Su actividad a 12 meses mide qué proporción está activa al cierre m+12. Con 60 meses observados, solo m ≤ 48 tiene seguimiento completo. La elegibilidad depende del periodo ejecutado, no solo del horizonte configurado: una corrida de 12 meses aún no observa la cohorte 1 en su mes 13.

| Campo de `cohorts.csv` | Significado |
|---|---|
| `acquisition_month`, `followup_month` | Mes de adquisición y mes de seguimiento |
| `cohort_size` | Personas distintas de la cohorte |
| `followup_observed` | Indica si el mes de seguimiento fue ejecutado |
| `status` | `observed`, `right_censored` o `empty` |
| `active_at_followup`, `activity_share` | Personas activas y proporción sobre tamaño de cohorte |
| `continuously_active_count`, `continuous_activity_share` | Personas activas en todos los cierres desde m hasta m+12, ambos inclusive, y su proporción |
| `purchased_every_month_count`, `monthly_purchase_continuity_share` | Personas con compra en cada mes desde m hasta m+12, ambos inclusive, y su proporción |

La censura conserva el resultado de seguimiento ausente. Una cohorte observada e inactiva tiene proporción cero; una cohorte vacía, proporción ausente. El estado `empty` tiene prioridad para cohortes sin personas, mientras `followup_observed` indica por separado su posibilidad temporal de observación.

La actividad al seguimiento puede ser positiva tras reactivación aunque la continuidad sea cero. También puede mantenerse actividad sin compras cada mes, por la ventana de actividad definida en M2. Ninguna medida se denomina retención empírica.

`cohort_activity_share_weighted` suma activos al seguimiento y divide por personas de cohortes observadas no vacías; no promedia porcentajes sin ponderar. `cohort_eligible_customers` y `cohort_right_censored_customers` suman las personas adquiridas.

`active_continuing_from_previous` cuenta personas activas en dos cierres consecutivos; `newly_inactive`, las que dejan de estar activas. Son flujos de transiciones, no personas únicas acumuladas en la corrida.

## 5. Indicadores secundarios

Se calculan después de simular y no controlan decisiones. `secondary_windows.csv` conserva cada ventana candidata, condiciones y resultado. Incluye conversión inicial/final para describir la trayectoria, sin agregarla como requisito.

### Declive reputacional persistente

Se examinan **todas las ventanas de al menos seis meses** que terminan en cada cierre. Deben cumplir R < 0,30 en todos sus meses, WOM negativo total mayor que positivo y menos activos al final que en el mes anterior al inicio. Para inicio en 1, la referencia es el mes 0, con cero activos.

Examinar solamente ventanas de longitud seis perdería casos que cumplen conjuntamente en un intervalo más largo. `persistent_decline` es verdadero si alguna ventana que termina en ese mes cumple. Antes del mes 6 es ausente. Los conteos de ventanas solapadas no son episodios independientes.

### Crecimiento sostenido dentro del modelo

Una ventana de doce meses debe mantener R ≥ 0,50 y satisfacción vigente entre activos ≥ 0,60 en cada mes, activos nunca decrecientes y aumento neto positivo, más WOM positivo que negativo y al menos una adquisición por referido. Una satisfacción ausente impide cumplir.

Convención explícita: la condición de actividad compara los cierres **dentro de la ventana**, desde el primero al último y sus pares consecutivos. La comparación con el mes anterior al inicio se usa solo para declive, donde la especificación la exige. Una serie constante no es crecimiento. Antes de doce meses, `sustained_growth` es ausente.

El resumen registra meses evaluables, presencia del indicador, primer cierre que cumple y número de cierres que cumplen. No cumplir no equivale automáticamente a fracaso; puede reflejar estabilidad o saturación.

## 6. Parámetros M5

| Parámetro | Referencia |
|---|---:|
| `fit_low_threshold` | 0,30 |
| `fit_high_threshold` | 0,60 |
| `large_gap_threshold` | 0,20 |
| `cohort_followup_months` | 12 |
| `decline_min_months` | 6 |
| `decline_reputation_threshold` | 0,30 |
| `growth_window_months` | 12 |
| `growth_reputation_threshold` | 0,50 |
| `growth_satisfaction_threshold` | 0,60 |

`reporting_windows` contiene intervalos ordenados sin solapamiento. Cada parámetro incluye valor, unidad, dominio, mecanismo, fuente y justificación. Se usan los estados de actividad y experiencia de M2–M4; no hay una segunda regla conductual de actividad.

## 7. Archivos

Las tablas por corrida y sus agregados incluyen corrida, escenario, perfil, réplica, versión y modo de ejecución. CSV UTF-8, punto decimal, booleanos `true/false` y ausentes vacíos.

| Archivo | Unidad y contenido |
|---|---|
| `runs.csv` | Corrida: semillas, capacidades, complejidad, versiones, huellas, propósito, inicio, cierre y duración |
| `monthly.csv` | Corrida–mes: métricas conductuales, denominadores, ajuste, horas y condiciones temporales |
| `summary.csv` | Corrida: resultado total, ventanas, cohortes e indicadores secundarios |
| `window_summary.csv` | Corrida–ventana de reporte |
| `cohorts.csv` | Corrida–mes de adquisición, incluidos meses vacíos |
| `secondary_windows.csv` | Corrida–ventana candidata y componentes |
| `transactions.csv` | Historia inmutable, origen de acceso, exposiciones y ajuste verdadero |
| `transaction_state.csv` | Estado vigente de cada transacción al último cierre |
| `interactions.csv`, `time_events.csv`, `service_events.csv` | Contactos, presupuesto y atención |
| `wom_attempts.csv`, `wom_events.csv`, `referrals.csv`, `trust_changes.csv` | Contabilidad social completa |
| `reputation_events.csv`, `evaluations.csv` | Cambios de evaluación y evaluaciones vigentes |
| `customer_month.csv` | Persona–mes; conserva `after_M4_month_closed` porque M5 solo observa |
| `pending_followups.csv` | Seguimientos posteriores al último mes ejecutado |
| `configuration.json` | Parámetros y versiones de componentes |
| `state_after_M5.json` | Estado conductual final para auditoría, sin interfaz de reanudación intra-corrida |
| `manifest.json` | Huellas, entradas, código, entorno y estado de revisión |

Las entradas compartidas se identifican por réplica + huella, con `shared_manifest.json` y referencias desde cada corrida. No se les atribuye un perfil exclusivo. Su configuración es representativa de generación; la individual es la autoridad para simular. Escenarios que cambien red, mercado o sorteos reciben entradas distintas según sus huellas.

## 8. Ejecución por lotes

`BatchConfiguration` declara escenarios, perfiles, réplicas, meses y propósito. Rechaza identificadores duplicados, perfiles desconocidos, horizontes inválidos, exportaciones sin trazas y semillas fijas que simularían independencia entre réplicas idénticas. Las ventanas de reporte deben compartir esquema dentro de un lote.

El orden es réplica → escenario → perfil. Se comprueba el emparejamiento de entradas entre perfiles de cada bloque escenario–réplica. Cambiar la etiqueta de perfil con capacidades iguales conserva la dinámica, comprobado para el modelo integrado.

Cada corrida se genera en una carpeta de intento y se publica al terminar. Los fallos se registran y detienen el lote; no se convierten en resultados cero ni se eliminan. Los intentos incompletos se conservan. Un bloqueo exclusivo evita escritores concurrentes y nunca se rompe automáticamente.

`--resume` verifica diseño, código, entorno, archivos y entradas de cada corrida terminada. Solo repite las incompletas. Rechaza resultados alterados o incompatibles sin sobreescribirlos. La reanudación es entre corridas, no desde el mes exacto de una interrupción.

`--reuse-from` copia corridas compatibles verificadas desde otro lote, conservando metadatos originales y el lote de origen. Permite reutilizar el principal en complejidad. Una corrida reutilizada no es una réplica nueva; su campo `purpose` conserva la etapa en que se generó.

## 9. Diseños y siguiente etapa

| Etapa | Réplicas | Corridas |
|---|---|---:|
| Piloto, C = 0,50 | 1–10, ocho perfiles emparejados | 80 |
| Principal, C = 0,50 | 1001–1100, ocho perfiles emparejados | 800 |
| Complejidad, C = 0,20; 0,50; 0,80 | 1001–1100, compartidas entre perfiles y complejidades | 2400 totales; 1600 adicionales al principal |

Estas etapas se validan contra sus perfiles, réplicas, complejidades y horizonte de 60 meses. Los ensayos técnicos usan `purpose=verification`. Las sensibilidades posteriores deben declarar cambios y réplicas; no se ejecuta automáticamente un producto cartesiano de parámetros.

La unidad de análisis inferencial será la réplica emparejada, conservando todos sus perfiles. M5 prepara las tablas; no calcula aún contrastes factoriales, intervalos ni conclusiones sobre superioridad. Tras la revisión de supuestos corresponde ejecutar y evaluar el piloto.
