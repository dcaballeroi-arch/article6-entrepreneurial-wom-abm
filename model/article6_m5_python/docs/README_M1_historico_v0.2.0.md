# Article 6 — M1 en Python 0.2.0

M1 inicializa la red, el mercado, la agenda de contactos, los ocho perfiles y los sorteos emparejados. Implementa la especificación científica v0.1 con la adenda de migración a Python. Todas las salidas corresponden al mes 0: todavía no hay contactos ejecutados, compras, entregas, seguimiento ni WOM.

## Instalar y ejecutar

Descomprimir el ZIP y abrir una terminal en la carpeta `article6_m1_python`. Entorno verificado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5. No requiere NetLogo ni Java.

En Windows, sin necesidad de activar el entorno virtual:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m article6 --config config/baseline.json --output outputs/baseline
.venv\Scripts\python.exe verify.py --output outputs/verification
```

En Linux o macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m article6 --config config/baseline.json --output outputs/baseline
.venv/bin/python verify.py --output outputs/verification
```

La primera instalación requiere acceso al repositorio de paquetes. Los comandos se ejecutan desde la raíz del proyecto. Cada directorio de salida debe ser nuevo; se rechaza la sobrescritura. Para repetir una corrida, usar otro nombre, por ejemplo `outputs/baseline_repeat`.

Después de activar el entorno, los mismos comandos se pueden abreviar a `python`. Estos ejemplos usan esa abreviatura:

```bash
python -m article6 --config config/baseline.json --profile P8 --replication 2 --output outputs/P8_r2
python -m article6 --config config/baseline.json --reference tests/reference_netlogo --output outputs/netlogo_importado
python -m unittest discover -s tests -v
```

El segundo comando importa los archivos históricos de NetLogo incluidos en el ZIP y recalcula las métricas en Python. No vuelve a generar esos datos mediante PCG64.

## Archivos y alcance

| Archivo | Contenido |
|---|---|
| `article6/m1.py` | Configuración, perfiles, inicialización, importación, validación y exportación |
| `article6/__main__.py` | Interfaz de línea de comandos y registro de ejecución |
| `config/baseline.json` | Parámetros, réplica, perfil, motor y generador |
| `tests/test_m1.py` | 53 pruebas de inicialización, emparejamiento, reproducción y migración |
| `tests/independent_metrics.py` | Cálculo de métricas sin NetworkX, utilizado como contraste |
| `tests/reference_netlogo/` | Seis archivos históricos sin modificaciones y sus huellas SHA-256 |
| `verify.py` | Ejecución de pruebas y exportación del informe JSON, CSV y log |
| `docs/` | Adenda de migración e informe de verificación |

Cada ejecución de M1 exporta `market_initial.csv`, `network_edges.csv`, `agenda.csv`, `behavior_draws.csv`, `metrics.csv`, `configuration.json` y `manifest.json`. El último registra versiones, semillas, modo de generación o importación, huellas del código y archivos, fecha y duración. El verificador termina con código distinto de cero si alguna prueba falla.

Los identificadores de cliente comienzan en 0. La API de sorteos utiliza meses 1 a 60. `last_purchase_month` y `last_satisfaction` permanecen ausentes (`None` en Python y celda vacía en CSV). No se sustituyen por cero. La modularidad es ausente en una red sin vínculos.

## Reglas preservadas

La configuración de referencia contiene 500 clientes en cinco comunidades de 100. Para cada pareja distinta se sortea un vínculo no dirigido con probabilidad 0,06 dentro de la comunidad y 0,003 entre comunidades. La confianza de cada vínculo sigue una uniforme entre 0,30 y 0,90. No se exige conectividad, no se reparan redes desconectadas y la agenda no crea vínculos sociales.

Necesidad, ajuste, sensibilidad al riesgo y sensibilidad al precio siguen uniformes entre 0 y 1; la confianza individual inicial, entre 0,30 y 0,70. La carga de precio es `normalized-price * (price-burden-offset + price_sensitivity)`, con valores base 0,40 y 0,50. La agenda selecciona ocho personas sin reemplazo por comunidad, 40 en total. Solo estas personas conocen la oferta inicialmente.

