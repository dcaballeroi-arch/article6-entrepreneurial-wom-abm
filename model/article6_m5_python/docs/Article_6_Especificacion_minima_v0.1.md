# Article 6 — Especificación mínima del modelo, v0.1

**Título del proyecto:** *Knowledge, Skills, or Values? An Agent-Based Model of the Human Dimension of Entrepreneurial Word of Mouth*  
**Fecha:** 25 de septiembre de 2026  
**Equipo:** proyecto estudiantil coordinado en la Universidad Nacional de Colombia, Sede de La Paz.  
**Estado:** especificación inicial para implementar y verificar. No se ha ejecutado el modelo ni se presentan resultados de simulación.  
**Fuente de trabajo:** archivo adjunto `Article 6 - NM - HD.md`. Esta versión concreta sus propuestas generales; las decisiones nuevas se identifican como supuestos del modelo.

## 1. Propósito y alcance de esta versión

Examinar cómo combinaciones de conocimiento —K—, habilidades de networking —S— y orientación a prácticas responsables —V— modifican la adquisición y recompra de clientes, el valor entregado, la satisfacción, la reputación y el boca a boca —WOM— en un mercado simulado.

El estudio es teórico y computacional. No utilizará datos empresariales, encuestas, entrevistas ni transacciones reales para calibrar o estimar parámetros. Las ecuaciones y sus valores numéricos son supuestos ilustrativos, cuya utilidad depende de su transparencia, coherencia y sensibilidad. Los resultados describirán lo que ocurre bajo esos supuestos.

La v0.1 debe permitir implementar el ciclo completo y verificarlo antes del piloto. El primer módulo que se programará será únicamente la inicialización de la red y el mercado. Este documento no autoriza interpretar pruebas técnicas o corridas de depuración como evidencia sustantiva del artículo.

**Pregunta principal:** ¿cómo cambian las trayectorias de adquisición, experiencia del cliente y WOM cuando varían K, S y V, manteniendo constantes las condiciones iniciales y los recursos operativos?

Tres comparaciones guiarán el análisis: ventas tempranas frente a clientes activos posteriores; cantidad de adquisiciones frente a valor y satisfacción; y efectos individuales frente a interacciones entre capacidades.

## 2. Decisiones que concretan la guía original

| Elemento | Decisión v0.1 y motivo |
|---|---|
| Entorno | Un emprendedor, una oferta recurrente y 500 clientes potenciales en cinco comunidades. Una oferta recurrente permite definir recompra sin incorporar varios productos. |
| Horizonte | 60 pasos mensuales; sin periodo de calentamiento. La formación inicial de la cartera forma parte del fenómeno. |
| Capacidades | K, S y V permanecen constantes durante cada corrida. K resume conocimiento técnico y del cliente, sin estimar componentes separados. |
| Comparación | Ocho combinaciones factoriales con niveles 0,30 y 0,80, según la guía. Los nombres descriptivos no implican una clasificación moral ni un resultado esperado. |
| Mensaje | Función aditiva en el escenario de referencia; la multiplicativa sugerida en la guía será una alternativa estructural. Así, la complementariedad del mensaje no queda impuesta en todos los escenarios. |
| Experiencia | Compra y entrega en el mismo mes. Seguimiento y recuperación, cuando correspondan, al mes siguiente. Esta separación permite registrar consecuencias previas a la recuperación. |
| Demanda | Necesidad y ajuste verdaderos constantes por cliente; una transacción máxima por persona y mes. No se incluyen estacionalidad ni crecimiento exógeno del mercado. |
| Estados | Se separan conocimiento de la oferta, relación comercial y experiencia. «Promotor» será una condición de actividad WOM, no una especie diferente de agente. |
| Recursos | 40 horas mensuales. Toda atención consume tiempo; una compra solo se acepta si queda tiempo para entregarla. |
| Resultados económicos | Precio normalizado y valor entregado en unidades del modelo. No se estimará beneficio, rentabilidad ni valor monetario de vida del cliente en esta versión. |
| Desarrollo de capacidades | Aprendizaje, asignaciones de presupuesto y secuencias de inversión se reservan para una extensión. Exigen especificar costes y retornos del aprendizaje. |
| Otros mecanismos | Se excluyen competidores, incentivos monetarios al WOM, influencers, comisiones, formación dinámica de vínculos y un índice compuesto de liderazgo. |

La orientación V se interpreta como propensión a conductas específicas: advertir sobre desajustes diagnosticados, limitar inflación deliberada de promesas, hacer seguimiento e intentar recuperación. No representa una medición de la moralidad de personas reales.

## 3. Entidades, información y condiciones iniciales

### 3.1 Emprendedor

Posee K, S y V; reputación R; presión comercial P; horas disponibles T; y una agenda de personas a las que puede contactar. K, S y V pertenecen a [0,1]. R empieza en 0,50. El emprendedor no conoce el ajuste ni la necesidad verdaderos antes del diagnóstico. El programa sí los conserva para calcular la experiencia y evaluar errores.

### 3.2 Clientes potenciales

Cada persona tiene un identificador estable de 0 a 499 y pertenece a una comunidad de 100 personas. Se generan independientemente, como simplificación inicial:

