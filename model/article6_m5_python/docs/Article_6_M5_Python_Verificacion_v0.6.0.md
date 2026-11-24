# Article 6 — Verificación de M5 en Python

**Versión:** 0.6.0. **Especificación:** v0.1. **Fecha:** 27 de septiembre de 2026, America/Bogota.

## Resultado

M5 quedó implementado: exportación completa, indicadores longitudinales y de cohortes, resúmenes por corrida, ventanas de reporte y ejecución por lotes con trazabilidad. Se superaron **252 de 252 pruebas**, sin fallos ni omisiones. El módulo observa M1–M4 sin cambiar sus mecanismos.

El piloto de 80 corridas está preparado, pero no se ejecutó. Se documenta revisión técnica de correspondencia; la revisión académica de supuestos permanece pendiente. No se atribuye aprobación a los profesores ni se presenta verificación como validación empírica.

## 1. Pruebas y regresión

| Módulo | Pruebas superadas |
|---|---:|
| M1: inicialización y aleatoriedad | 53 |
| M2: actividad comercial | 47 |
| M3: entrega, experiencia y recuperación | 48 |
| M4: WOM, referidos y reputación | 50 |
| M5: observación y lotes | 54 |
| Total | 252 |

La suite tomó 6.789 segundos. La verificación que además genera el lote nativo y comprueba el horizonte tomó 14.558 segundos. Estos tiempos corresponden a esta ejecución, no a una estimación del coste de los experimentos principales.

Se verificó identidad byte a byte de 18 archivos históricos de módulos, pruebas y especificación. Cambian la identificación del paquete y la documentación de la entrega; no las ecuaciones ni la secuencia de M1–M4. Las 54 pruebas nuevas cubren cálculos ponderados, ausentes, cohortes, censura, continuidad, indicadores temporales, diseño emparejado, integridad, reanudación y reutilización.

## 2. Casos que fijan el significado de los indicadores

| Caso | Resultado esperado y comprobado |
|---|---|
| Conversión con denominadores distintos | Una compra/una oferta y una compra/nueve ofertas se agregan como 2/10 = 0,20 |
| Satisfacción por transacción | Una observación de 0,80 y tres con suma 0,60 producen media 1,40/4 = 0,35 |
| Ventanas | Flujos sumados; estados al cierre; los intervalos 1–12, 13–36 y 37–60 no se solapan |
| Ventana incompleta | Se conserva el número de meses observados y `complete=false` |
| Cohorte no observada | Ausente por censura, no cero |
| Cohorte observada e inactiva | Proporción cero, no ausente |
| Reactivación en mes 13 | Actividad a 12 meses puede ser 1 aunque continuidad de actividad y compra mensual sean 0 |
| Actividad sin compra mensual | Comprar cada tres meses puede mantener actividad continua sin compras en todos los meses |
| Ajuste verdadero | Se respetan los límites estrictos e inclusivos 0,30 y 0,60 |
| Capacidad | Reservar entrega no duplica horas gastadas al consumir la reserva |
| Recuperación omitida | No se contabiliza como recuperación fallida |
| Declive prolongado | Puede cumplir una ventana de siete meses aunque ninguna de seis cumpla todos los componentes |
| Crecimiento | Exige incremento dentro de la ventana, reputación, satisfacción observada, WOM y adquisición por referido |
| Etiquetas de perfil | Capacidades iguales bajo P1 y P8 generan idénticas trayectorias e indicadores |

Los casos controlados constan en `tests/test_m5.py`; el registro completo se conserva en `tests.log` y `verification_results.csv`. Ningún resultado se obtuvo ajustando coeficientes para favorecer un perfil.

## 3. Lote técnico y reproducción

Se ejecutó un lote nativo con 500 personas, ocho perfiles, réplica 1 y 15 meses. Conserva todas las trazas, 120 filas corrida–mes y un bloque emparejado verificado. La red, los atributos y los sorteos se exportan una vez para la réplica, con referencias desde cada corrida.

Una comprobación adicional ejecutó dos procesos independientes, cada uno con cuatro corridas pequeñas —20 personas, perfiles P1/P8, réplicas 1/2 y 15 meses—. Coincidieron byte a byte:

- 80 archivos científicos por corrida, 20 por cada una de cuatro corridas comparadas;
- 5 tablas agregadas;
- 14 archivos de entradas compartidas.

Se excluyeron de la igualdad byte a byte los registros y manifiestos que contienen fechas y duraciones. Sus huellas científicas se verificaron. La reanudación por CLI conservó intactos todos los archivos de corridas completadas.

También se simularon interrupciones controladas, alteración de archivos, cambios de configuración y bloqueos concurrentes. Las pruebas comprueban rechazo de inconsistencias, conservación de errores y reejecución exclusiva de corridas incompletas. La reutilización desde otro lote evita repetir corridas compatibles y conserva el origen.

## 4. Comprobación adicional del horizonte

La trayectoria nativa P8, réplica 1, de 60 meses se usó exclusivamente para comprobar agregación y censura. Mantiene el comportamiento observado en M4.

| Medida técnica | Valor |
|---|---:|
| Transacciones | 278 |
| Primeras compras/personas adquiridas | 52 |
| Recompras | 226 |
| Reactivaciones, incluidas dentro de recompras | 120 |
| Personas en cohortes con seguimiento observado | 43 |
| Activos al seguimiento entre esas personas | 11 |
| Personas en cohortes censuradas | 9 |
| Actividad ponderada de cohortes observadas | 0.255814 |
| Seguimientos pendientes para mes 61 | 6 |

