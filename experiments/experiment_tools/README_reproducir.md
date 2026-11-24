# Article 6 — Reproducción de los experimentos v1.0

El modelo científico es M1–M5 0.6.0. El paquete y protocolo tienen versión 1.0; el ejecutor vigente tiene revisión 1.1, que publica archivos ZIP ya cerrados, comprobados y sincronizados. Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5 reproducen los sorteos y las trayectorias. Las versiones de pandas y matplotlib utilizadas se registran en las salidas del análisis y de las figuras. Las capacidades K/S/V son atributos fijados; no representan inversiones con coste.

## Organización

Extraiga el paquete de código, el de análisis/control y todas las partes de resultados en un mismo directorio. Todos contienen una raíz común `experiment_20261016/`. No es necesario extraer los ZIP individuales de las corridas para analizar los resultados. Cada parte es un ZIP independiente; no son segmentos binarios que deban concatenarse.

- `article6_m5_python/`: versión científica original y sus 252 pruebas.
- `experiment_tools/`: protocolo, ejecutor, verificación, análisis, figuras y empaquetado.
- `sensitivity_20261016/`: 960 corridas, bloques 201–220, 48 celdas por bloque.
- `main_20261016/`: 800 corridas, bloques 1001–1100, ocho perfiles por bloque.
- Cada etapa: `runs/*.zip`, `receipts/*.json`, `initial_inputs/r*/`, `design.json`, `batch_manifest.json`, `analysis/`.
- `figures/`: figuras estáticas en PNG y PDF; barras de incertidumbre del bootstrap de bloques.
- `documents/`: protocolo y reporte de resultados.

## Comprobar y reproducir

Desde `experiment_20261016/`, instale las dependencias del modelo con `python3 -m pip install -r article6_m5_python/requirements.txt`. El ejecutor exige las versiones exactas indicadas. Para el análisis y las figuras también se necesitan pandas y matplotlib; consulte las versiones registradas en `analysis/audit.json` y `figures/figure_manifest.json`.

Ejecute las pruebas originales desde `article6_m5_python/`:

```bash
python3 -m unittest discover -s tests
```

Verifique el ejecutor desde la raíz:

```bash
python3 experiment_tools/verify_experiments.py
python3 experiment_tools/verify_analysis.py
```

Para repetir los experimentos, utilice destinos nuevos. Los nombres diferentes no cambian las semillas:

```bash
python3 experiment_tools/run_experiments.py --stage sensitivity --output sensitivity_reproduction --workers 4
python3 experiment_tools/analyze_experiments.py sensitivity_reproduction
python3 experiment_tools/run_experiments.py --stage main --output main_reproduction --workers 4
python3 experiment_tools/analyze_experiments.py main_reproduction
```

La segunda etapa se ejecuta después de revisar el diagnóstico de sensibilidad. La ejecución realizada mantuvo la referencia original. El número de procesos solo cambia la duración; cada bloque usa semillas y sorteos propios y preasignados.

Para auditar y recalcular las tablas entregadas:

```bash
python3 experiment_tools/analyze_experiments.py sensitivity_20261016
python3 experiment_tools/analyze_experiments.py main_20261016
python3 experiment_tools/make_figures.py
```

El análisis verifica antes de estimar: número exacto de corridas, configuración, huellas del código y de las entradas, SHA-256 y CRC de cada archivo, integridad de tablas y contabilidad de transacciones y tiempo. Recalcular sobrescribe únicamente tablas derivadas en `analysis/`.

El ejecutor admite `--resume` solo con diseño, código del ejecutor y huellas idénticos. Un ZIP sin recibo de terminación o con contenido alterado produce error y se conserva para inspección. Un archivo `.execution.lock` existente impide una segunda ejecución simultánea; después de una interrupción, compruebe que no quedan procesos activos antes de retirarlo manualmente. No borre ni reemplace resultados para forzar una continuación.

La sensibilidad requirió una reparación documentada: se detectaron 12 ZIP truncados después de la ejecución inicial. Se repitieron los ocho bloques completos afectados (384 corridas; no se cuentan como nuevas réplicas). `repair_manifest.json` identifica las revisiones y cada reemplazo; `repair_evidence/` conserva archivos corruptos, recibos y metadatos anteriores. Las salidas científicas de las 372 corridas inicialmente íntegras se compararon byte a byte con las repetidas. La causa del truncamiento no se estableció. El diseño y las ecuaciones no cambiaron. No use `--resume` sobre esta carpeta reparada de versiones mixtas; para reproducir, ejecute el lote completo en una carpeta nueva.

El principal utiliza únicamente el ejecutor 1.1. Para evitar exponer archivos abiertos en una carpeta sincronizada, se ejecutó en un directorio temporal privado y se publicó el árbol completo al terminar mediante `publish_completed.py`; el recibo conserva las huellas de todos los archivos copiados. La auditoría se ejecuta sobre los archivos publicados.

## Trazas y reconstrucción

Los bloques 201 y 1001 conservan trazas completas (48 y ocho corridas, respectivamente). Los demás conservan todas las salidas salvo `customer_month.csv`, `wom_attempts.csv`, `secondary_windows.csv` y `state_after_M5.json`. Las cuatro salidas omitidas son reconstruibles; su ausencia se declara en cada manifiesto. No se omite ninguna corrida por sus resultados.

Para regenerar trazas completas de cualquier corrida, extraiga su `configuration.json`, cárguelo mediante `RunConfiguration.from_dict`, inicialice su configuración M1 y utilice `run_simulation` y `export_run` del modelo original (el procedimiento está también en `verify_experiments.py`). No hace falta alterar el código del modelo. `configuration.json` conserva la etiqueta histórica de exportación; `manifest.json` y `runs.csv` declaran la política efectiva.

Las entradas compartidas almacenan una configuración representativa para generarlas; la configuración de cada corrida es la autoridad para perfil, horas y reglas. La huella de sorteos se guarda en todos los bloques; su tabla completa solo en 201 y 1001. Las semillas permiten reconstruirla exactamente.

## Interpretación estadística

El bootstrap remuestrea bloques emparejados completos, 2000 veces, con semilla 410001. Cada media por perfil usa 20 o 100 réplicas, nunca miles de clientes/meses como observaciones independientes. Los intervalos son descriptivos de simulación y no se ajustan por comparaciones múltiples. Las medias de perfiles tienen el mismo peso; no son medias de un único mercado ni ponderadas por el número de ventas.

En `factorial_contrasts.csv`, `beta` usa la codificación −1/+1. La escala `factorial_contrast` multiplica por 2 para un factor, 4 para dos y 8 para tres: diferencia alto−bajo, diferencia de diferencias y diferencia triple. En escenarios de sensibilidad, `fatigue_off_minus_on` es desactivar menos activar. Las interacciones tiempo×fatiga restan ese contraste a 40 horas del correspondiente a 20 u 80 horas.

Los cinco conjuntos de umbrales son cinco lecturas de una misma trayectoria. No equivalen a cinco muestras independientes. Las ventanas superpuestas son diagnósticos lógicos. Los intervalos Wilson por perfil complementan el bootstrap de eventos raros. Una proporción observada cero no prueba probabilidad cero.
