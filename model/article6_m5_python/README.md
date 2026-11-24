# Article 6 — M1–M5 en Python, versión 0.6.0

M5 añade indicadores longitudinales, cohortes, ventanas temporales, resúmenes por corrida y ejecución por lotes. Observa las trayectorias de M1–M4 sin modificar decisiones, ecuaciones ni sorteos. La especificación científica v0.1 permanece vigente.

Se superaron 252 pruebas: 198 anteriores y 54 de M5. Se ejecutaron ocho corridas técnicas de 15 meses, una comprobación adicional del horizonte de 60 meses y una prueba entre procesos independientes. **El piloto de 80 corridas está configurado, pero no se ejecutó.** La correspondencia técnica está documentada; la revisión académica de supuestos permanece pendiente.

## Instalación y verificación

Descomprimir el ZIP y abrir una terminal en `article6_m5_python`. Entorno verificado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5. La instalación necesita acceso al repositorio de paquetes.

Windows, sin activar el entorno:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe verify_m5.py --output outputs/verification
.venv\Scripts\python.exe verify_m5_cli.py --output outputs/reproducibility
```

Linux o macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python verify_m5.py --output outputs/verification
.venv/bin/python verify_m5_cli.py --output outputs/reproducibility
```

En los comandos siguientes, `python` representa el ejecutable del entorno creado. Usar carpetas nuevas salvo una reanudación explícita.

## Diseños disponibles

| Archivo en `config/` | Diseño | Estado |
|---|---|---|
| `m5_reference.json` | Configuración de una corrida para uso programático | Disponible |
| `m5_verification.json` | Ocho perfiles × una réplica × 15 meses | Ejecutado como verificación |
| `m5_pilot.json` | Ocho perfiles × 10 réplicas × 60 meses | No ejecutado |
| `m5_main.json` | Ocho perfiles × 100 réplicas × 60 meses | No ejecutado |
| `m5_complexity.json` | Tres complejidades × ocho perfiles × 100 réplicas | No ejecutado |

La CLI recibe un archivo de lote, no `m5_reference.json`. Inspeccionar un diseño sin simular:

```bash
python run_m5.py --config config/m5_pilot.json --plan-only
```

Ejecutar el lote técnico:

```bash
python run_m5.py --config config/m5_verification.json --output outputs/technical_batch
```

Tras revisar los supuestos, el piloto se ejecuta con:

```bash
python run_m5.py --config config/m5_pilot.json --output outputs/pilot
```

El piloto no se ejecuta automáticamente al instalar o verificar. Usa réplicas 1–10; los experimentos principales, 1001–1100. La complejidad 0,50 coincide exactamente con el principal. Una vez ejecutado este, reutilizar sus 800 corridas mediante:

```bash
python run_m5.py --config config/m5_complexity.json --output outputs/complexity --reuse-from outputs/main
```

Así se conservan 2400 corridas y se ejecutan solo las 1600 restantes si los resultados de origen están completos y son compatibles. Sin `--reuse-from`, el diseño combinado ejecuta 2400 corridas desde cero. No contar dos veces el nivel 0,50.

## Reanudación y trazabilidad

```bash
python run_m5.py --config config/m5_pilot.json --output outputs/pilot --resume
```

Se exige el mismo diseño, código y entorno. Se comprueban las huellas de corridas terminadas y entradas compartidas; las corridas completas no se repiten ni se modifican. Los intentos incompletos y errores permanecen en `attempts/`. La reanudación es entre corridas, no desde el mes de una corrida interrumpida.

Un bloqueo exclusivo evita escritores concurrentes. Si un cierre abrupto deja un bloqueo, confirmar primero que no existe otro proceso ejecutando el lote. El programa no rompe bloqueos automáticamente. Para otra versión o configuración, usar una carpeta nueva.

`--reuse-from` conserva el lote de origen y los metadatos originales de las corridas copiadas. Una corrida del principal reutilizada en complejidad conserva `purpose=main`; no representa una réplica nueva.

La raíz del lote contiene `runs.csv`, `summary.csv`, `monthly.csv`, `window_summary.csv`, `cohorts.csv` y `secondary_windows.csv`. Las trazas completas permanecen en `runs/<run_id>/`. Red, mercado y sorteos se guardan una vez por réplica y huella en `initial_inputs/`, con referencias verificables desde cada corrida. Su configuración es representativa de generación; la configuración individual de la corrida es la autoridad para reconstruirla. No mover una corrida sin sus entradas referenciadas.

## Código y documentación

| Archivo | Función |
|---|---|
| `article6/m5_metrics.py` | Indicadores sin realimentación conductual |
| `article6/m5_io.py` | Configuración y exportaciones por corrida |
| `article6/m5_batch.py` | Lotes, entradas compartidas y reanudación |
| `run_m5.py` | Diseño, ejecución, reanudación y reutilización |
| `build_m5_configs.py` | Reproduce diseños y rechaza sobrescrituras |
| `tests/test_m5.py` | 54 pruebas nuevas |
| `verify_m5.py`, `verify_m5_cli.py` | Verificación integral y entre procesos |
| `docs/Article_6_M5_Contrato_y_diccionario_v0.6.0.md` | Definiciones, unidades y convenciones |
| `docs/Article_6_M5_Python_Verificacion_v0.6.0.md` | Evidencia y revisión conceptual técnica |

Las CLI anteriores conservan su alcance histórico. Para M5 se usan `verify_m5.py` y `run_m5.py`. Las cifras técnicas no permiten comparar científicamente perfiles. Los contrastes factoriales e intervalos se calcularán después de ejecutar el diseño correspondiente, tratando la réplica emparejada como unidad independiente.