| Atributo | Distribución inicial | Uso |
|---|---|---|
| Necesidad n | Uniforme [0,1] | Intensidad de demanda y valor de uso |
| Ajuste verdadero f | Uniforme [0,1] | Correspondencia cliente–oferta |
| Sensibilidad al riesgo r | Uniforme [0,1] | Decisión de compra |
| Sensibilidad al precio z | Uniforme [0,1] | Carga de precio percibida |
| Confianza individual τ | Uniforme [0,30; 0,70] | Conversación y compra; cambia con WOM recibido |

La carga de precio es B = 0,40 × (0,50 + z), por tanto B pertenece a [0,20; 0,60]. El precio de 0,40 es una magnitud normalizada, no una cantidad en pesos ni una valoración empírica.

Las variables dinámicas incluyen conocimiento de la oferta, acceso desde la agenda, intentos de contacto acumulados, última compra, número de compras, última satisfacción, historial de WOM y seguimiento pendiente. Los identificadores de personas y vínculos son idénticos entre perfiles emparejados.

### 3.3 Red social y acceso comercial

Se genera una red no dirigida, sin autoenlaces ni enlaces duplicados. Para cada pareja de personas se realiza un sorteo independiente:

- Probabilidad de enlace dentro de una comunidad: 0,06.
- Probabilidad de enlace entre comunidades: 0,003.
- Confianza del vínculo w: uniforme [0,30; 0,90], fija durante la corrida.

La red permanece estable. Se registran componentes, proporción del componente mayor, grado medio, agrupamiento y modularidad respecto de las cinco comunidades asignadas. La configuración no garantiza conectividad total: se conservan y documentan las realizaciones desconectadas, sin seleccionar redes por sus resultados comerciales.

La agenda inicial contiene 40 personas, seleccionadas sin reemplazo: ocho por comunidad. Estas personas conocen la oferta desde el inicio. Las demás no la conocen. El emprendedor se representa fuera de la red de clientes; la agenda no agrega enlaces sociales.

Una persona puede entrar en la agenda posteriormente mediante un referido positivo con consentimiento simulado. Recibir WOM negativo puede aumentar conocimiento de la oferta, pero no concede al emprendedor acceso a sus datos. La reputación, por sí sola, nunca crea contactos ni compras.

## 4. Perfiles y comparación justa

| Identificador | Descripción de la guía | K | S | V |
|---|---|---:|---:|---:|
| P1 | Referencia de capacidades bajas | 0,30 | 0,30 | 0,30 |
| P2 | Especialista en conocimiento | 0,80 | 0,30 | 0,30 |
| P3 | Persuasor social | 0,30 | 0,80 | 0,30 |
| P4 | Orientación responsable predominante | 0,30 | 0,30 | 0,80 |
| P5 | Conocimiento y habilidades altos | 0,80 | 0,80 | 0,30 |
| P6 | Conocimiento y orientación responsable altos | 0,80 | 0,30 | 0,80 |
| P7 | Habilidades y orientación responsable altas | 0,30 | 0,80 | 0,80 |
| P8 | Tres capacidades altas | 0,80 | 0,80 | 0,80 |

Cada bloque de réplica comparte red, atributos del mercado, agenda inicial, precio, calidad, complejidad, tiempo y sorteos exógenos. Solo cambian las capacidades y sus consecuencias expresamente descritas.

**Límite de interpretación:** P8 dispone de más capacidades totales que P2, P3 o P4. Este factorial no demuestra que una inversión equilibrada sea más eficiente que una especializada. Esa conclusión necesitaría comparar asignaciones con el mismo presupuesto y una función de costes. Tampoco se introduce una bonificación directa por pertenecer a P8.

## 5. Estados y memoria

Se mantienen tres dimensiones separadas:

1. **Conocimiento:** desconoce o conoce la oferta. Una vez informada, la persona conserva ese conocimiento.
2. **Relación:** nunca compró, activa o inactiva. Al cierre del mes t, está activa si compró en t, t−1 o t−2. Quien compró antes y no cumple esa condición está inactiva y puede reactivarse.
3. **Experiencia más reciente:** insatisfecha si s < 0,40; neutral si 0,40 ≤ s < 0,60; satisfecha si s ≥ 0,60. Antes de comprar, satisfacción y experiencia son ausentes, no cero.

«Prospecto» designa una conversación en curso, no un estado permanente. No se añade una salida definitiva del mercado: la inactividad representa ausencia reciente de compra, sin inferir abandono psicológico.

```mermaid
flowchart TD
    U["Desconoce la oferta"] -->|"WOM recibido"| A["Conoce la oferta"]
    A -->|"Agenda y conversación"| P["Prospecto"]
    P -->|"Compra y entrega"| C["Cliente activo"]
    P -->|"Sin compra"| A
    C -->|"Sin compra en tres meses"| I["Cliente inactivo"]
    I -->|"Nueva compra"| C
    C -->|"Recompra"| C
```

El diagrama resume la relación comercial. La condición de acceso por agenda y las etiquetas de experiencia se conservan en variables independientes.

## 6. Reglas operativas

Se define clip(x) = min(1, max(0, x)) y L(x) = 1 / (1 + exp(−x)). U representa un sorteo uniforme [0,1) asignado previamente a una persona, mes y proceso. Cada Bernoulli se resuelve como U < probabilidad. Los coeficientes de esta sección son supuestos nuevos de la v0.1.

### 6.1 Tiempo y orden de atención

Cada mes empieza con 40 horas. No se acumula tiempo no utilizado. Los costes son:

