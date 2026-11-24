# Article 6 — Protocolo de sensibilidad y factorial, v1.0

Fecha: 16 de octubre de 2026. Modelo científico M1–M5 0.6.0, sin cambios en ecuaciones ni parámetros de referencia. Decisiones fijadas antes de observar las nuevas corridas.

## Diseño

Sensibilidad conductual: 3 presupuestos mensuales (20, 40, 80 horas) × 2 niveles de fatiga (coeficiente 0,30 de referencia; 0 desactivada) × 8 perfiles K/S/V × 20 bloques de réplica (201–220) = 960 corridas de 60 meses. Se comparte red, atributos, agenda y sorteos entre los 48 tratamientos de cada bloque. La celda 40 horas/fatiga 0,30 es el control. Son escenarios de sensibilidad, no nuevas calibraciones. El diseño permite observar también interacción entre tiempo y fatiga.

Sensibilidad observacional: sobre cada trayectoria se recalculan por separado el umbral reputacional de declive (0,20; 0,30; 0,40) y el umbral de satisfacción para crecimiento (0,50; 0,60; 0,70). Se mantienen ventanas, demás condiciones y definiciones originales. Son cinco conjuntos de reglas distintos: referencia y cuatro cambios de un umbral. No generan corridas independientes ni modifican ventas, WOM o satisfacción. No se altera el umbral conductual del WOM.

Principal: 8 perfiles × 100 bloques (1001–1100) = 800 corridas, 60 meses, C=0,50, 40 horas y fatiga 0,30. Es exactamente el diseño principal original. Piloto, sensibilidad y principal usan bloques distintos. El principal se inicia después de comprobar sensibilidad y coherencia de resultados. No se elige una referencia para favorecer un perfil.

## Resultados y criterios

Resultados principales: compras en meses 1–12, personas adquiridas a 60, clientes activos al cierre 60, valor acumulado, satisfacción inicial media, reputación final y WOM neto. Resultados complementarios: WOM por signo, referidos, actividad de cohortes, ajuste bajo, recuperación y uso/bloqueos de capacidad. Los indicadores binarios de crecimiento y declive son secundarios; que permanezcan en cero no impide analizar resultados continuos.

En sensibilidad se reportan diferencias emparejadas por perfil frente al control, cambios de posición descriptiva e interacción tiempo×fatiga. No se impone un umbral ad hoc de «robustez», ni se seleccionan solo resultados favorables. Si cambian signos o posiciones se informa dependencia del escenario. Los 20 bloques sirven para diagnóstico focalizado y su precisión se reporta, sin prometer estabilidad universal.

En el principal se estiman medias, mediana, dispersión y error estándar Monte Carlo entre 100 réplicas. Para K/S/V codificados −1/+1, cada coeficiente se obtiene por bloque como suma(Y×producto de códigos)/8. El efecto principal alto−bajo es 2β; las interacciones de dos factores como diferencias de diferencias son 4β; la triple es 8β. Se entregan ambos para evitar confundir escalas.

Intervalos descriptivos de simulación: bootstrap percentil al 95%, 2000 remuestreos de bloques completos, semilla de análisis 410001. Los mismos índices se emplean en todos los perfiles/escenarios de un análisis. No se remuestrean clientes o meses como réplicas. Los intervalos no se corrigen por multiplicidad y no se presentan como pruebas confirmatorias sobre una población real. En proporciones de eventos raros se añaden intervalos Wilson, porque un bootstrap de ceros puede dar [0,0].

## Integridad, exportación y reproducción

Se ejecutan de nuevo las 252 pruebas de la versión y se contrasta el nuevo empaquetador contra el exportador original. Cada corrida comprueba de forma independiente compras/entregas, tiempo, estados, WOM, referidos, seguimiento, reputación y sumas de indicadores antes de publicar un manifiesto de terminación. Se comprueban entradas emparejadas y semillas distintas entre bloques. Los fallos detienen el lote y quedan documentados; no se excluyen realizaciones por sus resultados.

La especificación §13 permite reducir sorteos y estados intermedios en experimentos grandes. Para todas las corridas se conservan configuración exacta, semillas, huellas, entorno, tablas mensuales, resúmenes/ventanas/cohortes y trazas de transacciones, contactos, tiempo, servicio, WOM emitido, referidos, confianza y reputación. Se omiten los estados cliente–mes, intentos WOM no emitidos, estado final completo y todas las ventanas secundarias enumeradas; pueden regenerarse con la misma versión. Los componentes de umbrales se conservan y se pueden recalcular desde monthly.csv.

Se retienen trazas completas para las 48 corridas del bloque 201 y las ocho del 1001, elegidos previamente. Las entradas pequeñas se guardan una vez por bloque; la tabla completa de sorteos se guarda para 201 y 1001. Para los demás se conserva su huella y las semillas para reconstruirla exactamente. No se reutiliza el piloto como principal.

El exportador usa directorios temporales propios y publica ZIP cerrados con huellas y comprobación CRC. El modelo original queda congelado y el ejecutor tiene versión separada 1.0. La configuración M5 anidada conserva su formato histórico; la política efectiva de exportación está declarada explícitamente en el manifiesto del experimento. El paquete permite extraer cada ZIP de corrida y reconstruir los datos omitidos.

## Decisión posterior

Un error técnico exige corrección versionada y repetición del bloque afectado. Una diferencia entre escenarios exige limitar la interpretación, no modificar retrospectivamente la referencia. Si los indicadores secundarios siguen sin discriminar, se reportarán sus componentes y límites; no se flexibilizarán hasta producir «crecimiento». El análisis de complejidad C=0,20/0,80 y otras sensibilidades estructurales queda fuera de este lote. La revisión académica del equipo y la elaboración del manuscrito siguen siendo tareas posteriores; no se atribuye una aprobación externa no realizada.
