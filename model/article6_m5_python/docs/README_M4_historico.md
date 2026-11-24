# Article 6 — M1–M4 en Python, versión 0.5.0

M4 completa el ciclo mensual de los mecanismos conductuales de la especificación científica v0.1: WOM, referidos con consentimiento, confianza, reputación y su conexión con compra, recompra y reactivación. Conserva los módulos M1–M3 y sus reglas. La especificación científica y los coeficientes anteriores permanecen sin cambios.

Cada compra inicia un episodio propio de WOM, con energía 1 y tres mensajes disponibles. Los mensajes modifican la confianza al cierre; los referidos dan acceso comercial desde el mes siguiente. La reputación utiliza una evaluación vigente por comprador. El seguimiento y la recuperación preceden a la actividad comercial, como en M3.

La versión incluye ejecución individual y exportaciones para verificación. M5 completará indicadores derivados, resúmenes por corrida y ejecución de lotes. El piloto experimental todavía no se ha ejecutado.

## Instalación y ejecución

Descomprimir el ZIP y abrir una terminal dentro de `article6_m4_python`. Entorno verificado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5. La instalación requiere acceso al repositorio de paquetes.

Windows, sin activar el entorno:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run_m4.py --config config/m4_baseline.json --profile P8 --replication 1 --months 6 --output outputs/M4_P8_r1
.venv\Scripts\python.exe verify.py --output outputs/verification
.venv\Scripts\python.exe verify_cli.py --output outputs/reproducibility
```

Linux o macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_m4.py --config config/m4_baseline.json --profile P8 --replication 1 --months 6 --output outputs/M4_P8_r1
.venv/bin/python verify.py --output outputs/verification
.venv/bin/python verify_cli.py --output outputs/reproducibility
```

Cada salida necesita una carpeta nueva; la sobrescritura se rechaza. `run_m4.py` ejecuta tres meses por defecto y acepta hasta el horizonte configurado, 60 en referencia. `--profile` y `--replication` seleccionan el perfil y la réplica; los sorteos preasignados de M1 siguen emparejados entre perfiles.

`python -m article6`, `run_m2.py` y `run_m3.py` conservan sus usos históricos. En particular, `run_m3.py` sigue siendo un diagnóstico aislado con entradas sociales fijas; la integración con efectos sociales se ejecuta mediante `run_m4.py`.

## Organización

| Archivo | Función |
|---|---|
| `article6/m4_rules.py` | Ocho parámetros sociales, probabilidades WOM y reputación |
| `article6/m4.py` | Episodios, exposiciones, origen de referidos, evaluaciones y cierre mensual |
| `article6/m4_io.py` | Configuración versionada y exportaciones de una corrida |
| `run_m4.py` | Ejecución de M1–M4 desde una configuración |
| `tests/test_m4.py` | 50 pruebas de reglas, secuencia, contabilidad y contratos |
| `verify.py` | 198 pruebas, casos controlados, ocho perfiles de seis meses y un cierre de 60 meses |
| `verify_cli.py` | Comparación de archivos entre dos procesos independientes |
| `config/m4_baseline.json` | Configuración completa con metadatos de parámetros |
| `docs/Article_6_M4_Contrato_y_diccionario_v0.5.0.md` | Semántica de estados, registros y denominadores |

Los esquemas anidados conservan las versiones de sus componentes: M1 0.2.0, reglas M2 0.3.0 y M3 0.4.0. El modo de ejecución efectivo es el de la configuración externa M4: `M1_M4_integrated_single_run`. El indicador histórico de modo incluido dentro de la configuración M3 no activa su transición de diagnóstico.

## Evidencia y alcance

Se superaron 198 pruebas: 53 de M1, 47 de M2, 48 de M3 y 50 de M4. Dos procesos CLI produjeron 22 archivos idénticos; únicamente se excluyeron los metadatos de fecha y duración del manifiesto. El manifiesto restante también coincidió.

Los ocho perfiles se ejecutaron durante seis meses para verificar integración. Una trayectoria nativa P8, réplica 1, de 60 meses verificó horizonte, presupuesto y contabilidad: 278 transacciones, 112 mensajes y 36 nuevos accesos por referido; seis seguimientos quedaron pendientes para el mes 61. Estos conteos son evidencia técnica de una corrida, sin interpretación comparativa entre perfiles.

La reputación, la confianza y las probabilidades se basan en supuestos ilustrativos. No se calibraron con datos reales ni se ajustaron para favorecer un perfil. Las pruebas controladas declaran sus sorteos fijados y, cuando corresponda, sus satisfacciones construidas para aislar el operador social.

El estado JSON final permite inspección y auditoría. La CLI reconstruye cada corrida desde su configuración; esta versión no ofrece un comando de reanudación desde JSON.