| Actividad | Horas |
|---|---:|
| Intento de contacto | 0,25 / (0,50 + S) |
| Diagnóstico tras conversación | 0,50 |
| Comunicación de oferta y decisión de compra | 0,25 |
| Entrega de una compra aceptada | 1,00 |
| Seguimiento | 0,25 / (0,50 + S) |
| Intento de recuperación | 0,50 |

Primero se atienden los seguimientos elegibles del mes anterior. Después se contacta a clientes activos al cierre anterior y, finalmente, a las demás personas de la agenda. Dentro de cada grupo se usa una prioridad aleatoria preasignada, con identificador como desempate. Cada persona recibe como máximo un intento comercial al mes, además de su posible seguimiento.

Antes de cada actividad se comprueba su coste. Si no puede pagarse, se registra la actividad bloqueada y se continúa con la siguiente elegible. No se gasta tiempo en actividades no iniciadas. Para presentar una oferta deben quedar 1,25 horas: 0,25 para comunicarla y 1,00 reservada para entrega. Si no hay compra, la reserva de entrega queda disponible. No hay pedidos pagados pendientes ni entregas parciales.

Los valores altos de S reducen el tiempo de contacto y seguimiento, pero no el de entrega ni mejoran directamente su calidad. Una mayor actividad de recuperación puede reducir el tiempo disponible para nuevas ventas. La prioridad a clientes existentes se probará frente a un orden aleatorio común en sensibilidad.

### 6.2 Contacto y conversación

La selección se realiza únicamente dentro de la agenda. En v0.1 no se ordenan prospectos por ajuste verdadero: sería información que el emprendedor todavía no tiene. La selección informada opera después, mediante diagnóstico y rechazo.

Para una persona i:

**p_conversación = L(−1 + 1,20S + 0,80τᵢ + 0,60R − 0,30Fᵢ)**

donde Fᵢ = min(intentos comerciales anteriores, 5). El intento actual se añade al contador después de calcular esta probabilidad. El seguimiento no incrementa F. La fatiga es un supuesto de saturación que también se desactivará en una condición de sensibilidad.

Se utiliza la reputación y confianza vigentes al inicio del mes. El WOM generado al cierre afectará los contactos desde el mes siguiente.

### 6.3 Diagnóstico y selección

Si hubo conversación y hay tiempo, se estiman necesidad y ajuste:

**σ = 0,05 + 0,35(1−K)**  
**n̂ᵢ = clip[nᵢ + σ(2Uₙ−1)]**  
**f̂ᵢ = clip[fᵢ + σ(2U_f−1)]**

Los sorteos del diagnóstico son independientes entre atributos. Se conserva error absoluto de ambas estimaciones. K reduce la amplitud del error; no garantiza diagnóstico perfecto, ni siquiera cuando K = 1.

Si f̂ < 0,30 o n̂ < 0,10, el emprendedor rechaza la operación con probabilidad V. Si no la rechaza, puede continuar. La regla usa estimaciones; V alto no confiere conocimiento perfecto. Se registra el rechazo y el tiempo de diagnóstico ya consumido.

### 6.4 Mensaje y promesa

La calidad comunicativa es **M = (K+S)/2** y la intensidad persuasiva es **H = S**. Son variables distintas: M representa claridad y relevancia; H, activación comercial.

Con calidad de producto Q, complejidad C y presión comercial P:

**g = 1 − C(1−K)**  
**p_error = 0,02 + 0,18C(1−K)**  
**valor esperado estimado = clip[Q n̂ f̂ g (1−0,225p_error)]**  
**inflación deliberada I = η S(1−V)P**  
**promesa a = clip(valor esperado estimado + I)**

Valores de referencia: Q = 0,80; C = 0,50; P = 0,50; η = 0,35. El factor 0,225 es la pérdida media condicional a error definida en 6.6. El emprendedor usa su eficacia operativa prevista g al formular la oferta; esta capacidad de anticipación es un supuesto explícito.

Se guardan I sin recortar y el aumento efectivo de promesa tras clip. Con V = 1, P = 0 o η = 0 desaparece la inflación deliberada. Aun así, pueden existir promesas incumplidas por errores de diagnóstico, servicio o incertidumbre. Las habilidades altas no generan inflación por sí solas.

### 6.5 Compra, recompra y acceso a capacidad

Tras superar el filtro y disponer de capacidad, la probabilidad de compra es:

**p_compra = n × L(−2 + 1,20f̂ + 0,60M + 0,80H + 1,20a + 0,60τ + 0,40R − B − 0,40r + J)**

J = 0 para quien nunca compró; J = 0,80(s_última−0,50) para compradores anteriores. Una recuperación completada al inicio del mes puede modificar s_última antes de esta decisión. Si n = 0 o f = 0, se fuerza p_compra = 0. Este límite descarta compras sin necesidad o sin ajuste alguno; un ajuste bajo pero positivo aún admite ventas inadecuadas.

El cliente responde a la necesidad propia y a información percibida; el factor de ajuste cero es una condición límite, no acceso general del emprendedor al ajuste verdadero.

Una primera compra aumenta clientes adquiridos. Las compras posteriores son recompras; una recompra de alguien inactivo al cierre anterior es además una reactivación. No se aplica un segundo sorteo independiente de recompra. Todas las compras siguen el mismo procedimiento y consumen entrega.

### 6.6 Entrega, errores y valor

