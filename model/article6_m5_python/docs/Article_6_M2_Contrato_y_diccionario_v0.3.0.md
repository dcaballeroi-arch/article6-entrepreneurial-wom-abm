# Article 6 — Contrato de integración y diccionario de M2

**Implementación:** Python 0.3.0. **Especificación científica:** v0.1, con adenda Python. **Fecha de verificación:** 26 de septiembre de 2026 UTC.

Este documento precisa la frontera de M2 sin cambiar las ecuaciones de la especificación. M2 cubre las secciones 6.1–6.5 y la contabilidad de capacidad necesaria para integrar entrega. M1 conserva su versión 0.2.0 y sus datos iniciales.

## Entrada, salida y mes abierto

La entrada contiene el entorno inmutable de M1 y un `MonthContext`: mes, reputación y confianza del inicio del mes, agenda, intentos anteriores, historia de compras, satisfacción vigente y costes ya incurridos en la fase de servicio previa. Las compras previas requieren satisfacción conocida; un valor ausente no se transforma en cero.

El contexto debe señalar que la fase previa de servicio ha concluido. M2 comprueba que sus costes son válidos, que se refieren a compras del mes anterior y que una recuperación tiene seguimiento previo. La elegibilidad sustantiva, los sorteos, los resultados y la expiración de seguimiento se implementarán en M3. Los costes de servicio de las pruebas son entradas controladas para verificar el contrato, no seguimientos simulados por M2.

La salida representa una fase comercial completa dentro de un mes todavía abierto. Incluye decisiones de compra aceptadas y una reserva única de entrega por compra. En esta versión no hay cierre mensual, transacciones entregadas ni resultados de experiencia. La condición de la especificación «sin pedidos pendientes al cierre» deberá cumplirse al integrar M3; estas reservas no se trasladan a un mes siguiente.

M2 calcula la memoria de satisfacción y clasifica primera compra, recompra y reactivación cuando recibe un historial válido. Las pruebas con historia controlada verifican esta ecuación y clasificación. La dinámica longitudinal de recompra permanece pendiente de la integración de los módulos posteriores.

## Tiempo y orden

El presupuesto cumple `gastado + reservado + disponible = T`, con tolerancia de 1e-9 horas. Una oferta requiere `offer_hours + delivery_hours` disponibles antes de empezar. Primero se reserva entrega y se paga comunicación. Una no compra libera la reserva; una compra aceptada la mantiene. El coste de una actividad bloqueada se registra como requisito, sin sumarlo a las horas gastadas.

Las reservas conservan el identificador `m{mes}:c{cliente}`, único dentro de una corrida. Al integrarse M3, cada una deberá convertirse una sola vez en entrega dentro del mismo mes y en el orden exigido por la especificación. La función contable `TimeBudget.consume` elimina la reserva y aumenta el gasto por el mismo importe; no crea tiempo adicional.

La prioridad comercial distingue activos al cierre anterior y demás integrantes de la agenda. Usa `priority_commercial` de M1 y desempata por identificador. Una compra en t−3 sigue siendo activa al cierre de t−1 con una ventana de tres meses. La selección no usa el ajuste verdadero.

## Diccionario de archivos

Las tablas de M2 incluyen `run_id`, `scenario_id`, `profile_id`, `replication_id`, `model_version` y `month`. Los identificadores de cliente empiezan en cero. Los CSV son UTF-8, con punto decimal, booleanos `true/false` y valores ausentes vacíos.