Se verificó que las transacciones se reconcilian con el historial, las primeras compras con compradores distintos, las cohortes observadas y censuradas con el total adquirido, y las tres ventanas con las transacciones de toda la corrida. Las horas respetaron el presupuesto. La cohorte del mes 48 tiene seguimiento temporal completo; la del 49 está censurada.

En esta trayectoria no se activaron los indicadores secundarios de declive persistente ni crecimiento sostenido. Esto no prueba ausencia general de dichos comportamientos, fracaso del modelo ni superioridad o inferioridad de un perfil. Es una comprobación de una trayectoria, no un análisis inferencial.

## 5. Registro de revisión conceptual técnica

Estado: **correspondencia técnica documentada; revisión académica pendiente**. La revisión siguiente registra decisiones de observación y comprueba coherencia con la especificación, sin atribuir una evaluación humana no realizada.

| Aspecto | Decisión y alcance |
|---|---|
| Separación dinámica/medición | M5 no modifica trayectorias; se compara la huella antes y después de calcular indicadores |
| Flujos y estados | Flujos sumados; estados al cierre, incluso en ventanas parciales identificadas |
| Denominadores | Medias por transacción y por cliente–mes separadas; ausentes sin sustitución por cero |
| Cohortes | Seguimiento m+12; censura según meses ejecutados; continuidad y reactivación separadas |
| Declive | Todas las ventanas de longitud al menos seis, no exclusivamente seis; referencia de actividad en el mes anterior al inicio |
| Crecimiento | Doce cierres; actividad no decreciente y aumento neto entre el primero y último dentro de esa ventana |
| Reputación | Evaluaciones vigentes; sin sumar WOM como evaluaciones adicionales |
| Capacidad | Gasto efectivo, sin duplicar reservas ni atribuir gasto a bloqueos |
| Aleatoriedad | Entradas emparejadas por réplica; etiquetas no cambian las semillas |
| Fallos y exclusiones | Fallos técnicos registrados, no resultados nulos ni exclusiones silenciosas |
| Independencia | La réplica es la unidad experimental; clientes, meses y ventanas superpuestas no son réplicas |
| Interpretación | Coeficientes ilustrativos y unidades no monetarias; ninguna conclusión empírica automática |

Las convenciones sobre crecimiento y ventanas de declive están explicitadas en el contrato para que el equipo académico pueda confirmarlas antes del piloto. Los umbrales continúan siendo supuestos sujetos a sensibilidad.

### Correspondencia de los criterios V01–V24

| Criterios | Evidencia ejecutada |
|---|---|
| V01–V03: inicialización, emparejamiento, reproducción | Pruebas M1; lote nativo; comparación CLI independiente |
| V04: perfiles iguales | Prueba integrada `test_equal_capabilities_labels_identical_full_dynamics` |
| V05–V08: tiempo, inactividad, capacidad, demanda límite | Pruebas M2/M3 y conciliación de horas y transacciones en M5 |
| V09–V14: brecha, dominios, diagnóstico, habilidades, promesas, complejidad | Cálculos manuales y fronteras de M2/M3; clasificación y ausentes de M5 |
| V15–V16: seguimiento y recuperación | Casos M3, conservación de historia y distinción de motivos en M5 |
| V17–V21: WOM, red, reputación y secuencia | Pruebas M4 sin cambios |
| V22–V23: agregación y ausencia de actividad | Pruebas M5 de ponderación, cohortes, ventanas y crecimiento |
| V24: cierre del horizonte | Pruebas M3/M4 y reconciliación M5 a 60 meses, sin ejecutar mes 61 |

## 6. Diseños preparados, no ejecutados

| Diseño | Corridas | Réplicas |
|---|---:|---|
| Piloto, C = 0,50 | 80 | 1–10 |
| Principal, C = 0,50 | 800 | 1001–1100 |
| Complejidad, tres niveles | 2400 totales | 1001–1100 |

Se comprobó que cada configuración del principal coincide exactamente con su correspondiente nivel 0,50 dentro de complejidad. `--reuse-from` permite añadir solo las 1600 corridas faltantes después del principal. Las configuraciones del piloto y del principal usan conjuntos disjuntos de réplicas. La sensibilidad se definirá tras revisar el piloto.

## 7. Reproducción y siguiente paso

Entorno verificado: Python 3.12.14, NumPy 2.3.5, NetworkX 3.5. Dependencias fijadas en `requirements.txt`.

```bash
python verify_m5.py --output outputs/verification
python verify_m5_cli.py --output outputs/reproducibility
python run_m5.py --config config/m5_pilot.json --plan-only
```

Cada destino debe ser nuevo, salvo `--resume` explícito. El README describe instalación, ejecución y recuperación. El paquete de evidencias conserva tablas completas del lote técnico, entradas, registros de pruebas, reproducción entre procesos y métricas del horizonte.

El siguiente paso es confirmar la revisión de supuestos y ejecutar el piloto emparejado de 80 corridas. Después se evaluarán mecanismos activos, saturación, duración y consistencia de exportaciones antes del principal. No se ajustarán parámetros con el objetivo de obtener un orden particular de perfiles.