Una vez aceptada la compra se entrega en el mismo mes:

**valor potencial b = Q n f g**

Ocurre un error con probabilidad p_error. Condicional al error, es menor con probabilidad 0,75 y pérdida proporcional ℓ = 0,15; es mayor con probabilidad 0,25 y ℓ = 0,45. Sin error, ℓ = 0.

**valor realizado d = clip[b(1−ℓ)(0,90 + 0,20U_d)]**

La incertidumbre de entrega tiene media multiplicativa uno. Q = 0, n = 0 o f = 0 implica d = 0. S y V no entran directamente en la calidad de entrega. La restricción de capacidad opera mediante tiempo: v0.1 no agrega una penalización adicional por sobrecarga ni permite vender por encima de la capacidad.

### 6.7 Brecha y satisfacción

**brecha e = a−d**  
**s inicial = clip[0,50 + 0,40d − 0,80max(e,0) + 0,20max(−e,0) − 0,10B]**

Se conserva el signo: e > 0 es incumplimiento de expectativas; e < 0, valor superior a lo prometido. Promesa igual a entrega implica e = 0, pero no satisfacción máxima: también cuentan valor y carga de precio.

Una venta no garantiza satisfacción ni WOM positivo. Las constantes y umbrales se tratarán como supuestos sujetos a sensibilidad.

### 6.8 Seguimiento y recuperación

Cada transacción genera una única oportunidad de seguimiento en el mes siguiente. La probabilidad de intentarlo es **0,20 + 0,60V**. Solo se realiza si hay tiempo. Las oportunidades omitidas o bloqueadas expiran al terminar ese mes; no se forma una cola acumulativa.

El seguimiento identifica problemas; no añade satisfacción automáticamente. Es elegible para recuperación una transacción con s inicial < 0,40 y que además tenga error de servicio o brecha e > 0,20. Una vez realizado el seguimiento, se intenta recuperar con probabilidad V, sujeto a 0,50 horas disponibles. El coste se paga tanto si funciona como si falla.

**p_éxito de recuperación = 0,25 + 0,65K**  
Si tiene éxito: **s posterior = min(0,60; s inicial + 0,20K)**. Si falla o no se intenta, conserva s inicial. Se permite una sola recuperación por transacción.

Esta regla representa respuesta y apoyo parcial, no una nueva entrega monetaria. No reescribe valor, promesa, brecha, evaluación inicial ni WOM histórico. Cambia la satisfacción vigente y permite actualizar la evaluación registrada. Las mejoras por recuperación se reportan separadas del valor inicialmente entregado.

### 6.9 WOM, recomendación limitada y referidos

Cada compra inicia un episodio de WOM. Reemplaza el episodio vigente de esa persona, sin acumular presupuestos: energía E = 1, máximo tres mensajes y conjunto de destinatarios del episodio inicialmente vacío. La satisfacción usada es la vigente de esa transacción, incluida una recuperación si ya ocurrió.

Cada mes, después de las entregas:

1. Se elige uniformemente un vecino aún no contactado durante el episodio. Si no existe o ya se enviaron tres mensajes, no se emite.
2. Si s ≥ 0,60, p_positivo = E × s × w. Si s < 0,40, p_negativo = E × (1−s) × w. Para satisfacción neutral ambas probabilidades son cero. Solo puede emitirse un mensaje por persona y mes.
3. Al emitir, se descuenta un mensaje disponible y se registra el destinatario. Positivo y negativo son mutuamente excluyentes en esa emisión.
4. Al cierre del mes, E se multiplica por 0,80, se haya emitido o no. Una nueva compra reinicia energía y presupuesto; no transmite experiencias ajenas como si fueran propias.

El receptor conoce la oferta al recibir cualquiera de los signos. Cada mensaje positivo aumenta su confianza en 0,10w; cada negativo la reduce en 0,15w. Se suman todos los incrementos del mes y se aplica clip una sola vez, evitando dependencia del orden de procesamiento.

Un mensaje positivo a alguien fuera de la agenda genera un referido con consentimiento con probabilidad 0,50. Si acepta, entra en la agenda para el mes siguiente. Se conserva el primer evento que le dio acceso; empates se resuelven por identificador del emisor. Un mensaje negativo nunca incorpora a una persona a la agenda.

La adquisición «por referido» significa primera compra de una persona cuyo acceso a la agenda se originó en ese evento. No equivale a probar causalidad exclusiva del WOM. Se registra también exposición previa positiva y negativa. Con WOM desactivado no cambian confianza, agenda ni conocimiento por esta vía.

### 6.10 Reputación

Se mantiene un registro de la evaluación más reciente de cada comprador. Una recompra reemplaza su evaluación anterior; una recuperación corrige la correspondiente a la experiencia todavía vigente. No se cuenta al mismo cliente como varias personas.

Al cierre del mes:

**R = [10 × 0,50 + Σ(wᵢ × sᵢ)] / [10 + Σwᵢ]**

La suma cubre personas que han comprado alguna vez. wᵢ = ω si su satisfacción vigente es menor que 0,40; wᵢ = 1 en otro caso. En referencia, ω = 1; en sensibilidad, ω = 2. Sin evaluaciones, R = 0,50. Se conserva la evaluación de clientes inactivos.

