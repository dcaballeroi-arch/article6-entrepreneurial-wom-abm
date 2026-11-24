# Article 6 — M1 + M2 + M3 en Python, versión 0.4.0

M3 integra entrega, errores de servicio, valor realizado, brecha de expectativas, satisfacción, seguimiento y recuperación según la especificación científica v0.1. Cada compra aceptada en M2 se entrega inmediatamente, antes del siguiente contacto, usando su reserva de tiempo.

**Alcance de la ejecución:** diagnóstico de los módulos M1–M3. La reputación, la confianza y la agenda permanecen fijas entre meses para verificar el subsistema. WOM, referidos y actualización de reputación se incorporarán en M4. Los archivos identifican este alcance con `M3_verification_fixed_social_inputs`; todavía no son corridas del modelo completo ni del piloto.

## Instalar y ejecutar

Descomprimir el ZIP y abrir una terminal en `article6_m3_python`. Entorno verificado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5.

En Windows, sin activar el entorno:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run_m3.py --config config/m3_baseline.json --months 2 --output outputs/M3_P1_r1
.venv\Scripts\python.exe verify.py --output outputs/verification
```

En Linux o macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_m3.py --config config/m3_baseline.json --months 2 --output outputs/M3_P1_r1
.venv/bin/python verify.py --output outputs/verification
```

La instalación requiere acceso al repositorio de paquetes. Usar una carpeta de salida nueva en cada ejecución: la sobrescritura se rechaza. Para cambiar perfil o réplica, añadir `--profile P8 --replication 2`. El número de meses está limitado por el horizonte de M1; aumentar `--months` sigue ejecutando un diagnóstico sin M4.

Las CLI anteriores permanecen disponibles: `python run_m2.py` para la fase comercial aislada y `python -m article6` para M1. Los esquemas históricos de configuración de M1 y M2 se conservan; el paquete integrado y los archivos de M3 se identifican como 0.4.0.

## Código y configuración

| Archivo | Función |
|---|---|
| `article6/m1.py` | Red, mercado, agenda y sorteos originales, sin cambios |
| `article6/m2.py` | Fase comercial, con presupuesto compartido y llamada inmediata a entrega |
| `article6/m3_rules.py` | Fórmulas y 16 parámetros de entrega, satisfacción y recuperación |
| `article6/m3.py` | Historial inmutable, estados vigentes, seguimiento y secuencia integrada |
| `article6/m3_io.py` | Configuración y exportación identificadas como diagnóstico |
| `run_m3.py` | Ejecución de referencia, dos meses por defecto |
| `verify.py` | 148 pruebas y evidencias reproducibles |
| `tests/test_m3.py` | Casos manuales, límites, recuperación, secuencia y horizonte |
| `config/m3_baseline.json` | Configuración completa de M1–M3, con metadatos de parámetros |
| `docs/` | Especificación, adenda Python, contratos e informes históricos y actuales |

## Secuencia y tiempo

Cada mes restaura el presupuesto de horas. Primero se resuelven las oportunidades de seguimiento de compras del mes anterior, ordenadas por prioridad preasignada e identificador. Si procede una recuperación y hay capacidad, se paga su coste, tenga éxito o falle.

Después se ejecutan los contactos de M2. Cada compra aceptada llama a M3 inmediatamente: se consume su reserva, se determina el error de servicio, se calcula el valor realizado y se registra la satisfacción inicial. Una reserva consumida no puede financiar otra actividad ni consumirse dos veces. Al terminar M3 no quedan entregas pendientes.

Toda transacción conserva por separado su registro inicial y su estado vigente. La recuperación modifica únicamente la satisfacción vigente. Una recompra crea otra transacción y una nueva oportunidad de seguimiento; conserva el historial anterior.

## Reglas principales

El valor potencial es `Q*n*f*(1-C*(1-K))`. El error de servicio utiliza la misma probabilidad y parámetros de severidad que M2 emplea para formular la promesa. El valor realizado incluye la pérdida por error, un factor uniforme entre 0,90 y 1,10 y recorte a [0,1]. La brecha es promesa menos valor realizado y conserva su signo.

La satisfacción inicial sigue la ecuación de la sección 6.7. El seguimiento no mejora satisfacción por sí mismo. Para recuperar se requiere satisfacción inicial menor de 0,40 y, además, error de servicio o brecha mayor de 0,20. Se intenta con probabilidad V; el éxito tiene probabilidad `0.25+0.65*K`. Si funciona, la satisfacción pasa a `min(0.60, inicial+0.20*K)`.

Las oportunidades de seguimiento omitidas o bloqueadas expiran en su mes elegible. Los motivos de no recuperación permanecen diferenciados. Los seguimientos de compras en el último mes quedan pendientes para el siguiente, sin ejecutarlo fuera del horizonte.

## API y límite con M4

`initial_state(env)` crea el estado inicial. `run_month(env, state, commercial_rules, service_rules)` procesa M2 y M3 y devuelve el estado `awaiting_M4`. El mismo estado no puede avanzar automáticamente como si ya hubiese ejecutado M4.

`run_diagnostic` usa de forma explícita `hold_social_inputs_for_verification` para pasar al siguiente mes manteniendo las entradas sociales fijas. Esta función sirve para probar seguimiento y recuperación a través del tiempo. Al implementar M4, su procesamiento deberá ocupar ese límite y preparar las entradas del siguiente mes.

## Evidencia y siguiente módulo

Pasaron 53 pruebas de M1, 47 de M2 y 48 de M3. Los ocho perfiles conservan las mismas entradas exógenas y las salidas de M2 aislado coinciden con la versión anterior. Dos procesos de CLI produjeron 16 archivos idénticos byte a byte, excluyendo el manifiesto por fecha y duración.

El informe y el diccionario explican los CSV. Los archivos de resultados distinguen experiencia inicial, satisfacción vigente y eventos de servicio. El próximo módulo es M4: WOM, referidos, cambios de confianza y reputación, con verificación de la secuencia completa antes del piloto.
