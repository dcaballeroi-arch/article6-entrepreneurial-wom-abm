"""Generate the Spanish experiment report from verified analysis tables."""
from pathlib import Path
import json
import pandas as pd
from run_experiments import PROFILE_BITS
from analyze_experiments import PRIMARY

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'documents'
OUT.mkdir(exist_ok=True)
S=ROOT/'sensitivity_20261016/analysis';M=ROOT/'main_20261016/analysis'
sa=json.loads((S/'audit.json').read_text());ma=json.loads((M/'audit.json').read_text())
assert sa['status']==ma['status']=='passed' and sa['runs']==960 and ma['runs']==800
sp=pd.read_csv(S/'profile_estimates.csv');mp=pd.read_csv(M/'profile_estimates.csv')
sm=pd.read_csv(S/'equal_profile_block_means.csv');sc=pd.read_csv(S/'scenario_paired_differences.csv')
ss=pd.read_csv(S/'summary.csv');ms=pd.read_csv(M/'summary.csv')
factor=pd.read_csv(M/'factorial_contrasts.csv');threshold=pd.read_csv(S/'threshold_estimates.csv')
pair=pd.read_csv(M/'profile_paired_differences.csv')

LABELS={'w1_12_transactions':'Compras 1–12','acquired_customers':'Adquiridos al mes 60',
    'active_customers':'Activos al mes 60','value_sum':'Valor acumulado',
    'mean_initial_satisfaction':'Satisfacción inicial','reputation_at_close':'Reputación final','wom_net':'WOM neto',
    'wom_positive':'WOM positivo','wom_negative':'WOM negativo'}

def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,r))+' |\n' for r in rows)

def f(v,n=2):
    return f'{v:.{n}f}'.replace('.',',')

def cell(row,n=2):
    return f"{f(row['mean'],n)} [{f(row['ci95_low'],n)}; {f(row['ci95_high'],n)}]"

def pe(p,m):
    return mp[(mp.profile_id==p)&(mp.metric==m)].iloc[0]

def diff(label,metric,profile='equal_profile_mean'):
    return sc[(sc.contrast==label)&(sc.metric==metric)&(sc.profile_id==profile)].iloc[0]

def pdelta(label,metric):
    return pair[(pair.contrast==label)&(pair.metric==metric)].iloc[0]

def main_table(metrics):
    return table(['Perfil K/S/V']+[LABELS.get(m,m) for m in metrics],[
        [p+' '+''.join(map(str,PROFILE_BITS[p]))]+[cell(pe(p,m),3 if m in ['mean_initial_satisfaction','reputation_at_close'] else 2) for m in metrics]
        for p in PROFILE_BITS])

sensrows=[]
for h in [20,40,80]:
    for fatigue in ['30','00']:
        name=f'T{h}_F{fatigue}';g=sm[sm.scenario_id==name].set_index('metric')
        blocked=ss[ss.scenario_id==name].months_with_capacity_blocks.sum()
        sensrows.append([h,'0,30' if fatigue=='30' else '0',f(g.loc['w1_12_transactions','mean']),
            f(g.loc['acquired_customers','mean']),f(g.loc['active_customers','mean']),
            f(100*g.loc['capacity_utilization','mean'],1)+'%',f(100*blocked/9600,2)+'%'])
sens_table=table(['Horas/mes','Fatiga','Compras 1–12','Adquiridos','Activos 60','Uso de horas','Meses con bloqueo'],sensrows)
fatigue_table=table(['Horas/mes','Δ activos: fatiga desactivada − activada','IC 95%'],[
    [h,f(diff(f'fatigue_off_minus_on_T{h}','active_customers')['mean']),
       '['+f(diff(f'fatigue_off_minus_on_T{h}','active_customers')['ci95_low'])+'; '+f(diff(f'fatigue_off_minus_on_T{h}','active_customers')['ci95_high'])+']'] for h in [20,40,80]])