La reputación representa una valoración pública agregada accesible a quienes ya conocen la oferta. Se actualiza desde experiencias, sin premio directo por K, S o V. Se guardan el valor anterior, los cambios de evaluaciones y el valor posterior; los mensajes WOM no se suman otra vez como evaluaciones independientes.

## 7. Secuencia mensual obligatoria

| Paso | Operación |
|---:|---|
| 1 | Cargar reputación, confianza, agenda y estados del cierre anterior; restaurar T = 40. |
| 2 | Procesar seguimientos y recuperaciones de transacciones del mes anterior, en orden aleatorio preasignado. |
| 3 | Ordenar contactos: activos al cierre anterior y después los demás integrantes de la agenda. |
| 4 | Para cada contacto elegible, ejecutar intento, conversación, diagnóstico, filtro, promesa, compra y entrega; comprobar tiempo en cada fase. |
| 5 | Calcular brechas y satisfacción de las nuevas compras, crear episodios WOM y registrar seguimientos pendientes. |
| 6 | Generar mensajes WOM desde experiencias disponibles, acumular efectos en receptores y preparar agenda del mes siguiente. |
| 7 | Actualizar una vez la reputación con las evaluaciones vigentes; cerrar estados activos/inactivos. |
| 8 | Exportar indicadores, actividades, restricciones de capacidad y eventos. |

No se ejecutan cascadas completas de adquisición dentro del mismo mes. Una compra puede emitir WOM ese mes, pero sus nuevos referidos solo pueden ser contactados en el siguiente. El paso 60 finaliza tras exportar; los seguimientos pendientes del mes 61 se contabilizan como pendientes, sin inventar sus resultados.

## 8. Indicadores y reglas de agregación

| Resultado | Definición operativa |
|---|---|
| Clientes adquiridos | Personas distintas que compran por primera vez; máximo 500 |
| Transacciones | Primeras compras más recompras; pueden superar 500 en 60 meses |
| Clientes activos | Personas con compra en el mes de cierre o los dos meses anteriores |
| Actividad de cohorte a 12 meses | Proporción de adquiridos en mes m activos en m+12; solo cohortes m ≤ 48; no equivale a retención ininterrumpida |
| Conversión | Compras / ofertas presentadas; denominador cero → ausente |
| Ventas de ajuste bajo | Compras con f < 0,30; ajuste intermedio 0,30 ≤ f < 0,60; alto f ≥ 0,60 |
| Valor acumulado | Suma de d por transacción, en unidades ilustrativas; no es ingreso ni beneficio |
| Brecha media | Promedio de e entre transacciones; también proporción e > 0 y e > 0,20 |
| Satisfacción inicial | Media por transacción antes de recuperación |
| Satisfacción vigente | Media de la última satisfacción entre clientes activos; ausente si no existen |
| WOM | Mensajes emitidos positivos y negativos por separado; neto = positivos − negativos |
| Alcance | Personas únicas informadas y comunidades con al menos una primera compra |
| Adquisición por referido | Primeras compras con origen de acceso «referido», según 6.9 |
| Uso de capacidad | Horas por actividad, total, remanente y decisiones bloqueadas |

Se reportan ventanas 1–12, 13–36 y 37–60. Los totales de transacciones usan sumas; los estados usan valores al cierre; las medias indican siempre unidad y denominador. La continuidad mensual y la reactivación se describen separadamente para no confundirlas con retención ininterrumpida. Las compras sin seguimiento completado no reciben recuperación cero como si hubiese fallado: se conserva su motivo específico.

Dos indicadores secundarios ilustrativos se calculan desde datos mensuales, sin controlar la dinámica:

- **Declive reputacional persistente:** al menos seis meses consecutivos con R < 0,30 y, dentro de esa ventana, WOM negativo total mayor que positivo y menos clientes activos al cierre que en el mes anterior al inicio. El primer mes evaluable es el 6; activos en mes 0 = 0. Se reportan por separado sus componentes y evolución de conversión. Sustituye la condición de caída estricta mensual de conversión de la guía, que puede ser indefinida con denominadores cero.
- **Crecimiento sostenido dentro del modelo:** ventana de doce meses con R ≥ 0,50 y satisfacción vigente ≥ 0,60 en todos sus meses; clientes activos nunca decrecientes y aumento neto positivo; WOM positivo total mayor que negativo; y al menos una adquisición por referido en la ventana. Si falta satisfacción en algún mes, no cumple. No se exige beneficio porque v0.1 no modela costes monetarios.

No cumplir estos indicadores no equivale automáticamente a fracaso. En un mercado finito puede haber saturación y estabilidad. Se publican trayectorias y componentes, evitando convertir umbrales arbitrarios en conclusiones universales de sostenibilidad.

## 9. Parámetros, trazabilidad y supuestos

| Grupo | Referencia | Procedencia |
|---|---|---|
| Tamaño, comunidades y horizonte | 500; 5; 60 meses | Guía adjunta |
| Tiempo y contactos iniciales | 40 h/mes; 40 contactos | Guía: 40 h y rango de 30–50 contactos |
| Capacidades | Bajo 0,30; alto 0,80 | Guía adjunta |
| Complejidad | 0,20; 0,50; 0,80 | Guía adjunta; 0,50 es referencia |
| Red y atributos | Distribuciones de sección 3 | Supuestos nuevos |
| Calidad, presión y precio | 0,80; 0,50; 0,40 | Supuestos nuevos |
| Tiempos y coeficientes conductuales | Sección 6 | Supuestos nuevos |
| Ventana de actividad | Tres meses | Supuesto nuevo |
| Umbrales de experiencia, WOM y recuperación | Sección 6 | Supuestos nuevos |
| Indicadores de trayectorias | Sección 8 | Adaptaciones explícitas de la guía |

