# Article 6 — M1 + M2 en Python, versión 0.3.0

M2 implementa la fase comercial de la especificación científica v0.1: tiempo, acceso a contactos, conversación, diagnóstico, filtro, mensaje, promesa y decisión de compra. Conserva el motor de M1 Python 0.2.0 y sus entradas emparejadas.

**Alcance:** el programa ejecuta M1 y la fase comercial del primer mes. Cada compra aceptada conserva una reserva de tiempo para su entrega. El estado final es `commercial_phase_complete_month_open`: M3 debe completar entrega y experiencia dentro de ese mismo mes antes de cerrarlo. No se generan trayectorias mensuales completas ni se ejecuta el piloto.

## Ejecución

Descomprimir el ZIP y abrir una terminal en `article6_m2_python`. Entorno verificado: Python 3.12.14, NumPy 2.3.5 y NetworkX 3.5.

Windows, sin activar el entorno:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run_m2.py --config config/m2_baseline.json --output outputs/M2_P1_r1
.venv\Scripts\python.exe verify.py --output outputs/verification
```

Linux o macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_m2.py --config config/m2_baseline.json --output outputs/M2_P1_r1
.venv/bin/python verify.py --output outputs/verification
```

La instalación de dependencias requiere acceso al repositorio de paquetes. Los comandos se ejecutan desde la raíz del proyecto. Usar directorios de salida nuevos: el programa rechaza la sobrescritura.

Para otro perfil o réplica, añadir `--profile P8 --replication 2` y cambiar la carpeta de salida. Después de activar el entorno puede usarse `python` en lugar de la ruta completa. Se conserva la CLI histórica `python -m article6 --config config/baseline.json --output outputs/M1` para ejecutar únicamente M1.

## Organización

| Archivo | Función |
|---|---|
| `article6/m1.py` | Inicialización original de Python, sin cambios |
| `article6/m2_rules.py` | Ecuaciones y parámetros documentados de M2 |
| `article6/m2.py` | Orden de atención, contexto, contabilidad del tiempo y fase comercial |
| `article6/m2_io.py` | Configuración, exportación y trazabilidad |
| `run_m2.py` | Ejecución de referencia de M1 + M2, primer mes abierto |
| `verify.py` | 100 pruebas integradas y evidencias de los ocho perfiles |
| `tests/test_m1.py`, `tests/test_m2.py` | Regresión de M1 y comprobaciones de M2 |
| `tests/reference_netlogo/` | Referencia histórica incluida para verificar M1 |
| `tests/reference_python_m1.json` | Huellas de la inicialización Python 0.2.0 |
| `config/m2_baseline.json` | Configuración de M1 y parámetros de M2 con unidades y procedencia |
| `docs/` | Especificación original, adenda Python, contrato de M2 e informes |

## Reglas implementadas

Se contacta solo a personas de la agenda. Los compradores activos al cierre previo tienen prioridad; los demás integrantes se atienden después. Dentro de cada grupo se usa el sorteo asignado por M1 y el identificador como desempate. Nadie recibe más de un intento comercial en la fase.

La conversación utiliza confianza y reputación al inicio del mes. La fatiga se calcula con los intentos anteriores y se incrementa después del intento actual. El diagnóstico emplea dos sorteos independientes y un error cuya amplitud disminuye con K. El filtro recibe necesidad y ajuste estimados. La necesidad y el ajuste verdaderos solo intervienen en la ecuación de decisión del cliente donde lo establece la especificación, incluido el límite exacto de demanda cero.

La promesa utiliza el valor esperado estimado y la inflación deliberada. Se guardan por separado inflación sin recortar y aumento efectivo tras limitar la promesa a [0,1]. No se aplica una bonificación por nombre del perfil.

El presupuesto distingue horas gastadas, horas reservadas para entrega y horas disponibles. Antes de ofrecer se exige capacidad para comunicación y entrega. Si el cliente no compra, se libera la reserva. Si compra, la reserva permanece comprometida y no puede financiar otro contacto. Bloquear una actividad no consume su coste y no impide revisar la siguiente persona elegible.

## Integración con M3

`run_commercial_phase(env, rules, context)` recibe un contexto mensual completo y devuelve registros de interacción, compras aceptadas, reservas y movimientos de tiempo. `initial_context(env)` construye el contexto del mes 1.

Para meses posteriores, el orquestador deberá proporcionar historia de compras y satisfacción válida, agenda, confianza y reputación del inicio del mes, y los costes de seguimientos y recuperaciones que ya haya procesado M3. M2 valida esos costes y los descuenta antes de los contactos. No inventa una satisfacción para compradores previos ni simula la decisión de hacer seguimiento.

Las compras aceptadas se exportan como `purchase_intents`, con estado `accepted_awaiting_M3_same_month`. Su reserva se entrega a M3 para completar la transacción en el mismo mes. `TimeBudget.consume` convierte una reserva en tiempo consumido una sola vez; esta operación contable no calcula calidad ni satisfacción. Al integrar M3 se deberá conservar la secuencia de compra–entrega de la especificación.

`customers_after_contacts.csv` conserva las compras y la experiencia anteriores: solo actualiza los intentos comerciales. No es un estado de cierre mensual. No deben encadenarse estos archivos como si fueran meses completos.

## Salidas y reproducción

Se exportan seis tablas de M2, la configuración, el contexto de entrada, un manifiesto y los seis archivos de entradas iniciales de M1. El diccionario de `docs/Article_6_M2_Contrato_y_diccionario_v0.3.0.md` define sus unidades y estados.

M2 consulta los sorteos preasignados de M1 y no consume un generador aleatorio adicional. La red, mercado, agenda y tabla de sorteos permanecen idénticos entre los ocho perfiles de una réplica. La reproducción exacta requiere conservar versiones, código, configuración, semillas y orden de sorteos.

Verificación: 53 pruebas de M1 y 47 de M2 aprobadas. Dos procesos independientes produjeron 14 archivos idénticos byte a byte; el manifiesto se excluye porque contiene fecha y duración. Las pruebas verifican implementación y contratos entre módulos. Las trazas de depuración no constituyen resultados del artículo.

El siguiente módulo es M3: entrega, errores, valor realizado, brecha, satisfacción, seguimiento y recuperación. El cierre mensual completo, WOM y reputación requieren los módulos posteriores.
