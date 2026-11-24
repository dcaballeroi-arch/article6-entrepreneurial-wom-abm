# Article 6 — Verificación de M3 en Python 0.4.0

**Resultado:** M3 implementado y verificado dentro del subsistema M1–M3. **Fecha:** 26 de septiembre de 2026. **Especificación científica:** v0.1, con adenda Python.

Pasaron **148 de 148 pruebas**, sin fallos ni omisiones: 53 de M1, 47 de M2 y 48 de M3. Dos procesos independientes de línea de comandos generaron 16 archivos idénticos byte a byte. Las ejecuciones son diagnósticos del subsistema, con reputación, confianza y agenda fijas; M4 y el piloto del modelo completo permanecen pendientes.

## Implementación y compatibilidad

Cada compra aceptada en M2 se entrega inmediatamente antes del siguiente contacto. La reserva pasa a tiempo gastado una sola vez. Se calculan valor potencial, error de servicio, severidad, pérdida, valor realizado, brecha y satisfacción inicial.

Al comenzar el mes siguiente, las oportunidades de seguimiento se ordenan por prioridad preasignada e identificador. El seguimiento pagado evalúa problemas; una recuperación elegible y activada requiere capacidad y cobra su coste tanto si funciona como si falla. Las oportunidades omitidas o bloqueadas expiran. Una recompra crea una nueva experiencia sin borrar el historial.

El código de M1 y las huellas de sus entradas permanecen idénticos. Las salidas de M2 aislado también conservan las huellas de la versión 0.3.0 en los ocho perfiles. M2 incorpora un presupuesto compartido y una llamada de entrega para integrarse con M3; sus ecuaciones y valores de referencia se mantienen. Las huellas y el contraste se guardan en `compatibility_checks.json`.

## Cobertura de pruebas

| Grupo | Cantidad | Alcance |
|---|---:|---|
| Regresión M1 | 53 | Inicialización, NetLogo de referencia, emparejamiento y reproducción |
| Regresión M2 | 47 | Reglas comerciales, presupuesto, acceso, límites y exportación |
| Cálculos de entrega y satisfacción | 14 | Resultados manuales, errores, severidad, brecha, límites y parámetros compartidos |
| Seguimiento y recuperación | 14 | Elegibilidad, tiempo, expiración, resultados diferenciados e historia preservada |
| Integración M3 | 13 | Entrega inmediata, contabilidad, perfiles, memoria comercial y horizonte |
| Contratos y exportación M3 | 7 | Estados inválidos, frontera con M4, configuración, ausentes y evidencia |
| Total | 148 | Todas aprobadas |

Se conservaron las trazas de los ocho perfiles durante tres meses de comprobación y siete casos de servicio controlados. Estas ejecuciones forman parte de la verificación; no son una muestra experimental para comparar perfiles.

## Casos manuales y de límites

Con n=0,50, f=0,60, Q=0,80, C=0,50 y K=0,30, la eficacia operativa es 0,65 y el valor potencial 0,156. Con factor de entrega igual a uno, el valor realizado es 0,156 sin error, 0,1326 con error menor y 0,0858 con error mayor. Para promesa 0,20 y carga de precio 0,40, las satisfacciones iniciales correspondientes son 0,4872, 0,45912 y 0,40296.

Los casos a=d, a>d y a<d conservaron brechas cero, positiva y negativa. Se comprobó el recorte a [0,1], que una promesa exactamente cumplida no implica satisfacción máxima y que Q=0, n=0 o f=0 fuerza valor realizado cero. S y V no modifican directamente la entrega cuando K, cliente y sorteos son iguales.

En el caso controlado de recuperación exitosa, con K=0,30, la satisfacción pasa de 0.364807424 a 0.424807424: una mejora de 0,06. Se gastan 0,3125 horas de seguimiento y 0,50 de recuperación. El caso de fallo consume las mismas horas y conserva la satisfacción. El valor entregado, la promesa, la brecha y la satisfacción inicial permanecen idénticos en ambos historiales.

Los otros casos distinguen seguimiento omitido, seguimiento bloqueado, recuperación no activada, recuperación bloqueada y ausencia de un problema elegible. Las ramas se activan mediante sorteos y estados controlados; los casos temporales extremos utilizan presupuestos definidos para la prueba. La configuración de referencia conserva sus valores originales.

Se verificó una oportunidad de seguimiento por transacción, exclusivamente en el mes siguiente; una recuperación como máximo; prioridad del servicio antes de los contactos; y uso de la satisfacción recuperada en la decisión comercial del mismo mes. Una nueva compra puede sustituir la última experiencia del cliente sin sobrescribir transacciones anteriores.

## Traza de referencia por CLI

P1, réplica 1, semillas 100001/200001/300001, dos meses del diagnóstico:

| Mes | Compras | Entregas | Seguimientos realizados | Horas gastadas | Horas disponibles | Seguimientos pendientes |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 2 | 0 | 29.25 | 10.75 | 2 |
| 2 | 4 | 4 | 2 | 30.375 | 9.625 | 4 |

Las dos compras del primer mes coinciden con M2 y ahora tienen entrega efectiva. El diagnóstico termina con seis transacciones entregadas y cuatro oportunidades pendientes para el mes 3. En esta realización no hubo problemas elegibles para recuperación; las ramas de recuperación se comprobaron mediante los casos controlados adicionales.

Las reservas al terminar M3 son cero en ambos meses. La identidad entre compras, entregas y costes se comprobó para todos los perfiles. Las cifras de esta tabla describen una comprobación técnica, no evidencia de una hipótesis del artículo.

## Horizonte, reproducción y entorno

La prueba de horizonte utilizó un cliente y sorteos controlados durante 60 meses. Produjo 60 compras entregadas, 59 oportunidades de seguimiento procesadas y una pendiente con vencimiento en 61. El mes 61 no se ejecuta y un intento de avanzar fuera del horizonte se rechaza. Esta prueba verifica la contabilidad temporal del subsistema, no una corrida del modelo completo.

Entorno: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5, en Linux. La suite tardó 3.993 segundos. Se incluyen instrucciones para Windows; no se probaron en Windows en esta ejecución.

La reproducción por CLI comparó los 16 archivos de datos, configuración, estado e inicialización. Se excluyó el manifiesto por sus campos de fecha y duración. `cli_verification.json` guarda las huellas comparadas. M3 utiliza los sorteos de M1; no introduce otro generador aleatorio. Los ocho perfiles mantienen entradas exógenas idénticas por réplica y las capacidades iguales bajo etiquetas distintas producen diagnósticos iguales.

## Alcance pendiente

M3 completa entrega, satisfacción, seguimiento y recuperación y verifica sus casos manuales y trazas. La frontera mensual queda identificada como `awaiting_M4`, con `month_closed=false`. El diagnóstico avanza explícitamente manteniendo fijas las entradas sociales.

El siguiente módulo es M4: WOM positivo y negativo, referidos con consentimiento, actualización de confianza y reputación y su integración con la recompra. Será necesario verificar esa secuencia y completar la ejecución por lotes antes del piloto de 80 corridas. Esta entrega no constituye calibración empírica ni validación de los resultados teóricos futuros.

## Evidencia entregada

El ZIP de código incluye módulos M1–M3, configuraciones, 148 pruebas, referencias históricas y documentación. El ZIP de datos incluye la traza por CLI, los registros de verificación, el contraste de compatibilidad y reproducción, las comprobaciones de ocho perfiles y los siete casos controlados de servicio. El informe JSON identifica cada prueba y las huellas del código y configuración verificados.