effect_table=table(['Resultado','K alto − bajo','S alto − bajo','V alto − bajo'],[
    [LABELS[m]]+[cell(factor[(factor.metric==m)&(factor.term==t)&(factor.scale=='factorial_contrast')].iloc[0],
                    3 if m in ['mean_initial_satisfaction','reputation_at_close'] else 2) for t in ['K','S','V']] for m in PRIMARY])
interaction_table=table(['Resultado','K×S','K×V','S×V','K×S×V'],[
    [LABELS[m]]+[cell(factor[(factor.metric==m)&(factor.term==t)&(factor.scale=='factorial_contrast')].iloc[0],
                    3 if m in ['mean_initial_satisfaction','reputation_at_close'] else 2) for t in ['KS','KV','SV','KSV']] for m in PRIMARY])
threshold_table=table(['Regla observacional','Corridas con crecimiento / 960','Corridas con declive / 960'],[
    [label,int(threshold[(threshold.rule==rule)&(threshold.kind=='growth')].events.sum()),
     int(threshold[(threshold.rule==rule)&(threshold.kind=='decline')].events.sum())]
    for rule,label in [('reference','Referencia: R declive <0,30; satisfacción crecimiento ≥0,60'),
    ('decline_R020','Solo declive R<0,20'),('decline_R040','Solo declive R<0,40'),
    ('growth_S050','Solo crecimiento satisfacción ≥0,50'),('growth_S070','Solo crecimiento satisfacción ≥0,70')]])
winners=[]
for metric in PRIMARY:
    g=mp[mp.metric==metric].sort_values('mean',ascending=False)
    winners.append([LABELS[metric],g.iloc[0].profile_id,f(g.iloc[0]['mean'],3 if metric in ['mean_initial_satisfaction','reputation_at_close'] else 2)])