Todos los números, incluidos interceptos, pendientes, costes, umbrales y pesos, se guardarán como parámetros con nombre. El archivo de configuración incluirá unidades, dominio permitido, valor, mecanismo, procedencia y motivo. No se esconderán constantes en el código. Se rechazará cualquier configuración con probabilidades inválidas, valores fuera de dominio, costes negativos o comunidades incompatibles con N.

La incertidumbre aleatoria de una corrida y la incertidumbre sobre estos supuestos son distintas. Aumentar réplicas reduce la primera; no valida empíricamente los parámetros.

## 10. Aleatoriedad y reproducción

Se separan semillas de red, atributos del mercado y comportamiento. Para una réplica r se propone: seed_red = 100000+r; seed_mercado = 200000+r; seed_comportamiento = 300000+r. Ninguna depende del perfil.

Se generarán previamente los sorteos conductuales por mes, persona y proceso, en un orden fijo documentado, incluso cuando una acción no ocurra. Incluirán prioridad, conversación, dos errores de diagnóstico, rechazo, compra, error y severidad de entrega, variación de valor, seguimiento, intento y éxito de recuperación, selección de destinatario, emisión WOM y consentimiento. No se consumirá una única secuencia condicional cuya posición cambie al rechazar una venta.

Para seleccionar destinatario se usa el sorteo asignado y la lista elegible ordenada por identificador. Si esa lista difiere entre perfiles, el destinatario puede cambiar legítimamente. Compartir números aleatorios no obliga a que las trayectorias sean iguales.

Cada corrida conservará identificador, réplica, perfil, escenario, tres semillas, versión del modelo, versión del entorno, configuración completa, fecha, estado de terminación y huella SHA-256 de configuración y código. Se exportan red y atributos iniciales una vez por réplica. La reproducción exacta exige el mismo motor y versión; no se promete identidad numérica entre implementaciones distintas.

NetLogo será el motor inicial previsto por la guía; Python o R servirán para preparar, comprobar y analizar archivos. La versión concreta se registrará al instalar y verificar el entorno. Una migración de motor exigiría documentar el cambio y contrastar casos deterministas.

## 11. Pruebas de verificación y criterios de aceptación

Estas son pruebas de la implementación. No se considerará un fallo que un perfil especializado supere a P8 o que no aparezca complementariedad agregada.

| Prueba | Resultado exigido |
|---|---|
| V01. Inicialización | 500 identificadores únicos, cinco grupos de 100, 40 contactos con ocho por grupo, atributos en dominio y ausencia de autoenlaces o duplicados |
| V02. Emparejamiento | Red, atributos, agenda, configuración no focal y tablas de sorteos idénticos entre perfiles de una réplica |
| V03. Reproducción | Mismas semillas, código, configuración y entorno producen los mismos datos científicos; se excluyen fecha y duración de ejecución |
| V04. Perfiles iguales | Al fijar el mismo K, S y V bajo etiquetas distintas, las salidas emparejadas son idénticas |
| V05. Conservación de tiempo | Horas usadas ≤ T, remanente no negativo y suma por actividades igual al total; tolerancia numérica 10⁻⁹ |
| V06. Tiempo cero | Con T = 0 no hay contactos pagados, entregas, seguimientos ni recuperación; sin historial inicial tampoco hay WOM |
| V07. Capacidad | Cada compra tiene exactamente una entrega y su coste; no existen ventas aceptadas sin reserva suficiente |
| V08. Demanda límite | n = 0 o f = 0 para todo el mercado implica cero compras; Q = 0 implica valor realizado cero, aunque aún podrían ocurrir compras |
| V09. Brecha | Casos manuales a = d, a > d y a < d producen brecha cero, positiva y negativa, respectivamente |
| V10. Dominios | Probabilidades, confianza, reputación, valor y satisfacción permanecen en [0,1]; no hay ausentes convertidos indebidamente en cero |
| V11. Diagnóstico | Para un mismo sorteo, aumentar K no incrementa el error absoluto de n̂ o f̂; nunca se usa f verdadero en el filtro del emprendedor |
| V12. Habilidades | Con todo lo demás fijo, aumentar S reduce el coste de contacto y aumenta p_conversación; no modifica la ecuación de entrega |
| V13. Promesas | V = 1, P = 0 o η = 0 elimina I; clip no se confunde con inflación efectiva; pueden persistir errores involuntarios |
| V14. Complejidad | Con C = 0, g = 1 y p_error = 0,02 para cualquier K. Esto prueba el submodelo de entrega, no igualdad de resultados globales |
| V15. Seguimiento | Solo se atienden transacciones del mes anterior, una vez, con coste y expiración documentados |
| V16. Recuperación | Sin problema elegible no se recupera; un intento consume tiempo; éxito respeta fórmula y límite, sin alterar eventos históricos |
| V17. WOM desactivado | Cero mensajes, referidos y cambios de confianza por WOM; reputación puede cambiar por experiencias de compradores directos |
| V18. Contabilidad WOM | Una emisión máxima por persona y mes, tres por episodio, destinatarios vecinos y sin repetición en el episodio; neutral no emite |
| V19. Sin red social | Cero enlaces implica cero WOM; siguen siendo posibles compras de los contactos iniciales |
| V20. Reputación | Casos calculados a mano coinciden con la fórmula; recompra reemplaza una evaluación; sin evaluaciones permanece R = 0,50 |
| V21. Secuencia | Referidos generados en t no se contactan antes de t+1; no hay más de una compra por persona y mes |
| V22. Agregación | Primeras compras = personas distintas adquiridas; compras = primeras + recompras; cada indicador identifica denominador |
| V23. Sin actividad | Medias sin observaciones son ausentes, y los indicadores de crecimiento no se activan por ausencia de clientes |
| V24. Cierre | Seguimientos pendientes al terminar mes 60 quedan registrados; no se ejecuta un mes adicional oculto |