| Perfil | K | S | V |
|---|---:|---:|---:|
| P1 | 0,30 | 0,30 | 0,30 |
| P2 | 0,80 | 0,30 | 0,30 |
| P3 | 0,30 | 0,80 | 0,30 |
| P4 | 0,30 | 0,30 | 0,80 |
| P5 | 0,80 | 0,80 | 0,30 |
| P6 | 0,80 | 0,30 | 0,80 |
| P7 | 0,30 | 0,80 | 0,80 |
| P8 | 0,80 | 0,80 | 0,80 |

Los parámetros originales conservan sus nombres. `population-size`, `community-count`, `contacts-per-community` y `horizon-months` son conteos enteros; la población debe ser divisible por las comunidades. `monthly-hours` representa horas y debe ser no negativo. `price-burden-offset` es adimensional no negativo. Los demás parámetros son magnitudes normalizadas en [0,1], con extremos mínimos menores o iguales a sus máximos. El horizonte configura los sorteos de M1, pero no ejecuta meses. Calidad, complejidad y presión comercial quedan registrados para los módulos siguientes; M1 no los usa para producir ventas.

## Aleatoriedad y reproducción

Para la réplica `r`, las semillas son `100000+r` (red), `200000+r` (mercado y agenda) y `300000+r` (comportamiento). Los perfiles no intervienen en estas semillas. Es posible modificar un flujo mediante `seed_overrides` sin alterar los demás. Se aceptan semillas enteras de 32 bits con signo; Python las transforma mediante `seed % 2**32` antes de `SeedSequence` y `PCG64`.

El generador se fija explícitamente como `numpy.random.Generator(numpy.random.PCG64(numpy.random.SeedSequence(seed)))` después de esa transformación. No se usa el estado aleatorio global de NumPy.

Orden de generación nativo:

1. Red: parejas `(i,j)` con `i<j`, ordenadas por `i` y luego `j`. Se reservan dos uniformes por pareja, incluso si no se forma vínculo: existencia y confianza.
2. Mercado: seis uniformes por cliente, en orden de identificador: necesidad, ajuste, sensibilidad al riesgo, sensibilidad al precio, confianza y prioridad para la agenda. La agenda toma las ocho prioridades más bajas de cada comunidad, con desempate por identificador.
3. Comportamiento: tabla de forma `(500,60,16)`, ordenada por cliente, mes y proceso. Se generan los 480.000 valores aunque después una acción no ocurra. `Environment.draw(cliente, mes, proceso)` consulta una posición y no consume nuevos números aleatorios.

Los 16 procesos, en orden, son: `priority_commercial`, `priority_followup`, `conversation`, `diagnosis_need`, `diagnosis_fit`, `refusal`, `purchase`, `delivery_error`, `delivery_severity`, `delivery_value`, `followup`, `recovery_attempt`, `recovery_success`, `wom_target`, `wom_emission` y `referral_consent`.

Las ocho configuraciones de perfil comparten exactamente mercado, red, agenda y sorteos de una misma réplica. Las métricas que describen K, S y V cambian con el perfil. Los registros de clientes y vínculos son dataclasses congeladas; la tabla de sorteos se entrega como un array de solo lectura. Los módulos posteriores deberán mantener su estado dinámico separado de estas entradas.

Para reproducción exacta se conservan versiones, código, parámetros, generador, semillas y orden de sorteos. No se promete igualdad entre motores: las mismas semillas dan realizaciones distintas en Python y NetLogo. La referencia importada conserva todos los valores numéricos de los CSV originales; su representación textual puede cambiar al exportar. Las métricas recalculadas se contrastan con tolerancia absoluta de 1e-12.

## Estado verificado

53 de 53 pruebas aprobadas: 35 casos de inicialización, seis comprobaciones transversales y 12 pruebas de migración. Además, tres procesos independientes de línea de comandos comprobaron una corrida nativa, su repetición y la importación de NetLogo. Los seis archivos científicos y de configuración de las dos corridas nativas fueron idénticos byte a byte; se excluye el manifiesto porque contiene fecha y duración.

La réplica 1 nativa produjo 1.760 vínculos y la referencia importada conserva 1.799. Ambas tienen 500 clientes y 40 contactos iniciales. Esta diferencia corresponde al cambio de generador, no a una selección de resultados. Las pruebas verifican la implementación inicial; no constituyen calibración empírica, validación de las dinámicas futuras ni evidencia a favor de un perfil.

El próximo módulo es M2: presupuesto de tiempo, contactos, diagnóstico, filtro y compra. Se deberá comprobar acceso, tiempo cero, reserva de capacidad y límites de demanda antes de continuar con entrega, satisfacción, reputación y WOM.