text=f'''# Article 6 — Sensibilidad focalizada y experimento principal

**Informe de resultados v1.0 — 16 de octubre de 2026.** Modelo científico Python M1–M5 0.6.0; protocolo 1.0; ejecutor vigente 1.1. Título del proyecto: *Knowledge, Skills, or Values? An Agent-Based Model of the Human Dimension of Entrepreneurial Word of Mouth*.

## Resultado y decisión

Se completaron y auditaron **960 corridas de sensibilidad y 800 principales**, todas de 60 meses. Son 1760 condiciones–réplica distintas; las repeticiones técnicas de exportación no aumentan la muestra. La referencia original se mantuvo después de revisar la sensibilidad: 40 horas mensuales, fatiga 0,30, complejidad 0,50. El documento `Decision_tras_sensibilidad_v1.0.md` registra la decisión previa al principal.

La sensibilidad distingue dos limitaciones: a 20 horas, el tiempo restringe la operación; a 40 horas con fatiga, la activación comercial limita mucho más que aumentar el presupuesto a 80 horas. Los perfiles no maximizan todos los resultados y la mayor media de activos finales cambia entre escenarios. Los indicadores binarios originales siguen siendo demasiado poco discriminantes en las condiciones examinadas para sostener por sí solos una conclusión sobre crecimiento sostenible.

## 1. Diseño, unidad de análisis e incertidumbre

| Elemento | Sensibilidad | Principal |
| --- | --- | --- |
| Condiciones | 20, 40, 80 h × fatiga 0,30/0 × ocho perfiles | Ocho perfiles, 40 h, fatiga 0,30 |
| Réplicas emparejadas | 20 bloques, 201–220 | 100 bloques, 1001–1100 |
| Corridas | 960 | 800 |
| Horizonte | 60 meses | 60 meses |
| Mercado y complejidad | 500 personas; cinco comunidades; C=0,50 | Idénticos |
| Lecturas de umbrales | Cinco por trayectoria; no son nuevas corridas | Referencia y recálculos secundarios conservados |

K = conocimiento; S = habilidades de networking; V = orientación a valores representada mediante conductas específicas. 0 y 1 codifican niveles 0,30 y 0,80. Dentro de cada bloque se comparten red, atributos, agenda y sorteos entre perfiles y escenarios. Los bloques del piloto, la sensibilidad y el principal son distintos.

Los intervalos de las tablas son percentiles bootstrap al 95% con 2000 remuestreos de **bloques completos**, semilla 410001. Son incertidumbre descriptiva entre mundos simulados, sin corrección por multiplicidad; no son intervalos sobre empresas reales ni validación empírica. Se entregan también mediana, desviación estándar y error estándar Monte Carlo. No se tratan clientes, meses, ventanas solapadas ni perfiles emparejados como réplicas independientes.

## 2. Sensibilidad de tiempo y fatiga

Las siguientes medias asignan igual peso a los ocho perfiles. Hay 20 bloques por celda y 9600 meses–corrida por escenario. “Mes con bloqueo” significa al menos una actividad bloqueada por capacidad; el uso de horas puede ser inferior al 100% cuando el remanente no alcanza para la siguiente actividad.

{sens_table}

Desactivar la fatiga tiene efectos diferentes según el tiempo disponible. La diferencia de activos se calcula dentro de cada bloque y luego se promedia entre los ocho perfiles:

{fatigue_table}

Con fatiga, pasar de 40 a 80 horas cambia los activos en {cell(diff('T80_F30 - T40_F30','active_customers'),4)}. La interacción entre desactivar fatiga y pasar de 40 a 80 horas es {cell(diff('fatigue_x_time_T80_minus_T40','active_customers'))} activos: el beneficio de quitar fatiga aumenta cuando hay más capacidad. Este patrón procede de las reglas del modelo y no es una estimación causal sobre empresas observadas.

P5 tiene la mayor media de compras tempranas en los seis escenarios; P6, la de satisfacción y reputación; P8, la de adquisición, valor acumulado y WOM neto. En activos finales, P5 ocupa la primera posición con 20 horas y con 40 horas sin fatiga; P8, en los otros tres escenarios. Son posiciones de medias; las tablas de diferencias emparejadas contienen su incertidumbre. La evidencia no permite llamar “universalmente superior” a un perfil.

## 3. Resultados principales

Cada celda contiene media [IC 95%] entre 100 réplicas. Adquiridos y activos son personas al cierre del mes 60; las compras tempranas cubren meses 1–12. El valor es la suma de valores realizados de las transacciones durante 60 meses, en unidades normalizadas del modelo, **no dinero ni rentabilidad**.

{main_table(['w1_12_transactions','acquired_customers','active_customers','value_sum'])}

La satisfacción inicial se promedia primero entre transacciones de cada corrida y después entre réplicas; no es la satisfacción media de todo el mercado. La reputación es el índice del modelo al mes 60. WOM neto = mensajes positivos − negativos durante 60 meses.

{main_table(['mean_initial_satisfaction','reputation_at_close','wom_positive','wom_negative','wom_net'])}

Las mayores medias del experimento principal son:

{table(['Resultado','Perfil','Media'],winners)}

Como comparaciones emparejadas de interés, P8 − P5 produce {cell(pdelta('P8 - P5','w1_12_transactions'))} compras tempranas y {cell(pdelta('P8 - P5','active_customers'))} activos finales. P8 − P6 produce {cell(pdelta('P8 - P6','reputation_at_close'),3)} de reputación. Estas comparaciones separan el tamaño y la incertidumbre de una diferencia de la mera posición en una clasificación.

## 4. Efectos factoriales e interacciones

Los efectos principales son alto − bajo, promediando las otras dos capacidades dentro de cada bloque. Un signo positivo no implica que el resultado sea deseable en todos los indicadores ni que exista el mismo efecto en todos los perfiles.

{effect_table}

En la referencia, S tiene el mayor efecto principal sobre compras tempranas. K y V elevan satisfacción y reputación, mientras que el efecto promedio de V sobre activos finales es pequeño y su intervalo incluye cero. Esto no contradice que P8 supere a P5 en activos: el efecto de V depende de las otras capacidades. La interacción S×V en WOM neto y la interacción K×S en valor acumulado son positivas en este experimento. Estas diferencias apoyan una interpretación de complementariedades condicionadas, no una recomendación de inversión con presupuesto fijo ni una afirmación general sobre emprendedores reales.

Las interacciones de dos factores son diferencias de diferencias; la triple es una diferencia triple. Con codificación −1/+1 corresponden a 4β y 8β, respectivamente; los efectos principales son 2β. Se conserva también β en los CSV, evitando confundir las escalas. Las siguientes estimaciones describen complementariedades o compensaciones **de las reglas implementadas**:

{interaction_table}

El archivo `factorial_by_block.csv` contiene los contrastes por réplica; `factorial_contrasts.csv` incluye las dos escalas, dispersión, error Monte Carlo e intervalos para todos los resultados previstos. Las otras medidas —WOM por signo, referidos, brechas, ventas de ajuste bajo, seguimiento, recuperación, actividad de cohortes y capacidad— están en `profile_estimates.csv` y en las tablas por corrida.

## 5. Sensibilidad de los umbrales

Se cambia un umbral cada vez, manteniendo ventanas y las otras condiciones. No cambia ninguna compra, mensaje, satisfacción o trayectoria. Cada denominador sigue siendo 960 corridas, con dependencia entre perfiles y escenarios de un mismo bloque.

{threshold_table}

En la sensibilidad, ninguna ventana de crecimiento satisface la condición de satisfacción ≥0,60 durante los doce meses; al reducirla a 0,50, esa condición se cumple en 13478 ventanas. Solo 14 de las 47040 ventanas candidatas cumplen la condición de actividad no decreciente con incremento neto; diez ventanas de cinco corridas reúnen todas las condiciones con el umbral relajado. Estas ventanas se solapan y no son observaciones independientes. No se sustituyó retrospectivamente la regla original.

El mínimo reputacional mensual de la sensibilidad fue {f(sa['monthly_reputation_range'][0],5)}, por encima incluso del umbral alternativo 0,40. Por ello, ningún cambio del umbral de declive examinado activa el evento. El principal registra **{ma['growth_runs_reference_rule']}/800 corridas con crecimiento y {ma['decline_runs_reference_rule']}/800 con declive** bajo las reglas originales. Cero activaciones no significa ausencia de evolución ni probabilidad teórica cero. Para un perfil con cero eventos, el límite superior Wilson al 95% es aproximadamente 16,1% con 20 réplicas y 3,7% con 100; los intervalos por perfil están en `threshold_estimates.csv`.

## 6. Verificación, reparación y trazabilidad

Las 252 pruebas originales aprobaron. Se comprobaron los 66 archivos de la versión congelada y la coincidencia exacta de las 800 configuraciones principales con el diseño original. El nuevo exportador reprodujo las tablas científicas del exportador original en tres casos de 60 meses; se verificaron además la reanudación, el rechazo de archivos alterados, los contrastes factoriales con un polinomio conocido y la activación de umbrales con trayectorias sintéticas.

Cada corrida comprobó compras únicas por persona y mes, primeras compras, entregas, consumo de horas, actividad, WOM sobre vínculos y su presupuesto, referidos diferidos, seguimiento, reputación y sumas de indicadores. Después se volvieron a leer los archivos publicados y se verificaron SHA-256, CRC, configuraciones, entradas emparejadas y contabilidad. El auditor no es una segunda implementación completa de todos los mecanismos.

| Evidencia final | Sensibilidad | Principal |
| --- | ---: | ---: |
| Corridas auditadas | {sa['runs']} | {ma['runs']} |
| Bloques independientes | {sa['independent_paired_blocks']} | {ma['independent_paired_blocks']} |
| Cierres mensuales | {sa['monthly_closes']} | {ma['monthly_closes']} |
| Transacciones simuladas | {sa['transactions']} | {ma['transactions']} |
| Seguimientos pendientes del mes 61 | {sa['pending_followups_month61']} | {ma['pending_followups_month61']} |
| Corridas con trazas completas | {sa['full_trace_runs']} | {ma['full_trace_runs']} |

**Incidencia resuelta y conservada:** la primera lectura posterior al lote de sensibilidad detectó 12 ZIP truncados, aunque las verificaciones dentro del proceso habían pasado. Se detuvo el principal. La revisión 1.1 cierra y comprueba cada ZIP en memoria antes de escribirlo y sincronizarlo; se repitieron los ocho bloques completos afectados, 384 corridas con las mismas semillas. Las 372 corridas inicialmente íntegras coincidieron byte a byte en todos los archivos científicos comparados; las 384 coincidieron con sus controles de ejecución anteriores. Las doce exportaciones corruptas, los recibos originales y los metadatos se conservaron en `repair_evidence/`. La causa original del truncamiento no se estableció. No se alteraron las ecuaciones ni se eliminaron resultados desfavorables.

El principal se ejecutó con 1.1 en un directorio temporal privado y se publicó al terminar, con comprobación de todas las copias. El paquete conserva la versión 1.0 del ejecutor únicamente como evidencia histórica. Los resultados finales auditados son los autorizados para análisis.

## 7. Alcance para el artículo

El material permite redactar método, verificación y resultados del factorial de referencia, junto con una sensibilidad focalizada de tiempo, fatiga y umbrales. Debe presentarse como un experimento computacional sobre mecanismos explícitos, con parámetros ilustrativos y sin calibración empírica.

Quedan fuera de este lote las variaciones de complejidad C=0,20/0,80, presión comercial, estructura de red y oportunidades de recuperación. Por ello, no se pueden responder todavía las preguntas sobre complejidad o presión usando estos resultados. Si el artículo conserva esas preguntas, necesitará experimentos adicionales; si se centra en el factorial y esta sensibilidad, deberá ajustar explícitamente su alcance.

Tampoco se modelan costes de formación: P8 reúne más capacidades que un perfil especializado, de modo que comparar perfiles no resuelve dónde invertir un presupuesto fijo. La actividad de cohortes a doce meses no equivale a retención continua; el estado activo se basa en compra reciente. El mercado es estático y los atributos iniciales son independientes por supuesto. La recuperación es un mecanismo incluido, pero este lote no identifica por separado su contribución causal.

El siguiente paso editorial es integrar estas tablas y figuras en el manuscrito v0.1, revisar el encuadre teórico y sus referencias, y alinear preguntas y conclusiones con el alcance realmente simulado. Este informe no sustituye la revisión académica del equipo ni constituye todavía un manuscrito listo para envío.

## 8. Archivos entregados

- Protocolo previo y decisión posterior a la sensibilidad.
- Código congelado, ejecutor 1.1, versión histórica, verificaciones, análisis, figuras y guía de reproducción.
- Datos de las 960 y 800 corridas en partes ZIP independientes; cada corrida conserva configuración, semillas y huellas.
- Tablas completas por corrida, mes, ventana y cohorte; estimaciones por perfil, contrastes emparejados, factoriales y diagnósticos de umbrales.
- Dos figuras en PNG/PDF con sus datos: perfiles principales y sensibilidad tiempo–fatiga de activos finales.
- Evidencia de auditoría, reparación y publicación; índice SHA-256 de cada paquete.

Se retuvieron trazas completas para los bloques 201 y 1001, elegidos previamente. Las salidas voluminosas omitidas en las demás corridas se pueden regenerar exactamente con las configuraciones y semillas. Consulte `experiment_tools/README_reproducir.md` para reunir las partes, comprobarlas y reproducir el análisis.
'''
target=OUT/'Article_6_Resultados_Sensibilidad_y_Principal_v1.0.md'
target.write_text(text,encoding='utf-8')
print(target)