Se usarán pequeños casos deterministas para cálculos y secuencias, además de condiciones extremas. Las pruebas locales de monotonicidad mantienen fijos los otros argumentos. Las hipótesis sobre ventas, WOM, compensación entre capacidades o ventaja temporal se evalúan con experimentos y pueden resultar falsas.

Antes del piloto deben pasar todas las pruebas aplicables al modelo completo, revisarse trazas individuales y comprobarse que el programa exporta lo que realmente ejecuta. La revisión conceptual por profesores se documentará como revisión de supuestos, sin denominarla calibración ni validación empírica.

## 12. Experimentos previstos

| Etapa | Diseño | Uso |
|---|---|---|
| Depuración | Casos deterministas y condiciones extremas | Verificar módulos y contabilidad |
| Piloto | 8 perfiles × 10 réplicas emparejadas = 80 corridas; C = 0,50 | Detectar errores, saturación, mecanismos inactivos y coste computacional |
| Factorial principal | 8 × 100 = 800 corridas; C = 0,50 | Estimar efectos e interacciones bajo la referencia |
| Complejidad | 3 niveles × 8 × 100 = 2400 corridas en total | Comparar límites de los mecanismos |
| Sensibilidad | Diseño por etapas tras revisar el piloto | Evaluar dependencia de parámetros y formas funcionales |

El nivel C = 0,50 del experimento de complejidad será exactamente el factorial principal. Por tanto, se añaden 1600 corridas, no se duplican las 800. Los resultados piloto no se cuentan como corridas principales; se propone r = 1…10 para piloto y r = 1001…1100 para experimentos principales, compartidas entre perfiles y complejidades.

Las 100 réplicas por celda son el punto de partida de la guía, no una garantía de precisión. Se reportará error Monte Carlo; por ejemplo, el error estándar máximo de una proporción con 100 réplicas independientes es 0,05. Una ampliación deberá aplicarse con una regla común y documentada, sin añadir corridas selectivamente hasta obtener el orden esperado.

El piloto no se utilizará para ajustar parámetros hasta que aparezca la superioridad de un perfil. Los cambios se justificarán por errores, incoherencias, mecanismos sin oportunidad de operar o análisis explícito de supuestos, y darán lugar a una nueva versión.

### Sensibilidad mínima prevista

Primero se modifica un supuesto a la vez, manteniendo réplicas emparejadas:

- Niveles de capacidad: (0,20; 0,70) y (0,40; 0,90), además de (0,30; 0,80).
- Mensaje: M = K×S frente a M = (K+S)/2. Esta comparación cambia interacción y nivel del mensaje; no se interpretará como una prueba aislada de complementariedad.
- Promesas: η = 0; 0,175; 0,35 y 0,70; presión P = 0; 0,50 y 1.
- Satisfacción: penalización de brecha positiva 0,40; 0,80 y 1,20; alternativa simétrica s = clip(0,50 + 0,40d − 0,50e − 0,10B).
- Recuperación: mejora máxima por K de 0; 0,10K y 0,20K; sin recuperación como ablación.
- Reputación: ω = 1 o 2; peso inicial 5, 10 o 20; R inicial 0,30; 0,50 o 0,70.
- WOM: desactivado; presupuesto de 1, 3 o 5 mensajes; decaimiento 0,60; 0,80 o 0,95.
- Recursos: T = 20; 40 o 80 horas; prioridad comercial aleatoria sin privilegiar clientes activos; fatiga desactivada.
- Demanda y calidad: Q = 0,50; 0,80 o 1; sustituir necesidad uniforme por n = U² —menor necesidad— o n = √U —mayor necesidad—, conservando U emparejado.
- Umbrales y horizonte: variar actividad a 2 o 6 meses, reputación de declive a 0,20 o 0,40, satisfacción para crecimiento a 0,50 o 0,70 y horizonte a 36 o 120 meses.

Se seleccionará y documentará el número de réplicas de sensibilidad después de medir duración y variabilidad en el piloto. Esta cantidad pendiente no modifica las reglas del modelo. No se realizará el producto cartesiano de todas las alternativas sin revisar antes su coste.

## 13. Datos, análisis y archivos

Se exportarán CSV UTF-8 con punto decimal, identificadores estables y ausentes vacíos, acompañados de un diccionario. Los archivos de configuración podrán usar JSON. Cada tabla incluirá run_id, scenario_id, profile_id, replication_id y versión.

