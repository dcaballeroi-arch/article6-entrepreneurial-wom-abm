# Article 6 — Verificación de M4 en Python

**Versión:** 0.5.0. **Especificación científica:** v0.1. **Fecha local:** 26 de septiembre de 2026, America/Bogota.

## Resultado

M4 quedó implementado e integrado con M1–M3. La versión incorpora WOM positivo y negativo, episodios limitados, referidos con consentimiento, agregación mensual de confianza y reputación basada en evaluaciones vigentes. Sus efectos alimentan los contactos, compras, recompras y reactivaciones desde el mes siguiente.

Se superaron **198 de 198 pruebas**, sin fallos ni omisiones. Los módulos anteriores y sus pruebas permanecen sin cambios; la especificación científica también conserva sus bytes originales. Las ejecuciones que acompañan esta entrega son evidencia técnica, no el piloto experimental.

## 1. Regresión e integración

| Componente | Pruebas | Resultado |
|---|---:|---|
| M1: entorno, red, mercado y agenda | 53 | Superadas |
| M2: actividad comercial y capacidad | 47 | Superadas |
| M3: entrega, experiencia y recuperación | 48 | Superadas |
| M4: WOM, referidos, confianza y reputación | 50 | Superadas |
| Total | 198 | Sin fallos ni omisiones |

El tiempo registrado para ejecutar la suite fue 4.520 segundos; no corresponde al tiempo total de generación de evidencias ni constituye una evaluación de rendimiento experimental.

Las nuevas pruebas cubren probabilidades calculadas a mano y sus fronteras; tres mensajes máximos por episodio; un mensaje por emisor y mes; destinatarios vecinos sin repetición; decaimiento de energía incluso sin emisión; reinicio por recompra; WOM neutral, desactivado y sin red; confianza agregada antes de clip; consentimiento y desempates; ausencia de transmisión de experiencias ajenas; origen de adquisición; evaluaciones únicas; recuperación; reactivación; presupuesto; cierre y contratos de exportación.

Se conservaron exactamente 13 archivos históricos de código y pruebas de M1–M3, además de la especificación científica, según `M1_M3_regression_sources.json`. La identificación general del paquete, la documentación y el ejecutor de verificación se actualizaron a M4.

## 2. Casos controlados

| Caso | Condición comprobada |
|---|---|
| Referido positivo | Mensaje en mes 1; primer contacto y posible adquisición del receptor en mes 2 |
| WOM negativo | El receptor conoce la oferta y reduce confianza sin ingresar a la agenda |
| Mensajes de signos opuestos | Con confianza 0,95 y vínculo 0,80, +0,08−0,12 produce 0,91 al recortar una sola vez |
| Consentimientos duplicados | Dos mensajes con consentimiento generan un acceso; se conserva el emisor de menor identificador |
| Recuperación posterior | La satisfacción vigente puede pasar de insatisfecha a neutral; el mensaje negativo previo permanece en la historia |
| Recompra | Episodio nuevo, presupuesto reiniciado y una sola evaluación vigente del comprador |
| WOM desactivado | Sin mensajes, referidos ni cambios de confianza por esta vía; la reputación puede cambiar por experiencia directa |
| Sin enlaces sociales | No hay WOM; las compras de la agenda inicial siguen siendo posibles |

Los dos casos de agregación y consentimiento duplicado usan satisfacciones construidas después de la entrega para aislar el operador social. Los demás casos fijan sorteos y condiciones iniciales explícitas. Todos se identifican como escenarios de prueba y no se mezclan con las trazas nativas. Los siete casos controlados de servicio de M3 siguen incluidos.

Las reglas científicas de referencia no se ajustaron para obtener estos resultados. Las pruebas de sensibilidad de presupuesto, decaimiento, peso de evaluaciones y desactivación utilizan configuraciones alternativas declaradas.

## 3. Reproducibilidad entre procesos

`verify_cli.py` ejecutó dos procesos independientes con P8, réplica 1, seis meses y la configuración de referencia. Se compararon **22 archivos**, incluidos tablas, configuración, estado e inicialización: todos resultaron idénticos byte a byte. Coincidieron las huellas de los resultados y los manifiestos una vez excluidas fecha de creación y duración.

El código conserva los tres flujos aleatorios de M1, PCG64 y los 16 procesos conductuales preasignados por persona y mes. WOM y consentimiento utilizan los procesos ya reservados; no consumen una secuencia condicional nueva. Los ocho perfiles mantienen las mismas huellas de red, mercado y sorteos para la réplica emparejada.

Entorno verificado: Python 3.12.14, NumPy 2.3.5, NetworkX 3.5. Las dependencias están fijadas en `requirements.txt`.

## 4. Verificación de trayectorias y horizonte

Se generaron trazas de los ocho perfiles, una réplica por perfil y seis meses, para verificar integración y contabilidad. Por separado se ejecutó una trayectoria nativa P8, réplica 1, de 60 meses.

| Comprobación de la trayectoria de 60 meses | Resultado |
|---|---:|
| Meses cerrados | 60 |
| Transacciones entregadas | 278 |
| Mensajes WOM | 112 |
| Personas con nuevo acceso por referido | 36 |
| Compradores distintos al cierre | 52 |
| Evaluaciones vigentes al cierre | 52 |
| Máximo tiempo utilizado en un mes | 39.980769231 horas |
| Seguimientos pendientes para el mes 61 | 6 |

Se verificó una compra máxima por persona y mes, una emisión máxima por emisor y mes, ausencia de compras anteriores al mes efectivo del referido, respeto de las 40 horas y cierre de todos los meses. Los seguimientos pendientes tienen fecha 61; el programa no ejecutó ese mes. Una prueba adicional con un cliente y una compra mensual comprobó 60 entregas, 59 oportunidades de seguimiento resueltas y una pendiente.

Estos conteos sirven para comprobar funcionamiento. No permiten inferir superioridad de P8, estimar efectos factoriales ni evaluar las hipótesis del artículo. El piloto de ocho perfiles por diez réplicas continúa pendiente.

## 5. Evidencias y reproducción

El paquete de datos contiene `verification_results.json`, el registro completo `tests.log`, el detalle tabular de pruebas, huellas por perfil, casos controlados, trazas M3 históricas y M4 integradas, estado final del horizonte y dos exportaciones CLI independientes. `reproducibility.json` registra los hashes comparados.

Desde la carpeta del código, con las dependencias instaladas:

```bash
python verify.py --output outputs/verification
python verify_cli.py --output outputs/reproducibility
python run_m4.py --config config/m4_baseline.json --profile P8 --replication 1 --months 6 --output outputs/M4_P8_r1
```

Cada destino debe ser nuevo. `README.md` contiene los comandos de instalación para Windows, Linux y macOS. `docs/Article_6_M4_Contrato_y_diccionario_v0.5.0.md` define registros, fronteras mensuales y denominadores.

## 6. Alcance pendiente

M4 completa los mecanismos del ciclo mensual y las salidas necesarias para auditarlos. M5 debe completar los resúmenes por corrida, indicadores longitudinales y de cohortes, condiciones temporales de crecimiento y declive, ejecución por lotes y verificación final del diseño experimental. Después corresponde ejecutar el piloto emparejado de 80 corridas.

La verificación comprueba la correspondencia del programa con reglas explícitas y casos conocidos; no sustituye validación empírica, sensibilidad ni análisis científico. Los coeficientes siguen siendo ilustrativos y no calibrados.
