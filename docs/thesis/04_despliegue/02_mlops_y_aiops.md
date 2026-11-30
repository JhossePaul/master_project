# 4.2 Sistema de MLOps y AIOps

Un modelo que acierta en un *test* es el principio del trabajo. En un sistema de aprendizaje automático el código del modelo es una parte pequeña, y la deuda técnica se acumula en lo que lo rodea: configuración, datos, monitoreo y dependencias ([Sculley et al., 2015](../05_referencias.md#sculley2015)). De esa parte se ocupa MLOps ([Kreuzberger et al., 2023](../05_referencias.md#kreuzberger2023)). Aquí se le suma AIOps en un sentido acotado, como el conjunto de señales automáticas que vigilan la calidad del modelo y de los datos y avisan a una persona. Esta sección describe cómo se operó RoBERTuito ajustado con la plata de Gemini entre el 25 de octubre de 2026, cuando se cargó en *dev*, y el 28 de noviembre.

## 4.2.1 De la experimentación a producción

El capítulo 3 fijó con evidencia un conjunto de criterios (las reglas de elegibilidad de la sección 3.1.4, el léxico de 151 formas, la temperatura y el umbral de revisión de las secciones 3.1.7 y 3.2.7, el PPI de la sección 3.1.8, la línea base de la deriva de las secciones 3.1.10 y 3.2.10 y el *prompt* de las familias de la sección 3.1.9). Producción tenía que aplicarlos igual que los experimentos, o las cifras del capítulo 3 dejarían de describir el sistema.

La experimentación vive en un proyecto aparte, pensado para probar y descartar, así que llevarla a producción no podía consistir en copiar sus *scripts*. El código de producción tiene tres piezas ([contrato de salidas, implementación](../../contracts/analytics_outputs_v3.md#7-implementación-tabla--modelo--módulo)). Un paquete de contratos define como modelos tipados cada tabla y cada mensaje. Un segundo paquete contiene la lógica pura portada sin cambiar el criterio, con pruebas que comparan cada versión portada con el original, de modo que, si cambia el original, cambia también la portada junto con su prueba. La tercera es una imagen de inferencia con varios comandos (predecir el día, monitorear, entrenar, volver a predecir, promover) que corren como Cloud Run Jobs. Al cargar el modelo en *dev*, las *quality gates* pasaban en las tres piezas; el código de cada una se lista en el [apéndice B](../apendices/b_reproducibilidad.md).

El contrato de salidas fija qué se guarda y con qué reglas ([contrato de salidas, principios](../../contracts/analytics_outputs_v3.md#principios)). Lo que es historia (predicciones, revisiones, políticas, eventos) es de solo inserción, y lo vigente se lee en una vista. Toda fila lleva su versión de modelo, de calibración, de *prompt*, de guía, de reglas y de política, para rastrear cualquier número del portal hasta lo que lo produjo. Se hace una sola inferencia por texto único, identificado por el SHA-256 del texto sanitizado, y se propaga a las reseñas que lo comparten; el histórico tiene 1 429 675 textos únicos. Las tablas no copian texto, se particionan por mes y se agrupan por banco, y su esquema se deriva de los modelos de contratos, así que contrato y tabla no pueden divergir.

Una restricción ordena lo demás: la inferencia es *batch* e incremental sobre BigQuery, en Jobs de CPU, sin *endpoints* de Vertex AI. Un *endpoint* cobra por estar encendido, mientras que un *job* de minutos al día cabe en la capa gratuita. El precio es la latencia, porque una reseña tiene predicción al día siguiente, lo que basta para un indicador que se lee por día y por mes.

## 4.2.2 Inferencia

El PPI y el *gap* en estrellas de la sección 3.1.8 necesitan una predicción calibrada para cada reseña elegible del histórico, y las series diarias necesitan que las reseñas nuevas la tengan al día siguiente. La inferencia resuelve las dos cosas con tres rutas: el *backfill* del histórico, el *re-scoring* cuando cambia el modelo y el *delta* diario.

Predecir el corpus en CPU habría tomado unas 17 horas en Cloud Run; en la GPU gratuita de Kaggle, minutos ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Por eso el *backfill* se hizo en Kaggle durante la experimentación, a unos 4 000 textos por segundo ([Model Card, sección 3](../../governance/model_card.md#3-métricas)), y los textos sanitizados únicos se subieron a un *dataset* privado, fuera del perímetro de GCP, con su clave y sin id de reseña, banco, fecha ni estrellas. Fue un riesgo aceptado por el autor, con el criterio de priorizar el tiempo de ejecución y dimensionado por la medición de nombres de la sección 4.1.3; la copia se borró el 23 de octubre de 2026 ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Las predicciones se cargaron en BigQuery el 25 de octubre desde un equipo local, con unos 2.65 millones de filas de sentimiento, unas 700 000 de familias y algo más de un millón de asignaciones de tópicos (artefactos en el [apéndice B](../apendices/b_reproducibilidad.md)).

Un modelo nuevo debe volver a predecir el histórico antes de usarse, y para no repetir la carga manual un Job de *re-scoring* lo hace todo desde GCP. Exporta los textos, sube a Kaggle un *dataset* privado por corrida con los identificadores de *tokens* y los pesos, lanza el *kernel* de GPU, carga el resultado en BigQuery, lo verifica y borra el *dataset*; la credencial de Kaggle se guarda en Secret Manager ([Model Card, sección 6](../../governance/model_card.md#6-producción-y-ciclo-de-vida); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md)). La única corrida real, el 26 de octubre de 2026, tardó unos 22 minutos y escribió una predicción nueva para todo el histórico, que queda oculta hasta una eventual promoción. Enviar identificadores de *tokens* en vez de texto no reduce la exposición, porque con el tokenizador público los identificadores vuelven a ser texto. Es el mismo riesgo aceptado.

Una hora después de la sanitización, el Job del *delta* predice lo que llegó, en pasos en serie y con un solo modelo en memoria a la vez. Primero aplica la elegibilidad y predice el sentimiento con RoBERTuito en una vCPU. Después envía a Gemini, en Vertex AI dentro del proyecto, solo las negativas que nunca tuvieron familias. Luego calcula los *embeddings* de MiniLM y asigna tópicos a las cláusulas nuevas, y al final crea los casos de revisión de baja confianza y precalcula su explicación, que se consulta en el Explorador del portal (sección 4.2.6). Si quedan negativas sin tópico, lanza otro Job que las asigna con los vectores de cláusulas ya guardados, sin que el texto salga de GCP ([contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación)). La figura 4.2 muestra el flujo diario y el monitor semanal.

<!-- figura: fig4_02_flujo_diario -->
**Figura 4.2.** Flujo diario de inferencia y monitoreo semanal.

```mermaid
flowchart TB
  TDS[("BigQuery<br/>reseñas sanitizadas (TDS)")]
  SCH3["Cloud Scheduler<br/>delta diario 09:30"]
  DELTA["Cloud Run Job: delta<br/>1 vCPU, 4 GiB"]
  GEM["Vertex AI<br/>Gemini"]
  ART[("GCS ml_artifacts/<br/>pesos y modelo de tópicos")]
  PRED[("predicciones, familias,<br/>tópicos y embeddings")]
  HITL[("casos de revisión humana<br/>y explicaciones")]
  TBF["Cloud Run Job<br/>backfill de tópicos"]
  RUNS[("registro de corridas")]
  SCH4["Cloud Scheduler<br/>monitor, lunes 10:30"]
  MON["Cloud Run Job: monitor"]
  MET[("deriva, alertas,<br/>calidad y KPI con PPI")]
  T1["Pub/Sub<br/>alertas de deriva"]
  T2["Pub/Sub<br/>calidad del modelo"]
  CM["Cloud Monitoring<br/>correo"]
  API["Cloud Run<br/>API y portal"]

  SCH3 --> DELTA
  TDS -->|"reseñas sin predicción"| DELTA
  ART --> DELTA
  DELTA -->|"solo negativas sin familias"| GEM
  DELTA --> PRED
  DELTA -->|"casos de baja confianza"| HITL
  DELTA --> RUNS
  DELTA -->|"negativas sin tópico"| TBF
  TBF --> PRED
  SCH4 --> MON
  PRED --> MON
  HITL --> MON
  MON --> MET
  MON -->|"muestra a ciegas"| HITL
  MON --> T1
  MON --> T2
  T1 --> CM
  T2 --> CM
  MET --> API
  PRED --> API
```

*Cómo leerla:* el *delta* solo predice y escribe; las alertas las emite el monitor de los lunes, y los avisos salen por Pub/Sub sin texto hacia un correo.
*Fuente:* [contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación) y [Model Card, sección 6](../../governance/model_card.md#6-producción-y-ciclo-de-vida); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

La primera ejecución, el 25 de octubre de 2026, mostró que las pruebas locales no cubrían ni la sintaxis de BigQuery real ni el consumo de memoria al cargar los modelos uno tras otro; por eso el Job corre con 4 GiB ([lección A.6](../apendices/a_lecciones_operacion.md#a6-el-primer-delta-diario)). La primera corrida programada, el 26 de octubre, tardó menos de siete minutos para 556 reseñas nuevas, con un pico de memoria cercano a 1.9 GiB y poco más de 0.01 USD de Gemini. Desde entonces el *delta* corrió cada día sin intervención hasta el corte del reporte; la única falla del periodo la cubrió el reintento automático del mismo día, sin dejar un hueco de predicciones.

Una decisión de presupuesto deja un hueco declarado: Gemini solo etiqueta lo que nunca etiquetó. Si cambia el *prompt* de las familias, el histórico no se re-etiqueta salvo con un *backfill* que costó 60.61 USD en los experimentos y que exige aprobación y tope. Sin él, la serie mezclaría dos *prompts* ([informe de temas por día, familias con Gemini](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)).

## 4.2.3 Ciclo de vida del modelo

La sección 3.1.6 eligió el modelo con un *bootstrap* pareado y una regla de decisión fijada antes de mirar el *test*, y la sección 3.1.10 definió el κ trimestral como la señal de reentrenamiento. El ciclo de vida lleva esos dos criterios a la operación: un modelo nuevo solo reemplaza al vigente si pasa una regla equivalente, y solo se entrena cuando la señal lo pide.

Cada versión se registra en Vertex AI Model Registry, con sus pesos en GCS, y un alias de producción señala la vigente; el registro se usa para nombrar versiones y no sirve predicciones. El *delta* lee una tabla de versiones en BigQuery donde cada cambio de estado (candidata, promovida, retirada) es una fila nueva ([contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación)).

El orden es registrar, volver a predecir y promover, porque promover antes del *re-scoring* dejaría vacío el *cockpit*, el tablero de agregados del portal (sección 4.2.6). La regla de promoción compara candidata y vigente en el oro *dev* con la diferencia pareada en κ y en macro-F1, ponderadas por el diseño muestral, y un *bootstrap* estratificado por banco y periodo de 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)). Si la candidata mejora o empata, se puede promover; si algún intervalo queda entero bajo cero, solo de forma forzada y con motivo. Antes de compararla, cada candidata se calibra con su temperatura en el oro *dev* y se mide con su curva de cobertura y riesgo, su κ, su ECE y su AURC (el área bajo esa curva, es decir, el error medio entre lo aceptado a lo largo de todas las coberturas; menor es mejor), para decidir con la misma información que eligió al vigente. El regreso (*rollback*) consiste en promover una versión que ya estuvo promovida, y quién decidió (como hash) y por qué quedan registrados ([contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación)).

La señal de reentrenamiento es el κ trimestral contra una muestra humana a ciegas de 300 reseñas. Si queda bajo **0.89**, el monitor pide reentrenar ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). En la política vigente el disparo es manual, y el botón del portal se habilita solo con la señal activa. En modo automático el monitor entrenaría y volvería a predecir, como mucho una vez por trimestre, pero la promoción siempre es humana. Pasar a automático equivale a aprobar de antemano que el entrenamiento salga a Kaggle sin aprobación por corrida, y por eso no se activó.

La receta parte del modelo base público, no del vigente, para que el error de una versión no se herede, y fija una semilla. Los datos son la partición de entrenamiento de la plata, las revisiones humanas de baja confianza y de subidas por deriva, y 20 000 textos recientes etiquetados por Gemini con un tope de 2 USD. Se excluyen el oro y las muestras de monitoreo y de acuerdo, que son las que miden al modelo (configuración en el [apéndice B](../apendices/b_reproducibilidad.md)). La figura 4.3 resume el ciclo.

<!-- figura: fig4_03_ciclo_de_vida -->
**Figura 4.3.** Ciclo de vida del modelo de sentimiento.

```mermaid
flowchart LR
  SIG["Señal: κ trimestral<br/>bajo 0.89"]
  POL{"Política de riesgo:<br/>¿quién lanza?"}
  BTN["Portal, página de MLOps<br/>botón Reentrenar"]
  TRAIN["Job de entrenamiento<br/>plata, revisiones humanas<br/>y plata reciente de Gemini"]
  KAG["GPU de Kaggle<br/>dataset privado por corrida"]
  REG["Vertex Model Registry<br/>versión candidata"]
  RESC["Job de re-scoring<br/>vuelve a predecir el histórico"]
  CHK[("Regla de promoción<br/>κ y macro-F1 con bootstrap")]
  DEC{"Decisión humana"}
  PROM["Job de promoción<br/>alias produccion"]
  RB["Regreso: promover<br/>una versión anterior"]
  VIEW[("Predicciones vigentes")]

  SIG --> POL
  POL -->|"manual"| BTN
  POL -->|"automático, uno por trimestre"| TRAIN
  BTN --> TRAIN
  TRAIN --> KAG
  KAG --> TRAIN
  TRAIN -->|"registra"| REG
  REG --> RESC
  RESC --> KAG
  RESC --> CHK
  CHK --> DEC
  DEC -->|"mejor o empate"| PROM
  DEC -->|"peor: forzar con motivo"| PROM
  PROM --> VIEW
  DEC -.-> RB
  RB --> PROM
```

*Cómo leerla:* la automatización llega como mucho a la regla de promoción; el paso de la candidata a las predicciones vigentes siempre pasa por una persona.
*Fuente:* [Model Card, sección 6](../../governance/model_card.md#6-producción-y-ciclo-de-vida) y [contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

El primer ciclo real se ejecutó el 25 y el 26 de octubre de 2026 y necesitó cuatro intentos. Los tres fallidos mostraron que lo frágil al llevar un entrenamiento a la nube es su entorno (el usuario de la imagen, una API externa con errores transitorios, el redondeo de una proporción) más que el modelo, y cada uno dejó una comprobación nueva en la imagen o en el código ([lecciones A.7 a A.9](../apendices/a_lecciones_operacion.md#a7-un-usuario-sin-directorio-de-inicio)). El cuarto intento entrenó en menos de media hora con unos 83 000 ejemplos. Cada intento que llegó a armar el conjunto de entrenamiento volvió a pagar el etiquetado de la plata reciente, de cerca de 1 USD de Gemini.

La candidata salió ligeramente mejor en el oro *dev*, con un κ ponderado por el diseño de 0.937 frente a 0.933 y un ECE y un AURC algo menores. El veredicto fue favorable con matices. Sobre 794 reseñas, el intervalo de la diferencia de κ, +0.004 [−0.004, +0.012], cruza el cero, y el de macro-F1, +0.012 [+0.000, +0.035], apenas lo supera. Las dos versiones difieren en el 0.67 % de las predicciones del histórico. Se decidió no promoverla. El resultado vale por sí mismo: el ciclo funciona de punta a punta, y la decisión de no promoverla evita confundir una mejora del orden del ruido entre anotadores con una razón para cambiar de modelo.

Los tópicos se re-ajustan por calendario cada trimestre o con un botón, sin Gemini, y una versión nueva solo se activa cuando el curador decide cada par entre un tópico nuevo y su más parecido de la versión anterior. Los experimentos no dejaron evidencia para un umbral de re-ajuste ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco); [informe de tópicos](../../analytics/topics/topics_report.md)). Al 28 de noviembre de 2026 seguía vigente la primera versión.

## 4.2.4 Monitoreo (AIOps)

La sección 3.1.10 definió la línea base de deriva por banco y tres señales de calidad del modelo, y la 3.2.10 reportó sus umbrales. El monitor semanal aplica esa línea base y esas señales sobre los datos que llegan cada día.

El monitor corre los lunes por la mañana y vigila dos cosas distintas, si cambiaron los datos (deriva) y si el modelo sigue acertando (calidad). La deriva de concepto, el cambio en la relación entre el texto y su clase, es el riesgo clásico de un modelo que opera sobre un flujo de datos ([Gama et al., 2014](../05_referencias.md#gama2014)), y las reseñas cambian con cada versión de la app.

Cada banco tiene su política de deriva, porque cada uno tiene su volumen y su ritmo de versiones. El monitor compara cada mes cerrado con los doce anteriores del mismo banco y exige al menos seis de ellos con 200 filas cada uno, para que la referencia sea estable; un banco entra al monitor cuando reúne 12 meses seguidos con 200 filas. Las señales de forma del texto y la proporción de negativas alertan con un z robusto de 4 o más. Esas señales de forma son la longitud media, la proporción de textos de una palabra y de más de 60, los no predecibles y el vocabulario fuera del entrenamiento. La distribución de la longitud alerta con un PSI de 0.25 o más. Desde la carga en *dev* se vigilan también las 11 familias y la marca de actualización, con el mismo z. Los tópicos se muestran como contexto, sin umbral, y solo el último mes cerrado abre una alerta ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). Los umbrales salen de la línea base histórica ([informe de escala y monitoreo, sección 2](../../analytics/scale/scale_report.md)). Los de las familias se fijaron sin incidentes con los cuales calibrarlos, con la intención de acumular alertas y ajustarlos después.

La señal principal de calidad es el κ trimestral contra la muestra a ciegas. Entre trimestres hay dos avisos de bajo costo que no disparan nada por sí solos, la tasa de corrección de la cola de revisión en cuatro semanas (aviso sobre 28 %) y el acuerdo del modelo con Gemini en 500 textos por semana (aviso bajo 94 %). Una cuarta señal revalida las familias de Gemini contra las 300 reseñas de aspectos anotadas por el autor, con un piso de 53 % de acuerdo exacto ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). Las alertas y los avisos se publican en dos tópicos de Pub/Sub, sin texto ni datos personales, y Cloud Monitoring envía un correo con los comandos de respaldo (artefactos en el [apéndice B](../apendices/b_reproducibilidad.md)). En la prueba del canal, el día de la carga en *dev*, el correo llegó y el incidente se cerró solo a los cinco minutos.

Hasta el 28 de noviembre de 2026, la operación dejó cuatro observaciones. El acuerdo semanal de RoBERTuito con Gemini se mantuvo entre el 97.0 % y el 98.2 % de mediados de octubre a finales de noviembre, con margen amplio sobre el umbral del 94 %, y la validación de las familias dio un acuerdo exacto del 55.3 %, sobre el piso del 53 % pero con poco margen. El κ trimestral humano no se pudo calcular, porque al corte la muestra a ciegas del trimestre tenía 22 de sus 300 revisiones. Por último, el 2 de noviembre el monitor emitió cinco alertas de deriva sobre octubre, que al corte seguían abiertas. Tres son del Banco Verde (las familias de atención y de dinero y cargos, y el vocabulario fuera del entrenamiento), una del Banco Azul (atención) y una del Banco Rojo (diseño visual), con z entre 4.4 y 7.7.

En conjunto, al corte las señales automáticas funcionaban y la humana todavía no operaba. El monitor mide, alerta y publica, pero la señal que decide el reentrenamiento dependía de revisiones que aún no se hacían, y nadie había atendido las alertas. Además, el acuerdo con Gemini mide si el modelo sigue a su maestro, no si acierta: un cambio en el lenguaje que confunda a los dos por igual no lo movería. Por eso sirve como aviso y no reemplaza al κ humano.

**Actualización posterior al corte.** El 30 de noviembre de 2026 las 300 revisiones a ciegas de la muestra del tercer trimestre estaban completas, y el monitor calculó el primer κ trimestral con las 299 evaluables. Fue de 0.894 [0.841, 0.942], apenas sobre el umbral de 0.89, así que la señal no pide reentrenar. El intervalo incluye el umbral, de modo que esta muestra no permite descartar que el κ real esté por debajo de él. El acuerdo con Gemini de la semana 48 fue del 98.2 %. La tasa de corrección dio un aviso, con un 65.6 % [49.2, 82.1] frente al umbral del 28 %, pero solo con 32 revisiones de baja confianza. La cola muestra primero los casos de mayor prioridad, por lo que esas revisiones no representan a toda la cola y no bastan para concluir que el modelo empeoró.

## 4.2.5 Revisión humana en operación

La calibración y la clasificación selectiva de la sección 3.1.7 suponen que alguien revisa lo que el modelo no acepta, y el anclaje medido al construir el oro (sección 3.1.5) exige que la revisión que mide al modelo sea a ciegas. La cola de revisión humana es la pieza que cumple los dos requisitos.

El modelo acepta sin revisión el 90 % de sus predicciones más seguras y envía a revisión el resto; el error entre lo aceptado, la carga semanal y la única semana real revisada están en la sección 3.2.7 ([Model Card, sección 3](../../governance/model_card.md#3-métricas)). La cobertura es un parámetro versionado de la política de riesgo. Cada caso es una fila de solo inserción con su motivo, su modo y su prioridad, y la decisión humana se guarda aparte, inmutable ([contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)).

La muestra de monitoreo, la de acuerdo entre personas y todo caso que pueda entrar al oro se revisan en modo ciego, sin que la API envíe la predicción. La razón es empírica. Al armar el oro se midió que ver la etiqueta de un modelo ancla al anotador, y un κ con revisiones ancladas mediría el acuerdo del revisor con el modelo y no la calidad del modelo. Los casos de baja confianza se revisan con la predicción a la vista, porque su objetivo es corregir. La explicación por oclusión no aparece en ninguna pantalla de revisión, ni siquiera en la asistida, para no anclar al revisor; se consulta en el Explorador ([contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)).

El contrato prevé además que una alerta de deriva suba temporalmente la revisión de su banco. Esos parámetros son nulos en la política vigente, como el tope semanal de la cola y la doble revisión entre personas, porque los experimentos no dejaron evidencia para fijarlos. Una alerta se registra, se publica y envía un correo, pero no cambia la cola ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). El portal los muestra como avisos, para que su ausencia sea una decisión visible.

La cola admite también revisiones de las familias de Gemini y la curaduría de los tópicos de una versión nueva. Los comentarios del revisor pasan por Cloud DLP antes de guardarse, y si DLP falla, no se guardan.

Las revisiones de la muestra de monitoreo, aleatoria y a ciegas, pueden volverse oro nuevo, separado por versión y sin mezclarse con el de los experimentos. Cada versión del oro es un criterio y una fecha de corte aplicados al historial, y por eso es reproducible ([contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)). Ese oro alimenta los KPI con PPI del *cockpit* ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)), y las revisiones de baja confianza, el reentrenamiento. La figura 4.4 muestra el bucle.

<!-- figura: fig4_04_hitl -->
**Figura 4.4.** Bucle de revisión humana: de dónde entran los casos y adónde van las revisiones.

```mermaid
flowchart TB
  DELTA["Delta diario<br/>confianza bajo el umbral"]
  MON["Monitor<br/>muestra a ciegas: 300 por trimestre"]
  ALR["Alerta de deriva<br/>subida, nula en la política vigente"]
  ADM["Administración<br/>pestaña Muestras"]
  ITEMS[("Casos y su historia<br/>cola de revisión")]
  REV["Revisor<br/>portal o Streamlit<br/>a ciegas en las muestras"]
  DLP["Cloud DLP<br/>sanea el comentario"]
  REVS[("Revisiones<br/>inmutables")]
  KAPPA["κ trimestral y<br/>tasa de corrección"]
  GOLD[("Oro nuevo<br/>por versión")]
  TRAIN["Reentrenamiento<br/>baja confianza y subidas"]
  PPI[("KPI con PPI")]

  DELTA -->|"baja confianza"| ITEMS
  MON -->|"muestra de monitoreo"| ITEMS
  ALR -->|"subida por deriva"| ITEMS
  ADM -->|"manual"| ITEMS
  ITEMS --> REV
  REV --> DLP
  DLP --> REVS
  REVS --> KAPPA
  REVS -->|"solo la muestra de monitoreo"| GOLD
  REVS --> TRAIN
  GOLD --> PPI
  KAPPA -->|"bajo 0.89"| TRAIN
```

*Cómo leerla:* las revisiones a ciegas miden (κ y oro nuevo) y las asistidas corrigen (reentrenamiento); las dos rutas no se mezclan.
*Fuente:* [contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia) y [contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

El diseño está desplegado, pero al corte del reporte el bucle no se había cerrado en la práctica. El 28 de noviembre de 2026 se concluyó que la pantalla de revisión del portal era demasiado lenta para etiquetar volúmenes grandes y se decidió hacerlo con la app de Streamlit que se usó para el oro, conectada a la misma cola de BigQuery. A esa fecha, la conexión no se había construido. La muestra a ciegas tenía 22 de 300 revisiones, 2 387 casos de baja confianza esperaban en la cola, con entre 400 y 600 nuevos por semana, y no había muestras de aspectos ni tópicos por curar. Después del corte, la app se conectó a la cola y se completó la muestra a ciegas (sección 4.2.4); la mayor parte de los casos de baja confianza sigue sin revisar. La operación dejó una lección de producto: la revisión humana es la pieza más cara del sistema, y una interfaz lenta basta para detenerla.

## 4.2.6 El portal

Los indicadores de la sección 3.1.8 se definieron por banco y periodo, con su intervalo, y la sección 3.1.7 previó que el portal mostrara la curva de cobertura con el costo de cada opción y la explicación por oclusión fuera de la revisión. El portal es donde esas salidas se leen y donde se ejecutan las decisiones humanas del ciclo de vida.

Un solo servicio de Cloud Run sirve la API (FastAPI) y el frontal (React con TypeScript) desde el mismo origen, sin CORS y con una sola protección ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)). No hay cuentas propias. Identity-Aware Proxy (IAP) deja pasar solo las cuentas autorizadas con un JWT firmado, y la API verifica firma y audiencia y toma la identidad solo de ahí. Los roles (lector, analista, revisor y administrador) salen de un mapa cifrado en la configuración de Pulumi y publicado en Secret Manager, fuera de git. Quien pasa IAP sin estar en el mapa recibe un 403, y toda acción registra a su autor como hash con sal, nunca como correo. Con un cliente OAuth propio entran cuentas de Gmail y de la universidad, pero no la corporativa del patrocinador, porque su administrador bloquea las aplicaciones de terceros ([despliegue, portal y API](../../operations/deployment.md#portal-y-api)). Una prueba con un texto centinela comprueba que ninguna ruta de lector devuelve texto, y las consultas a BigQuery son parametrizadas, sobre una lista cerrada de tablas y con tope de bytes ([stack del portal, backend](../../design/frontend_stack.md#2-backend)).

El lector ve solo agregados en el *cockpit*: vistas diaria, de evolución y de tópicos, el *gap* en estrellas con su intervalo PPI y una pestaña por versión de la app. Los temas del día llevan un aviso que aclara que describen lo que dicen las negativas y que no detectan un incidente.

El analista trabaja en el Explorador, donde lee reseñas sanitizadas con filtros y búsqueda semántica. La consulta se convierte en un vector de MiniLM ([Reimers y Gurevych, 2019](../05_referencias.md#reimers2019); [Wang et al., 2020](../05_referencias.md#wang2020minilm)) y se busca con la búsqueda vectorial de BigQuery sobre *embeddings* particionados por mes ([informe de escala y monitoreo, sección 5](../../analytics/scale/scale_report.md)). Cada reseña puede mostrar su explicación por oclusión, el cambio de las tres probabilidades calibradas al quitar cada palabra, que indica hacia qué clase empuja cada una ([Li et al., 2016](../05_referencias.md#li2016erasure)). Los métodos de atribución como SHAP o LIME se contemplaron en el diseño inicial y no se adoptaron. La explicación se precalcula para los casos de baja confianza y se calcula bajo pedido en un servicio privado que escala a cero, porque el modelo no cabe en la API ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)). Su límite se declara: señala qué palabras movieron la predicción, pero no explica por qué falló el modelo.

Cada alerta de deriva muestra 24 meses de su serie con la línea base y pasa de abierta a confirmada o descartada con una nota sanitizada. La administración edita la política de riesgo y la de deriva de cada banco. Configurar equivale a crear una versión nueva, con quién la creó y por qué, que usa la siguiente corrida; desde ahí se arma también el oro nuevo ([contrato de salidas, cobertura del portal](../../contracts/analytics_outputs_v3.md#6-cobertura-del-portal)). La página de MLOps muestra las señales de calidad, la deriva por banco y mes, el registro de versiones y las corridas, y ofrece al administrador reentrenar, volver a predecir, promover, regresar y re-ajustar tópicos, cada acción habilitada solo cuando su condición se cumple. La API solo lanza los Jobs, con argumentos armados en el servidor a partir de una lista cerrada y con un motivo obligatorio (artefactos en el [apéndice B](../apendices/b_reproducibilidad.md)). Al corte del reporte, los Jobs de entrenamiento y *re-scoring* habían corrido en *dev* lanzados desde la línea de comandos (sección 4.2.3), mientras que su lanzamiento desde el portal solo se había probado en local con datos de muestra. Ejercerlo en *dev* contra los Jobs reales queda como trabajo pendiente de la operación.

La tabla 4.1 reúne lo que cuesta operar el sistema. Son centavos al día, con los conceptos caros acotados por decisiones explícitas.

**Tabla 4.1.** Costo de operación en *dev*.

| Concepto | Costo | Nota |
| :--- | :--- | :--- |
| Ingesta y sanitización diarias | Sin dato medido | Diseñadas para la capa gratuita; la ingesta no registra su costo |
| Carga histórica por *replay* rápido | Del orden de centavos | La ruta diaria habría costado del orden de 20 USD en escrituras de GCS |
| *Delta* diario | ~0.03 USD al día | Gemini medido el 2026-10-26: 0.0114 USD por 135 textos |
| Monitor semanal | ~0.02 USD a la semana | |
| *Backfill* de tópicos | ~0.02 USD por corrida | Guardar los vectores de cláusulas: ~0.06 USD al mes |
| Reentrenamiento | ~1 USD de Gemini, tope de 2 USD | GPU de Kaggle sin costo; el primer ciclo pagó ese etiquetado en cada intento que llegó a armar el conjunto |
| *Re-scoring* | 0 USD | GPU de Kaggle |
| Re-etiquetar el histórico de familias con un *prompt* nuevo | ~60 USD | El *backfill* de los experimentos costó 60.61 USD; solo con aprobación y tope |
| Búsqueda semántica | 0 USD hasta ~2 000 búsquedas al mes | Con un índice dedicado de Vertex se estimaban ~150 USD al mes, sin verificar |
| Explicación por oclusión en la cola | 0 USD | ~2 300 vCPU-s al mes, de 180 000 gratuitos |

*Fuente:* [plan de la carga histórica, estimación](../../operations/full_backfill.md#estimación-previa-a-la-ingesta-ver-resultados-arriba), [informe de temas por día, familias con Gemini](../../analytics/incidents/incidents_report.md#21-familias-con-gemini) e [informe de escala y monitoreo, secciones 4 y 5](../../analytics/scale/scale_report.md); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md). Las cifras del *delta*, del monitor, del *backfill* de tópicos y del primer reentrenamiento son mediciones de la operación en *dev*. Los topes dependen del precio introductorio de Gemini, que vence el 31 de diciembre de 2026. El costo del portal no se midió en el periodo del reporte.

## 4.2.7 Gobernanza

La sección 3.1.2 dejó riesgos que la medición hereda (nombres sin detectar, el texto que salió a Kaggle) y la sección 3.1.1 hizo depender cada cifra de decisiones metodológicas del autor. La gobernanza los declara en documentos que acompañan al modelo y al corpus.

Tres documentos fijan qué es el sistema y qué no promete. La [Model Card](../../governance/model_card.md) sigue el formato de Mitchell et al. ([2019](../05_referencias.md#mitchell2019)) y describe el modelo, su uso previsto, sus métricas en el oro *test*, su costo, sus doce límites y su monitoreo. La [Data Card](../../governance/data_card.md) sigue el de Gebru et al. ([2021](../05_referencias.md#gebru2021)) y describe cómo se recolectó el corpus, qué se sanitizó, qué cubre y qué no. La [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md) es un análisis de modos de falla que califica cada riesgo por severidad, ocurrencia y detección de 1 a 10 y exige una acción cuando el producto llega a 100 o la severidad a 8; ninguna fila calificada lo supera. Al corte del reporte, los tres eran borradores. La matriz ya incluía los riesgos del portal, como el Explorador, mientras que la Model Card y la Data Card seguían en sus versiones del 22 de octubre de 2026, al cierre de la experimentación. Incorporarles lo que agregaron el despliegue y el portal queda como trabajo futuro.

El sistema opera con riesgos conocidos y declarados. La sanitización no detecta nombres de personas, y aunque la tasa medida es baja, un nombre que se escape llega al TDS, al Explorador, que amplía quién lee reseñas, y a Gemini, dentro del proyecto. El entrenamiento y el *re-scoring* salen a Kaggle con un riesgo aceptado, y la carga dependió de copias locales del TDS que, al corte del reporte, no se habían borrado porque antes deben respaldarse en la nube. La sal del hash de usuarios viaja como variable de entorno en claro, y el permiso de IAP de cada persona se nombra con un hash sin sal de su correo. Las familias de Gemini tienen un acuerdo con la anotación humana muy desigual según la familia, y el oro hereda el criterio de un solo anotador principal. El planteamiento original prometía una sanitización del 100 % que el sistema no cumple. A esto se suman límites de ingeniería, como un solo modelo y bancos fijos en el código, un monitor que no registra duración ni costo, días agrupados en UTC y *mocks* que no certifican permisos reales ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Ninguno impide el uso que le da este reporte, medir y describir con agregados; todos impedirían usarlo así en producción real.
