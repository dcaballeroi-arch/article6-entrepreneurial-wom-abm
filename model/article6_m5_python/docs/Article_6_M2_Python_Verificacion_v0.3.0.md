# Article 6 — Verificación de M2 en Python 0.3.0

**Resultado:** M2 implementado y verificado en su alcance comercial. **Fecha:** 26 de septiembre de 2026 UTC. **Especificación:** v0.1 y adenda de migración a Python.

Pasaron **100 de 100 pruebas**, sin fallos ni omisiones: 53 de regresión de M1 y 47 nuevas de M2. El archivo `article6/m1.py` permanece idéntico al de la versión Python 0.2.0; también coinciden sus huellas de mercado, red, agenda y sorteos.

## Qué se implementó

M2 procesa únicamente personas de la agenda, ordenadas por relación activa previa, prioridad preasignada e identificador. Comprueba tiempo antes de cada actividad, calcula conversación con fatiga previa, realiza diagnóstico, aplica el filtro sobre estimaciones y formula mensaje y promesa. La compra utiliza la necesidad del cliente, la información percibida y, si existe, la satisfacción anterior.

Cada oferta requiere capacidad simultánea para comunicación y entrega. La reserva se libera si no hay compra y se conserva si la compra se acepta. Las actividades bloqueadas no gastan tiempo y se continúa con la siguiente persona elegible.

El módulo distingue compras aceptadas de transacciones cuya entrega y experiencia ya se han completado. M2 termina con el mes abierto; M3 consumirá las reservas y completará esas transacciones dentro del mismo mes antes del cierre. No se asignaron valores o satisfacciones ficticios ni se ejecutó el piloto.

## Pruebas y resultados

| Grupo | Cantidad | Comprobaciones principales |
|---|---:|---|
| Regresión M1 | 53 | Inicialización, referencia de NetLogo, emparejamiento y reproducción |
| Ecuaciones M2 | 13 | Cálculos manuales de conversación, diagnóstico, promesa y compra; monotonicidad y límites |
| Capacidad y acceso | 17 | Tiempo cero e insuficiente, reserva y liberación, continuación tras bloqueo, agenda y demanda nula |
| Estado e integración | 14 | Prioridades, historia válida, recompra y reactivación controladas, costes previos, emparejamiento e inmutabilidad de M1 |
| Configuración y exportación | 3 | Dominios, metadatos, ausentes, trazabilidad y rechazo de sobrescritura |
| Total | 100 | Todas aprobadas |

Ejemplos comprobados:

- Con S=0,30, contacto cuesta 0,3125 horas. Con 2,0625 horas, una persona con conversación y compra controladas puede completar contacto, diagnóstico y oferta, reservando una hora de entrega. Con 1e-10 horas menos, la oferta queda bloqueada.
- Una no compra libera la reserva: con 3,125 horas se puede presentar una segunda oferta y reservar su entrega si se acepta. Una oferta bloqueada no detiene la revisión del siguiente contacto.
- Con K=0,30, n=0,40, f=0,60 y sorteos diagnósticos 0,75 y 0,10, las estimaciones son 0,5475 y 0,364. El error disminuye al aumentar K para el mismo sorteo, incluso con recorte a [0,1].
- Para K=S=V=0,30, estimaciones 0,40 y 0,60, Q=0,80, C=P=0,50, el valor estimado es 0,12246936, la inflación 0,03675 y la promesa 0,15921936.
- El filtro no rechaza automáticamente un ajuste verdadero bajo si el diagnóstico lo sobreestima. En cambio, n=0 o f=0 fuerza probabilidad de compra cero según el límite explícito de la especificación.
- V=1, P=0 o η=0 elimina la inflación deliberada. Una promesa recortada conserva por separado la inflación calculada y su aumento efectivo.
- Una reserva consumida no puede consumirse dos veces. Esta prueba es contable; no sustituye la verificación de entrega y satisfacción de M3.

## Traza de referencia: P1, réplica 1, fase comercial del mes 1

| Indicador | Valor |
|---|---:|
| Clientes de la agenda e intentos realizados | 40 |
| Conversaciones y diagnósticos | 21 |
| Rechazos del emprendedor | 4 |
| Ofertas presentadas | 17 |
| Compras aceptadas | 2 |
| Horas gastadas en contacto, diagnóstico y oferta | 27.25 |
| Horas reservadas para entrega | 2.0 |
| Horas disponibles | 10.75 |
| Presupuesto total | 40.0 |

La contabilidad es 27,25 + 2 + 10,75 = 40 horas. Las dos compras aceptadas corresponden a los clientes 451 y 419 y tienen reservas distintas de una hora. Se revisaron sus trazas de contacto, diagnóstico, reserva y oferta. No se reporta todavía entrega efectiva, valor realizado ni satisfacción de estas compras.

Estas cifras son una comprobación técnica de una sola réplica. No permiten comparar perfiles ni respaldar hipótesis del artículo. Los ocho perfiles se ejecutaron como comprobación del módulo y sus trazas están identificadas como evidencia de verificación.

## Reproducción y entorno

Entorno utilizado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5, en Linux. El README incluye comandos de Windows; no se ejecutaron en Windows durante esta verificación. La suite tomó 2.829 segundos en este entorno, sin que ello constituya una evaluación del rendimiento del modelo completo.

Dos procesos independientes de `run_m2.py` produjeron **14 archivos idénticos byte a byte**, incluyendo tablas, configuración, contexto y entradas de M1. Solo se excluyó `manifest.json` por sus campos de fecha y duración. `cli_verification.json` conserva las huellas comparadas.

Las ocho configuraciones de perfil mantienen iguales las cuatro huellas de entradas exógenas. Cuando K, S y V se igualan bajo etiquetas distintas, la fase comercial completa coincide. M2 no consulta un nuevo generador aleatorio; cambiar una rama no desplaza los sorteos de otras personas. Los datos de entrada de M1 y el contexto recibido permanecen sin cambios.

## Alcance pendiente y siguiente paso

M2 satisface sus pruebas de reglas comerciales, acceso, límites y reserva de capacidad. El criterio V07 del modelo completo también exige entrega efectiva; esa parte se verificará con M3. Los casos controlados con compradores anteriores no equivalen a trayectorias longitudinales completas. Seguimiento y recuperación se comprueban aquí solo como costes y estado recibidos de una fase anterior.

El siguiente paso es M3: entrega, errores de servicio, valor realizado, brecha de expectativas, satisfacción, seguimiento y recuperación. Luego se integrarán WOM, referidos, confianza y reputación y se comprobará la secuencia completa antes del piloto de 80 corridas.

## Evidencia incluida

`verification_results.json` y `.csv` identifican las 100 pruebas, resultados, versiones y huellas del código. `tests.log` conserva el registro completo; `profile_traces/` contiene las ocho comprobaciones comerciales. El paquete de datos también incluye la ejecución de referencia por CLI, sus entradas iniciales y el contraste de repetición. El paquete de código incorpora configuración, requisitos, README, pruebas y documentación para repetir el procedimiento.