| Archivo | Unidad de observación | Campos e interpretación |
|---|---|---|
| `interactions.csv` | Candidato de la agenda, incluida una actividad bloqueada antes del intento | Orden, grupo previo, prioridad, intentos antes/después, sorteo y probabilidad de conversación, diagnóstico, error absoluto, filtro, oferta, promesa, probabilidad y sorteo de compra, resultado y bloqueo |
| `purchase_intents.csv` | Compra aceptada en la fase comercial | Identificador de reserva, ordinal de compra, primera/recompra/reactivación, origen de acceso, estimaciones, promesa, inflación y horas de entrega reservadas; no contiene valor realizado ni satisfacción |
| `time_events.csv` | Movimiento o restricción de capacidad | Secuencia, persona, actividad, acción, horas y disponibilidad antes/después; interpretar horas según la acción |
| `delivery_reservations.csv` | Reserva de entrega vigente | Identificador, persona y horas; una por cada compra aceptada |
| `customers_after_contacts.csv` | Persona tras los contactos, antes de completar M3 | Agenda, conocimiento, confianza inicial del mes e intentos actualizados; historia de compras y satisfacción anteriores sin cierre mensual |
| `commercial_month.csv` | Fase comercial de una corrida–mes | Intentos, conversaciones, diagnósticos, rechazos, ofertas, compras aceptadas, bloqueos y desglose de horas; `month_closed=false` |
| `phase_input.json` | Contexto completo recibido por M2 | Estado anterior y costes de la fase previa de servicio |
| `configuration.json` | Configuración de la ejecución | M1 y 38 parámetros de M2 con valor, unidad, dominio, mecanismo, procedencia y justificación |
| `manifest.json` | Evidencia técnica de ejecución | Versiones, estado, semillas, huellas del código, archivos y entradas; fecha y duración |
| `initial_inputs/` | Datos iniciales M1, sin modificar su esquema | Mercado, red, agenda, sorteos, métricas y configuración de inicialización |

Las acciones de tiempo son `spend`, `reserve`, `release`, `blocked` y `consume_reservation`. Solo `spend` y `consume_reservation` suman gasto. Las reservas vigentes son reservas menos liberaciones y consumos. Un evento `blocked` registra las horas requeridas, no un gasto. `commercial_conversion` es compras aceptadas/ofertas presentadas; sin ofertas queda ausente.

Los resultados de una interacción son `no_conversation`, `refused_by_entrepreneur`, `no_purchase`, `purchase_accepted` o `blocked`. El bloqueo especifica `contact`, `diagnosis` u `offer_capacity`. Los campos de etapas no alcanzadas quedan ausentes. `attempted=false` distingue un contacto bloqueado de un intento efectivamente realizado.

## Parámetros y trazabilidad

Los 38 parámetros de M2 están documentados dentro de `config/m2_baseline.json`. Incluyen costes, coeficientes logísticos, amplitud de diagnóstico, umbrales, inflación, memoria de satisfacción, ventana de actividad y tolerancia numérica. Se conserva el esquema completo al cargar una configuración y se rechazan claves desconocidas, valores no finitos, costes negativos y dominios incompatibles.

La pérdida media esperada de servicio se deriva como `0.75 × 0.15 + 0.25 × 0.45 = 0.225`. Así, la promesa usa los parámetros de severidad definidos en 6.6 sin simular todavía una entrega. No se introducen coeficientes estimados con datos reales ni cambios orientados a favorecer un perfil.

M2 usa los sorteos de M1 para prioridad, conversación, diagnóstico de necesidad, diagnóstico de ajuste, rechazo y compra. Los sorteos de entrega, seguimiento, recuperación y WOM quedan disponibles para los módulos posteriores.

## Alcance de los criterios de aceptación

V05 se verifica para horas gastadas y comprometidas; V06, para la actividad comercial; V07, para reserva suficiente y correspondencia uno a uno entre compra aceptada y capacidad de entrega. La entrega efectiva exigida por V07 sigue pendiente de M3. V08 cubre compras con necesidad o ajuste cero, pero su condición sobre valor realizado se comprobará en M3.

V11–V13 y la parte predictiva de V14 se verifican con casos manuales y pruebas de límites. V02–V04 mantienen el emparejamiento y la reproducción de las entradas y la fase comercial. V21 cubre un intento y una compra aceptada como máximo por persona en una fase; los referidos requieren M4. No se declara verificación completa de V15–V24 ni de las trayectorias del modelo.