| Archivo previsto | Unidad y campos principales |
|---|---|
| `runs.csv` | Una corrida: semillas, parámetros, versiones, huellas, inicio, estado y duración |
| `network_edges.csv` | Una pareja por réplica: extremos, comunidades y confianza del vínculo |
| `market_initial.csv` | Persona por réplica: atributos y pertenencia a agenda inicial |
| `monthly.csv` | Corrida–mes: actividad, ventas, clientes activos, WOM, R, valor, satisfacción y horas |
| `interactions.csv` | Intento comercial: etapa alcanzada, estimaciones, promesa, probabilidades, resultado y bloqueo |
| `transactions.csv` | Compra: primera/recompra/reactivación, valor, error, brecha, satisfacción y origen de acceso |
| `service_events.csv` | Seguimiento/recuperación: transacción de origen, elegibilidad, resultado, coste y satisfacción antes/después |
| `wom_events.csv` | Mensaje: emisor, receptor, transacción, signo, confianza y consentimiento |
| `customer_month.csv` | Persona–mes: relación, última compra, satisfacción vigente, energía y presupuesto WOM |
| `reputation_events.csv` | Cambio de evaluación individual: valor reemplazado/nuevo, peso y transacción; R mensual en `monthly.csv` |
| `summary.csv` | Corrida: ventanas, resultados finales, actividad de cohortes e indicadores secundarios |

En el piloto se conservarán todas las trazas. Para experimentos grandes podrá reducirse la exportación de sorteos o estados intermedios, con decisión documentada, manteniendo información suficiente para reconstruir cualquier corrida.

El análisis tratará la réplica completa como unidad independiente. Ni los 500 clientes ni los 60 meses son 500 o 60 réplicas independientes. Se estimarán contrastes factoriales con K, S y V codificados −1/+1, interacciones dobles y triple, usando el emparejamiento por réplica. Los intervalos se calcularán mediante remuestreo de bloques completos de réplica —2000 remuestreos, semilla de análisis 410001—, conservando todos los perfiles de cada bloque. Se presentarán magnitudes, medias, medianas y trayectorias, además de la incertidumbre Monte Carlo.

Los intervalos describen variabilidad de simulación bajo supuestos fijados, no incertidumbre sobre una población real. Las realizaciones explosivas, estancadas o colapsadas permanecen en el análisis principal. Una exclusión solo procede por fallo técnico identificado, con motivo registrado y nueva ejecución del mismo bloque cuando corresponda.

Ubicación en las carpetas ya creadas:

- `02_Especificacion_del_modelo`: esta especificación, protocolo ODD y diccionario de parámetros.
- `03_Codigo`: modelo, scripts de ejecución, exportación y análisis.
- `04_Verificacion_y_pruebas`: casos, resultados, errores y trazas revisadas.
- `05_Diseno_experimental`: configuraciones, semillas y registro de escenarios.
- `06_Resultados/01_Piloto`, `02_Factorial`, `03_Complejidad` y `04_Sensibilidad_y_robustez`: salidas identificadas por versión y corrida.
- `07_Analisis_figuras_y_tablas`: datos derivados y materiales del manuscrito; los archivos brutos se conservan sin sobrescribir.
- `09_Paquete_reproducible`: versión cerrada con instrucciones y dependencias.

## 14. Orden de implementación y siguiente entregable

| Módulo | Contenido | Condición de cierre |
|---|---|---|
| M1 | Red, mercado, agenda, perfiles y aleatoriedad emparejada | Inicialización verificada y métricas de red exportadas |
| M2 | Tiempo, contactos, diagnóstico, filtro y compra | Pruebas de límites, acceso y capacidad superadas |
| M3 | Entrega, satisfacción, seguimiento y recuperación | Casos manuales y trazas coherentes |
| M4 | WOM, referidos, confianza, reputación y recompra | Contabilidad de eventos y secuencia verificadas |
| M5 | Exportación, indicadores y ejecución por lotes | Pruebas completas, reproducción y revisión conceptual registradas |

**Siguiente entregable:** M1 funcionando, acompañado de una configuración de referencia y un informe de verificación de red y mercado. Después se completarán M2–M5 y se ejecutará el piloto de 80 corridas.

El estudiante mantendrá el registro de decisiones, revisará literatura para sustentar o cuestionar mecanismos, comprobará trazas, ejecutará experimentos e interpretará los resultados. Los profesores orientarán el alcance y revisarán supuestos, verificación e interpretación. Las herramientas de asistencia no sustituyen la comprensión y revisión del modelo por el equipo.

## 15. Límites que deben acompañar el manuscrito

Esta versión representa un mercado finito, atributos estáticos, una oferta recurrente, una red fija y mecanismos conductuales simplificados. Los pesos de confianza, el precio normalizado, el acceso mediante referidos y la forma de reputación son decisiones de modelación. Las interacciones observadas dependen de esas reglas y de sus alternativas.

No permitirá afirmar qué personas poseen más valores, cuál es la asignación óptima de un presupuesto real, qué perfil siempre gana ni cómo necesariamente se comportan emprendedores o clientes. Permitirá identificar consecuencias lógicas, interacciones, tensiones entre adquisición y atención, y condiciones bajo las que cambian los resultados simulados.

**Control de cambios:** v0.1 es la primera especificación operativa. Toda modificación de ecuaciones, secuencia, parámetros de referencia o definiciones de indicadores se registrará antes de las nuevas corridas. Los resultados conservarán siempre la versión que los generó.
