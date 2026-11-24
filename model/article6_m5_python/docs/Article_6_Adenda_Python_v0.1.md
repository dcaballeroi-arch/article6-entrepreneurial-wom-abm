# Article 6 — Adenda de migración a Python

**Especificación científica:** v0.1. **Implementación:** M1 Python 0.2.0. **Fecha de verificación:** 26 de septiembre de 2026, UTC.

Esta adenda registra la decisión de migrar M1 a Python. Sustituye la elección de motor de la sección 10 de la especificación mínima v0.1: Python pasa a ser el motor de desarrollo del proyecto. La implementación NetLogo 0.1.0 se conserva como referencia histórica.

Las reglas científicas de la v0.1 permanecen vigentes: población y comunidades, probabilidades de vínculo, atributos, agenda equilibrada, perfiles K–S–V, parámetros y emparejamiento de entradas. No se incorporan ajustes para favorecer un perfil ni se modifica el alcance de M1. Las ecuaciones de los módulos pendientes continúan definidas por la especificación.

## Convenciones de implementación

- Entorno verificado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5. Las dependencias se fijan en `requirements.txt`.
- Generador nativo: PCG64 con SeedSequence. Se mantienen tres semillas independientes por réplica y ninguna depende del perfil.
- Los sorteos conductuales se indexan por cliente, mes y proceso. El orden completo figura en el README y los manifiestos. Se generan incluso cuando una acción posterior no ocurra.
- Se distinguen los modos `python_native` y `netlogo_reference_import`. El segundo carga datos históricos, comprueba sus huellas y recalcula las métricas en Python. No reproduce el generador de NetLogo.
- La igualdad de semillas entre motores no implica igualdad de realizaciones. Para nuevas corridas se usa Python; la referencia de NetLogo queda disponible para comprobar compatibilidad de datos y casos de inicialización.
- La reproducción exacta requiere conservar versiones, código, configuración, generador y orden de sorteos. Fechas y duración de ejecución quedan fuera de la comparación de datos científicos.

## Criterio de aceptación de esta migración

La migración de M1 se acepta con 53 pruebas aprobadas y tres ejecuciones de línea de comandos verificadas. Se conservaron todos los datos numéricos de la referencia de NetLogo al importarlos y exportarlos. Las métricas de esa referencia fueron recalculadas, con diferencias dentro de una tolerancia absoluta de 1e-12. Los casos deterministas de red vacía, red completa y dos comunidades completas desconectadas cumplen sus resultados analíticos.

Las comprobaciones V01–V04 se limitan a la inicialización y las entradas de M1. No se extienden por anticipado a trayectorias mensuales. M2–M5 y el piloto de 80 corridas siguen pendientes. El próximo paso es implementar y verificar M2 en Python, sin cambiar las ecuaciones de la v0.1 salvo una decisión explícita posterior.
