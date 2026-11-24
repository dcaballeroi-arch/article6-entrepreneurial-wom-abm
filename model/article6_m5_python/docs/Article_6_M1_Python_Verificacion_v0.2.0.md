# Article 6 — Verificación de M1 en Python 0.2.0

**Resultado:** migración de M1 verificada. **Especificación científica:** v0.1 con adenda Python. **Fecha:** 26 de septiembre de 2026, UTC.

M1 inicializa la red, los atributos del mercado, la agenda, los perfiles y los sorteos emparejados. La ejecución termina en el mes 0. No se ejecutaron dinámicas comerciales ni el piloto experimental.

## Entorno y evidencia

Entorno utilizado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5, en Linux. El README incluye comandos para Windows, cuya ejecución no se ha probado en este entorno. La implementación no requiere NetLogo ni Java.

La verificación completa contiene **53 pruebas aprobadas, cero fallos y cero omisiones**. El archivo `verification_results.json` registra cada prueba, las métricas, las huellas completas de las entradas de los ocho perfiles y las huellas SHA-256 del código verificado. Se incluyen también el CSV y el log de ejecución. La suite tardó 2.491 segundos en este entorno; esa duración no es una evaluación de rendimiento del modelo completo.

| Grupo | Pruebas | Alcance |
|---|---:|---|
| Casos de inicialización trasladados de M1 | 35 | Ocho perfiles, repetición, capacidades iguales, semillas, casos límite y rechazo de configuraciones inválidas |
| Comprobaciones transversales | 6 | Emparejamiento, reproducción, perfiles iguales, independencia de flujos, resultados analíticos y tabla de sorteos |
| Comprobaciones de migración | 12 | Importación, igualdad de valores, métricas, integridad, configuración, acceso a sorteos y protección de las entradas |
| Total | 53 | Todas aprobadas |

Los 35 casos iniciales incluyen 13 configuraciones inválidas cuyo rechazo es el resultado esperado. No representan 35 corridas mensuales.

## Contraste con NetLogo

Se usó la referencia verificada de NetLogo 6.4.0, módulo 0.1.0, réplica 1. Sus seis archivos se incluyeron sin cambios y se identificaron mediante SHA-256 en `tests/reference_netlogo/reference_manifest.json`. La fuente es el [paquete histórico de datos y evidencias](https://drive.google.com/file/d/1dPqVV_V-ooiTVYQuI5BVjHHnW5PmNfqG/view).

La importación y posterior exportación conservaron exactamente, como valores numéricos o estados:

- Los 500 registros de clientes y todos sus atributos y estados iniciales.
- Los 1.799 vínculos, extremos, comunidades y confianzas.
- Los 40 contactos de la agenda y sus fuentes de acceso.
- Los 480.000 sorteos conductuales, correspondientes a 500 clientes × 60 meses × 16 procesos.

La comprobación recorrió todos los valores, no una muestra. No se exige identidad textual de los CSV importados y reexportados, porque el formato decimal puede cambiar. Las métricas se recalcularon a partir de los datos en NetworkX, sin copiar las métricas históricas al estado del modelo; todas coincidieron dentro de 1e-12. Las métricas de los casos nativos también se contrastaron con un cálculo independiente sin NetworkX.

## Realización nativa de Python

La réplica 1 usa las semillas 100001, 200001 y 300001 con PCG64. Cambiar de generador modifica los datos sorteados aunque se mantengan los números de semilla. Las diferencias entre las siguientes columnas son esperables; la columna importada sirve para comprobar conservación de datos y cálculo de métricas.

| Métrica | Python nativo | Referencia NetLogo importada |
|---|---:|---:|
| Población | 500 | 500 |
| Comunidades | 5 | 5 |
| Contactos iniciales | 40 | 40 |
| Vínculos | 1760 | 1799 |
| Vínculos dentro de la comunidad | 1486 | 1506 |
| Vínculos entre comunidades | 274 | 293 |
| Componentes | 1 | 1 |
| Clientes aislados | 0 | 0 |
| Grado medio | 7.04 | 7.196 |
| Agrupamiento medio | 0.0419151515152 | 0.0456762015762 |
| Transitividad | 0.0431602636232 | 0.0475007761565 |
| Modularidad de comunidades asignadas | 0.644245383523 | 0.636916284478 |

No se descartaron ni repararon redes para alcanzar estos valores. Estos indicadores describen dos inicializaciones y no sustentan conclusiones sobre ventas, sostenibilidad ni superioridad de P8.

## Reproducción y emparejamiento

Las ocho configuraciones P1–P8 de una réplica comparten exactamente mercado, red, agenda y tabla de sorteos; las capacidades siguen la asignación de la especificación. Cambiar una semilla modifica solamente su flujo correspondiente. Consultar un sorteo no modifica los demás.

Se ejecutaron tres procesos independientes desde la línea de comandos: generación nativa, repetición nativa e importación de la referencia. Las dos ejecuciones nativas produjeron seis archivos idénticos byte a byte: mercado, red, agenda, sorteos, métricas y configuración. `cli_verification.json` contiene sus huellas. El manifiesto de ejecución queda excluido de esta igualdad porque incluye fecha y duración.

Los casos deterministas comprobaron red vacía (10 componentes y 10 aislados), red completa de seis clientes (15 vínculos, agrupamiento y transitividad iguales a 1) y dos triángulos desconectados (seis vínculos, dos componentes y modularidad 0,5). La modularidad de la red completa con dos grupos de tres es −0,1. También se verificaron ausencia y saturación de agenda, población de una persona, necesidad y ajuste nulos, y presupuesto inicial de tiempo cero.

## Alcance pendiente

V01–V04 se verifican para la inicialización de M1. Los casos de tiempo cero y demanda nula comprueban el estado inicial; las afirmaciones sobre actividad y compras deberán probarse cuando M2 exista. Las pruebas de inicialización y la conservación de la referencia no constituyen validación empírica ni equivalencia demostrada de futuras trayectorias entre motores.

El siguiente entregable es M2 en Python: presupuesto de tiempo, contactos, diagnóstico, filtro y compra. Debe superar las pruebas de acceso, límites, reserva de capacidad y conservación de tiempo antes de incorporar entrega, satisfacción, reputación y WOM. No se ejecuta todavía el piloto de 80 corridas.

## Entregables

- `Article_6_M1_Python_Codigo_v0.2.0.zip`: código, configuración, requisitos, README, pruebas, referencia histórica y documentación.
- `Article_6_M1_Python_Datos_y_evidencias_v0.2.0.zip`: datos nativos, evidencia de las 53 pruebas, métricas y manifiesto de la importación, y comprobación de reproducción entre procesos.
- `Article_6_M1_Python_Configuracion_v0.2.0.json`: configuración base para nuevas ejecuciones.
- `Article_6_Adenda_Python_v0.1.md`: cambio de motor documentado, sin cambios científicos en la especificación.
