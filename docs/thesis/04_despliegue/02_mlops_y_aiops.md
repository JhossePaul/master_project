## 4.2 Sistema de MLOps y AIOps

Un modelo que acierta en un *test* es el principio del trabajo. En un sistema de aprendizaje automático el código del modelo es una parte pequeña, y la deuda técnica se acumula en lo que lo rodea: configuración, datos, monitoreo y dependencias ([Sculley et al., 2015](../05_referencias.md#sculley2015)). De esa parte se ocupa MLOps ([Kreuzberger et al., 2023](../05_referencias.md#kreuzberger2023)); aquí se le suma AIOps en un sentido acotado: señales automáticas que vigilan la calidad del modelo y de los datos y avisan a una persona. Esta sección describe cómo se operó RoBERTuito ajustado con la plata de Gemini entre el 25 de octubre de 2026, cuando se cargó en *dev*, y el 28 de noviembre.

### 4.2.1 De la experimentación a producción

La experimentación vive en un proyecto aparte, pensado para probar y descartar. Llevarla a producción no podía ser copiar sus *scripts*: cada criterio fijado con evidencia (las reglas de elegibilidad, el léxico de 151 formas, la temperatura, el umbral de revisión, el PPI, la línea base de la deriva y el *prompt* de las familias) tenía que comportarse igual que en los experimentos, o las cifras del capítulo 3 dejarían de describir el sistema.

Por eso el código de producción tiene tres piezas. Un paquete de contratos define como modelos tipados cada tabla y cada mensaje ([paquete de contratos](../../../packages/voc-common/src/voc_common/predictions_v3.py)). Un segundo paquete contiene la lógica pura portada sin cambiar el criterio, con pruebas que comparan cada versión portada con el original, de modo que, si cambia el original, cambia también la portada junto con su prueba ([lógica portada](../../../packages/voc-nlp/src/voc_nlp/policy.py)). La tercera es una imagen de inferencia con varios comandos (predecir el día, monitorear, entrenar, volver a predecir, promover) que corren como Cloud Run Jobs ([comandos de la inferencia](../../../services/ml-inference/src/ml_inference/__main__.py)). Al cargar el modelo en *dev*, las *quality gates* pasaban en las tres piezas.

El contrato de salidas fija qué se guarda y con qué reglas ([contrato de salidas, principios](../../contracts/analytics_outputs_v3.md#principios)). Lo que es historia (predicciones, revisiones, políticas, eventos) es de solo inserción, y lo vigente se lee en una vista. Toda fila lleva su versión de modelo, de calibración, de *prompt*, de guía, de reglas y de política, para rastrear cualquier número del portal hasta lo que lo produjo. Se hace una sola inferencia por texto único, identificado por el SHA-256 del texto sanitizado, y se propaga a las reseñas que lo comparten; el histórico tiene 1 429 675 textos únicos. Las tablas no copian texto, se particionan por mes y se agrupan por banco, y su esquema se deriva de los modelos de contratos, así que contrato y tabla no pueden divergir.

Una restricción ordena lo demás: la inferencia es *batch* e incremental sobre BigQuery, en Jobs de CPU, sin *endpoints* de Vertex AI. Un *endpoint* cobra por estar encendido, mientras que un *job* de minutos al día cabe en la capa gratuita. El precio es la latencia: una reseña tiene predicción al día siguiente, suficiente para un indicador que se lee por día y por mes.

### 4.2.2 Inferencia

**El *backfill* histórico.** Predecir el corpus en CPU habría tomado unas 17 horas en Cloud Run; en la GPU gratuita de Kaggle, minutos ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Por eso el *backfill* se hizo en Kaggle durante la experimentación, a unos 4 000 textos por segundo ([Model Card, sección 3](../../governance/model_card.md#3-métricas)), y los textos sanitizados únicos se subieron a un *dataset* privado, fuera del perímetro de GCP, con su clave y sin id de reseña, banco, fecha ni estrellas. Fue un **riesgo aceptado por el autor**, con el criterio de priorizar el tiempo de ejecución y dimensionado por la medición de nombres de la sección 4.1.3; la copia se borró el 23 de octubre de 2026 ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Las predicciones se cargaron en BigQuery el 25 de octubre desde la máquina del autor, con unos 2.65 millones de filas de sentimiento, unas 700 000 de familias y algo más de un millón de asignaciones de tópicos ([carga única del histórico](../../../services/ml-inference/src/ml_inference/load_local.py)).

**El *re-scoring* desde GCP.** Un modelo nuevo debe volver a predecir el histórico antes de usarse. Para no repetir la carga manual, un Job lo hace todo desde GCP: exporta los textos, sube a Kaggle un *dataset* privado por corrida con los identificadores de *tokens* y los pesos, lanza el *kernel* de GPU, carga el resultado en BigQuery, lo verifica y borra el *dataset*; la credencial de Kaggle vive en Secret Manager ([*re-scoring*](../../../services/ml-inference/src/ml_inference/rescore.py)). La única corrida real, el 26 de octubre de 2026, tardó unos 22 minutos y escribió una predicción nueva para todo el histórico, que queda oculta hasta una eventual promoción. Que viajen identificadores de *tokens* y no texto cambia el formato, no la exposición: con el tokenizador público, los identificadores vuelven a ser texto. Es el mismo riesgo aceptado.

**El *delta* diario.** Una hora después de la sanitización, un Job predice lo que llegó, en pasos en serie y con un solo modelo en memoria a la vez. Primero aplica la elegibilidad y predice el sentimiento con RoBERTuito en una vCPU; después manda a Gemini, en Vertex AI dentro del proyecto, solo las negativas que nunca tuvieron familias; luego calcula los *embeddings* de MiniLM y asigna tópicos a las cláusulas nuevas, y al final crea los casos de revisión de baja confianza y precalcula su explicación, que se consulta en el Explorador del portal (sección 4.2.6). Si quedan negativas sin tópico, lanza otro Job que las asigna con los vectores de cláusulas ya guardados, sin que el texto salga de GCP ([*delta* diario](../../../services/ml-inference/src/ml_inference/delta.py); [programación](../../../infra/modules/cloud_scheduler.py)). La figura 4.2 muestra el flujo diario y el monitor semanal.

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
*Fuente:* [programación de los Jobs](../../../infra/modules/cloud_scheduler.py), [*delta* diario](../../../services/ml-inference/src/ml_inference/delta.py) y [contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación).

La primera ejecución mostró que las pruebas locales no cubrían dos cosas: un nombre de columna reservado en SQL, que solo falla contra BigQuery real, y la memoria, porque con 2 GiB el proceso no cabía al cargar los modelos uno tras otro. Se corrigió la consulta y la memoria subió a 4 GiB. La primera corrida programada, el 26 de octubre de 2026, tardó menos de siete minutos para 556 reseñas nuevas, con un pico de memoria cercano a 1.9 GiB y poco más de un centavo de dólar de Gemini. Desde entonces el *delta* corre cada día sin intervención; la única falla del periodo la cubrió el reintento automático del mismo día, sin dejar un hueco de predicciones.

Una decisión de presupuesto deja un hueco declarado: Gemini solo etiqueta lo que nunca etiquetó. Si cambia el *prompt* de las familias, el histórico no se re-etiqueta salvo con un *backfill* que costó US$60.61 en los experimentos y que exige aprobación y tope; sin él, la serie mezclaría dos *prompts* ([configuración de la inferencia](../../../services/ml-inference/src/ml_inference/config.py); [informe de temas por día, familias con Gemini](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)).

### 4.2.3 Ciclo de vida del modelo

**El registro.** Cada versión se registra en Vertex AI Model Registry, con sus pesos en GCS, y un alias de producción señala la vigente; el registro nombra versiones, no sirve predicciones. El *delta* lee una tabla de versiones en BigQuery donde cada cambio de estado (candidata, promovida, retirada) es una fila nueva ([contrato de salidas, operación](../../contracts/analytics_outputs_v3.md#2-operación)).

**La promoción y el regreso.** El orden es registrar, volver a predecir y promover; promover antes del *re-scoring* dejaría vacío el *cockpit*, el tablero de agregados del portal (sección 4.2.6). La regla compara candidata y vigente en el oro *dev* con la diferencia pareada en κ y en macro-F1, ponderadas por el diseño muestral, y un *bootstrap* estratificado por banco y periodo de 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)). Si la candidata mejora o empata, se puede promover; si algún intervalo queda entero bajo cero, solo de forma forzada y con motivo. Cada candidata se calibra antes con su temperatura en el oro *dev*, con su curva de cobertura y riesgo, su κ, su ECE y su AURC (el área bajo esa curva, es decir, el error medio entre lo aceptado a lo largo de todas las coberturas; menor es mejor), para decidir con la misma información que eligió al vigente. El regreso (*rollback*) es promover una versión que ya estuvo promovida, y quién decidió (como hash) y por qué quedan registrados ([ciclo de vida](../../../services/ml-inference/src/ml_inference/lifecycle.py)).

**El reentrenamiento.** La señal es el κ trimestral contra una muestra humana a ciegas de 300 reseñas: bajo **0.89**, el monitor pide reentrenar ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). En la política vigente el disparo es manual: el botón del portal se habilita solo con la señal activa. En modo automático el monitor entrenaría y volvería a predecir, como mucho una vez por trimestre, pero la promoción siempre es humana; pasar a automático equivale a aprobar de antemano que el entrenamiento salga a Kaggle sin aprobación por corrida, y por eso no se activó.

La receta parte del modelo base público, no del vigente, para que el error de una versión no se herede, y fija una semilla. Los datos son la partición de entrenamiento de la plata, las revisiones humanas de baja confianza y de subidas por deriva, y 20 000 textos recientes etiquetados por Gemini con un tope de US$2; se excluyen el oro y las muestras de monitoreo y de acuerdo, que son las que miden al modelo ([entrenamiento](../../../services/ml-inference/src/ml_inference/training.py); [configuración](../../../services/ml-inference/src/ml_inference/config.py)). La figura 4.3 resume el ciclo.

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
*Fuente:* [ciclo de vida](../../../services/ml-inference/src/ml_inference/lifecycle.py) y [Model Card, sección 6](../../governance/model_card.md#6-monitoreo-y-ciclo-de-vida).

**El primer ciclo real** se ejercitó el 25 y el 26 de octubre de 2026, y necesitó cuatro intentos. Los tres fallidos enseñaron lo mismo desde ángulos distintos: lo que falla al llevar un entrenamiento a la nube no es el modelo, sino su entorno. Un usuario sin privilegios en la imagen, una API externa con errores transitorios y un redondeo que dejaba una proporción apenas por encima de 1, que el contrato rechazó con razón, no aparecen en las pruebas locales. El cuarto intento entrenó en menos de media hora con unos 83 000 ejemplos. El ciclo completo costó unos US$3.6 de Gemini, tres cuartas partes en los intentos fallidos, porque cada uno volvía a etiquetar la plata reciente.

La candidata salió ligeramente mejor en el oro *dev*, con un κ ponderado por el diseño de 0.937 frente a 0.933 y un ECE y un AURC algo menores. El veredicto fue favorable con matices: sobre 794 reseñas, el intervalo de la diferencia de κ, +0.004 [−0.004, +0.012], cruza el cero, y el de macro-F1, +0.012 [+0.000, +0.035], apenas lo supera. Las dos versiones difieren en el 0.67 % de las predicciones del histórico. El autor no la promovió. El resultado vale por sí mismo: el ciclo funciona de punta a punta, y la regla evita confundir una mejora del orden del ruido entre anotadores con una razón para cambiar de modelo.

**Los tópicos** se re-ajustan por calendario cada trimestre o con un botón, sin Gemini, y una versión nueva solo se activa cuando el curador decide cada par entre un tópico nuevo y su más parecido de la versión anterior; los experimentos no dejaron evidencia para un umbral de re-ajuste ([re-ajuste de tópicos](../../../services/ml-inference/src/ml_inference/topics_refit.py)). Al 28 de noviembre de 2026 seguía vigente la primera versión.

### 4.2.4 Monitoreo (AIOps)

El monitor corre los lunes por la mañana ([programación](../../../infra/modules/cloud_scheduler.py)) y vigila dos cosas distintas: si cambiaron los datos (deriva) y si el modelo sigue acertando (calidad). La deriva de concepto, el cambio en la relación entre el texto y su clase, es el riesgo clásico de un modelo que opera sobre un flujo de datos ([Gama et al., 2014](../05_referencias.md#gama2014)), y las reseñas cambian con cada versión de la app.

**La deriva por banco.** Cada banco tiene su política de deriva, porque cada uno tiene su volumen y su ritmo de versiones. El monitor compara cada mes cerrado con los doce anteriores del mismo banco, y exige al menos seis de ellos con 200 filas cada uno para que la referencia sea estable; un banco entra al monitor cuando reúne 12 meses seguidos con 200 filas. Las señales de forma del texto (la longitud media, la proporción de textos de una palabra y de más de 60, los no predecibles y el vocabulario fuera del entrenamiento) y la proporción de negativas alertan con un z robusto de 4 o más; la distribución de la longitud, con un PSI de 0.25 o más. Desde la carga en *dev* se vigilan también las 11 familias y la marca de actualización, con el mismo z. Los tópicos se muestran como contexto, sin umbral, y solo el último mes cerrado abre una alerta ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). Los umbrales salen de la línea base histórica ([informe de escala y monitoreo, sección 2](../../analytics/scale/scale_report.md)); los de las familias se fijaron sin incidentes con los cuales calibrarlos, para acumular alertas y calibrarlos después.

**Las señales de calidad.** La señal principal es el κ trimestral contra la muestra a ciegas. Entre trimestres hay dos avisos baratos, que no disparan nada por sí solos: la tasa de corrección de la cola de revisión en cuatro semanas (aviso sobre 28 %) y el acuerdo del modelo con Gemini en 500 textos por semana (aviso bajo 94 %). Una cuarta señal revalida las familias de Gemini contra las 300 reseñas de aspectos anotadas por el autor, con un piso de 53 % de acuerdo exacto ([contrato de salidas, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). Las alertas y los avisos se publican en dos tópicos de Pub/Sub, sin texto ni datos personales, y Cloud Monitoring manda un correo con los comandos de respaldo ([alertas en la infraestructura](../../../infra/modules/alerting.py)). En la prueba del canal, el día de la carga en *dev*, el correo llegó y el incidente se cerró solo a los cinco minutos.

**Lo que mostró la operación** hasta el 28 de noviembre de 2026 cabe en cuatro observaciones. El acuerdo semanal de RoBERTuito con Gemini se mantuvo entre el 97.0 % y el 98.2 % de mediados de octubre a finales de noviembre, holgado sobre el umbral del 94 %, y la validación de las familias dio un acuerdo exacto del 55.3 %, sobre el piso del 53 % pero con poco margen. En cambio, el κ trimestral humano no se ha calculado, porque la muestra a ciegas del trimestre lleva 22 de sus 300 revisiones. Y el monitor emitió el 2 de noviembre cinco alertas de deriva sobre octubre que siguen abiertas: tres del Banco Verde (las familias de atención y de dinero y cargos, y el vocabulario fuera del entrenamiento), una del Banco Azul (atención) y una del Banco Rojo (diseño visual), con z entre 4.4 y 7.7.

La lectura honesta es que las señales automáticas funcionan y la humana no. El monitor mide, alerta y publica, pero la señal que decide el reentrenamiento depende de revisiones que no se hicieron, y las alertas no tienen quien las atienda. Además, el acuerdo con Gemini mide si el modelo sigue a su maestro, no si acierta: un cambio en el lenguaje que confunda a los dos por igual no lo movería. Es un aviso, no un sustituto del κ humano.

### 4.2.5 Revisión humana en operación

**La cola calibrada.** El modelo acepta sin revisión el 90 % de sus predicciones más seguras y manda a revisión el resto. Con esa cobertura, la curva de calibración da un error de 0.42 % [0.03, 1.06] entre lo aceptado, la revisión atrapa el 87 % de los errores y una de cada cuatro reseñas revisadas necesita corrección, con unas 350 revisiones por semana; en la única semana real revisada, la cobertura fue de 86.4 % (387 casos) y la corrección, de 18.3 % ([Model Card, sección 3](../../governance/model_card.md#3-métricas); [informe de calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido)). La cobertura es un parámetro versionado de la política de riesgo. Cada caso es una fila de solo inserción con su motivo, su modo y su prioridad, y la decisión humana se guarda aparte, inmutable ([contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)).

**El modo ciego.** La muestra de monitoreo, la de acuerdo entre personas y todo caso que pueda entrar al oro se revisan a ciegas: la API no envía la predicción. La razón es empírica: al armar el oro se midió que ver la etiqueta de un modelo ancla al anotador, y un κ con revisiones ancladas mediría el acuerdo del revisor con el modelo, no la calidad del modelo. Los casos de baja confianza se revisan con la predicción a la vista, porque su objetivo es corregir, no medir. La explicación por oclusión no aparece en ninguna pantalla de revisión, ni siquiera en la asistida, para no anclar al revisor; se consulta en el Explorador ([contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)).

**Las subidas por deriva.** El contrato prevé que una alerta suba temporalmente la revisión de su banco. Esos parámetros son nulos en la política vigente, como el tope semanal de la cola y la doble revisión entre personas, porque los experimentos no dejaron evidencia para fijarlos: una alerta se registra, se publica y manda un correo, pero no cambia la cola ([políticas en el contrato](../../../packages/voc-common/src/voc_common/policies.py)). El portal los muestra como avisos, para que su ausencia sea una decisión visible.

**La curaduría de aspectos y tópicos.** La cola admite también revisiones de las familias de Gemini y la curaduría de los tópicos de una versión nueva. Los comentarios del revisor pasan por Cloud DLP antes de guardarse; si DLP falla, no se guardan.

**La vuelta al oro.** Las revisiones de la muestra de monitoreo, aleatoria y a ciegas, pueden volverse oro nuevo, separado por versión y sin mezclarse con el de los experimentos: una versión es un criterio y una fecha de corte aplicados al historial, reproducibles ([contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)). Ese oro alimenta los KPI con PPI del cockpit ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)), y las revisiones de baja confianza, el reentrenamiento. La figura 4.4 muestra el bucle.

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
*Fuente:* [contrato de salidas, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia) y [políticas en el contrato](../../../packages/voc-common/src/voc_common/policies.py).

**Lo que falta.** El diseño está desplegado, pero el bucle no se ha cerrado en la práctica. El 28 de noviembre de 2026 el autor juzgó que la pantalla de revisión del portal no servía para etiquetar, por lenta e incómoda, y decidió hacerlo con la app de Streamlit que usó para el oro, conectada a la misma cola de BigQuery; esa conexión aún no existe. En esa fecha la muestra a ciegas llevaba 22 de 300 revisiones, 2 387 casos de baja confianza esperaban en la cola, con entre 400 y 600 nuevos por semana, y no había muestras de aspectos ni tópicos por curar. La lección es de producto, no de método: la revisión humana es la pieza más cara del sistema, y una interfaz lenta la detiene.

### 4.2.6 El portal

El portal es la cara del sistema. Un solo servicio de Cloud Run sirve la API (FastAPI) y el frontal (React con TypeScript) desde el mismo origen, sin CORS y con una sola protección ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)).

**Roles e IAP.** No hay cuentas propias. Identity-Aware Proxy (IAP) deja pasar solo las cuentas autorizadas con un JWT firmado, y la API verifica firma y audiencia y toma la identidad solo de ahí. Los roles (lector, analista, revisor y administrador) salen de un mapa cifrado en la configuración de Pulumi y publicado en Secret Manager, fuera de git; quien pasa IAP sin estar en el mapa recibe un 403, y toda acción registra a su autor como hash con sal, nunca como correo. Con un cliente OAuth propio entran cuentas de Gmail y de la universidad, pero no la corporativa del patrocinador, porque su administrador bloquea las aplicaciones de terceros ([despliegue, portal y API](../../operations/deployment.md#portal-y-api)). Una prueba con un texto centinela comprueba que ninguna ruta de lector devuelve texto, y las consultas a BigQuery son parametrizadas, sobre una lista cerrada de tablas y con tope de bytes ([stack del portal, backend](../../design/frontend_stack.md#2-backend)).

**Cockpit.** El lector ve solo agregados: vistas diaria, de evolución y de tópicos, el *gap* en estrellas con su intervalo PPI y una pestaña por versión de la app. Los temas del día llevan un aviso: describen lo que dicen las negativas, no detectan un incidente.

**Explorador.** El analista lee reseñas sanitizadas con filtros y búsqueda semántica: la consulta se vuelve un vector de MiniLM ([Reimers y Gurevych, 2019](../05_referencias.md#reimers2019); [Wang et al., 2020](../05_referencias.md#wang2020minilm)) y se busca con la búsqueda vectorial de BigQuery sobre *embeddings* particionados por mes ([informe de escala y monitoreo, sección 5](../../analytics/scale/scale_report.md)). Cada reseña puede mostrar su explicación por oclusión, el cambio de las tres probabilidades calibradas al quitar cada palabra, que dice hacia qué clase empuja cada una ([Li et al., 2016](../05_referencias.md#li2016erasure)). Se precalcula para los casos de baja confianza y se calcula bajo pedido en un servicio privado que escala a cero, porque el modelo no cabe en la API ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)). Su límite se declara: dice qué palabras movieron la predicción, no por qué falló el modelo.

**Alertas, administración y MLOps.** Cada alerta de deriva muestra 24 meses de su serie con la línea base y pasa de abierta a confirmada o descartada con una nota sanitizada. La administración edita la política de riesgo y la de deriva de cada banco, y configurar es crear una versión nueva, con quién la creó y por qué, que usa la siguiente corrida; desde ahí se arma también el oro nuevo ([contrato de salidas, cobertura del portal](../../contracts/analytics_outputs_v3.md#6-cobertura-del-portal)). La página de MLOps muestra las señales de calidad, la deriva por banco y mes, el registro de versiones y las corridas, y ofrece al administrador reentrenar, volver a predecir, promover, regresar y re-ajustar tópicos, cada acción habilitada solo cuando su condición se cumple. La API solo lanza los Jobs, con argumentos armados en el servidor a partir de una lista cerrada y con un motivo obligatorio ([lanzamiento de Jobs desde la API](../../../services/api-backend/src/api_backend/jobs.py)). Esas acciones se probaron en local con datos de muestra; al cierre de este reporte faltaba ejercerlas en *dev* contra los Jobs reales.

**Costo de operación.** La tabla 4.1 reúne lo que cuesta operar el sistema: centavos al día, con lo caro acotado por decisiones explícitas.

**Tabla 4.1.** Costo de operación en *dev*.

| Concepto | Costo | Nota |
| :--- | :--- | :--- |
| Ingesta y sanitización diarias | Sin dato medido | Diseñadas para la capa gratuita; la ingesta no registra su costo |
| Carga histórica por *replay* rápido | Del orden de centavos | La ruta diaria habría costado del orden de US$20 en escrituras de GCS |
| *Delta* diario | ~US$0.03 al día | Gemini medido el 2026-10-26: US$0.0114 por 135 textos |
| Monitor semanal | ~US$0.02 a la semana | |
| *Backfill* de tópicos | ~US$0.02 por corrida | Guardar los vectores de cláusulas: ~US$0.06 al mes |
| Reentrenamiento | ~US$1 de Gemini, tope de US$2 | GPU de Kaggle sin costo; el primer ciclo costó ~US$3.6 en cuatro intentos |
| *Re-scoring* | US$0 | GPU de Kaggle |
| Re-etiquetar el histórico de familias con un *prompt* nuevo | ~US$60 (estimado US$60.61) | Solo con aprobación y tope |
| Búsqueda semántica | US$0 hasta ~2 000 búsquedas al mes | Con un índice dedicado de Vertex se estimaban ~US$150 al mes, sin verificar |
| Explicación por oclusión en la cola | US$0 | ~2 300 vCPU-s al mes, de 180 000 gratuitos |

*Fuente:* [plan de la carga histórica, estimación](../../operations/full_backfill.md#estimación-previa-a-la-ingesta-ver-resultados-arriba), [configuración de la inferencia](../../../services/ml-inference/src/ml_inference/config.py), [informe de temas por día, familias con Gemini](../../analytics/incidents/incidents_report.md#21-familias-con-gemini) e [informe de escala y monitoreo, secciones 4 y 5](../../analytics/scale/scale_report.md). Las cifras del *delta*, del monitor, del *backfill* de tópicos y del primer reentrenamiento son mediciones de la operación en *dev*. Los topes dependen del precio introductorio de Gemini, que vence el 31 de diciembre de 2026. El costo del portal no se ha medido.

### 4.2.7 Gobernanza

Tres documentos fijan qué es el sistema y qué no promete. La [Model Card](../../governance/model_card.md) sigue el formato de Mitchell et al. ([2019](../05_referencias.md#mitchell2019)): el modelo, su uso previsto, sus métricas en el oro *test*, su costo, sus doce límites y su monitoreo. La [Data Card](../../governance/data_card.md) sigue el de Gebru et al. ([2021](../05_referencias.md#gebru2021)): cómo se recolectó el corpus, qué se sanitizó, qué cubre y qué no. La [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md) es un análisis de modos de falla: califica cada riesgo por severidad, ocurrencia y detección de 1 a 10, y exige una acción cuando el producto llega a 100 o la severidad a 8; ninguna fila calificada lo supera. Los tres son borradores del autor, y al 28 de noviembre de 2026 se estaban actualizando con lo que agregaron el despliegue y el portal.

**Límites operativos.** El sistema opera con riesgos conocidos y declarados. La sanitización no detecta nombres de personas: la tasa medida es baja, pero un nombre que se escape llega al TDS, al Explorador, que amplía quién lee reseñas, y a Gemini, dentro del proyecto. El entrenamiento y el *re-scoring* salen a Kaggle con un riesgo aceptado, y la carga dependió de copias locales del TDS en la máquina del autor que no se han borrado porque falta respaldarlas en la nube. La sal del hash de usuarios viaja como variable de entorno en claro, y el permiso de IAP de cada persona se nombra con un hash sin sal de su correo. Las familias de Gemini tienen un acuerdo con el autor muy desigual según la familia, y el oro hereda el criterio de un solo anotador principal. El documento del caso de uso promete una sanitización del 100 % que el sistema no cumple. Y hay límites de ingeniería: un solo modelo y bancos fijos en el código, un monitor que no registra duración ni costo, días agrupados en UTC y *mocks* que no certifican permisos reales ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Ninguno impide el uso que le da este reporte, medir y describir con agregados; todos impedirían usarlo así en producción real.
