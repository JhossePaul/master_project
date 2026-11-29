## 4.2 Sistema de MLOps y AIOps

Un modelo que acierta en un *test* es el principio del trabajo. En un sistema de aprendizaje automático el código del modelo es una parte pequeña, y la deuda técnica se acumula en lo que lo rodea: configuración, datos, monitoreo y dependencias ([Sculley et al., 2015](../05_referencias.md#sculley2015)). De esa parte se ocupa MLOps ([Kreuzberger et al., 2023](../05_referencias.md#kreuzberger2023)); aquí se le suma AIOps en un sentido acotado: señales automáticas que vigilan la calidad del modelo y de los datos y avisan a una persona. Esta sección describe cómo se operó RoBERTuito ajustado con la plata de Gemini entre el 2026-10-25, cuando se cargó en *dev*, y el 2026-11-28.

### 4.2.1 De la experimentación a producción

La experimentación vive en un proyecto aparte, pensado para probar y descartar. Llevarla a producción no podía ser copiar sus *scripts*: cada criterio fijado con evidencia (las reglas de elegibilidad, el léxico de 151 formas, la temperatura, el umbral de revisión, el PPI, la línea base de la deriva y el *prompt* de las familias) tenía que comportarse igual que en los experimentos, o las cifras del capítulo 3 dejarían de describir el sistema.

Por eso el código de producción tiene tres piezas ([plan de la épica de despliegue](../../backlog/epic_6.md)). Un paquete de contratos define como modelos tipados cada tabla y cada mensaje. Un segundo paquete contiene la lógica pura portada **sin cambiar el criterio**, con pruebas que comparan cada port con el original; si cambia el original, cambia el port con su prueba. La tercera es una imagen de inferencia con varios comandos (predecir el día, monitorear, entrenar, volver a predecir, promover) que corren como Cloud Run Jobs. Al cerrar el despliegue, el 2026-10-25, las *quality gates* pasaban con 344 pruebas en los contratos, 139 en la lógica portada y 198 en la inferencia.

El **contrato de salidas v3** fija qué se guarda y con qué reglas ([contrato v3, principios](../../contracts/analytics_outputs_v3.md#principios)). Lo que es historia (predicciones, revisiones, políticas, eventos) es de solo inserción, y lo vigente se lee en una vista. Toda fila lleva su versión de modelo, calibración, *prompt*, guía, reglas y política, para rastrear cualquier número del portal hasta lo que lo produjo. Se hace **una inferencia por texto único** (la clave es el SHA-256 del texto sanitizado), propagada a sus reseñas: 1 429 675 textos únicos en el histórico. Las tablas no copian texto, se particionan por mes y se agrupan por banco, y su esquema se deriva de los modelos de contratos, así que contrato y tabla no pueden divergir.

Una restricción ordena lo demás: la inferencia es *batch* e incremental sobre BigQuery, en Jobs de CPU, **sin endpoints** de Vertex AI. Un endpoint cobra por estar encendido; un *job* de minutos al día cabe en la capa gratuita. El precio es la latencia: una reseña tiene predicción al día siguiente, suficiente para un indicador que se lee por día y por mes.

### 4.2.2 Inferencia

**El *backfill* histórico.** Predecir el corpus en CPU habría tomado unas 17 horas en Cloud Run; en la GPU gratuita de Kaggle, minutos ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Por eso el *backfill* se hizo en Kaggle durante la experimentación, a unos 4 000 textos por segundo ([Model Card, sección 3](../../governance/model_card.md#3-métricas)), y los textos sanitizados únicos se subieron a un *dataset* privado, fuera del perímetro de GCP, con su clave y sin id de reseña, banco, fecha ni estrellas. Fue un **riesgo aceptado por el autor**, con el criterio de priorizar el tiempo de ejecución y dimensionado por la medición de nombres de la sección 4.1.3; la copia se borró el 2026-10-23 ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md)). Las predicciones se cargaron a BigQuery el 2026-10-25 desde la máquina del autor: 2 654 106 filas de sentimiento, 703 369 de familias y 1 079 153 asignaciones de tópicos ([plan de la épica de despliegue, carga en dev](../../backlog/epic_6.md#feature-66-carga-y-validación-en-dev)).

**El *re-scoring* desde GCP.** Un modelo nuevo debe volver a predecir el histórico antes de usarse. Para no repetir la carga manual, un Job lo hace todo desde GCP: exporta, sube un *dataset* privado de Kaggle por corrida con los ids de tokens y los pesos, lanza el *kernel* de GPU, carga con `MERGE`, verifica y borra el *dataset*; el token de Kaggle vive en Secret Manager. La única corrida real, el 2026-10-26, tardó 22 min 30 s y escribió 2 655 705 filas, ocultas hasta una eventual promoción ([plan de la épica de despliegue](../../backlog/epic_6.md)). Que viajen ids de tokens y no texto cambia el formato, no la exposición: con el tokenizador público, los ids vuelven a ser texto. Es el mismo riesgo aceptado.

**El *delta* diario.** A las 09:30, después de la ingesta y la sanitización, un Job predice lo que llegó, en pasos en serie y con un solo modelo en memoria: aplica la elegibilidad; predice el sentimiento con RoBERTuito en 1 vCPU; manda a Gemini, en Vertex AI dentro del proyecto, solo las negativas que nunca tuvieron familias; calcula los *embeddings* de MiniLM y asigna tópicos a las cláusulas nuevas; crea los casos de revisión de baja confianza con su explicación y, si quedan negativas sin tópico, lanza un Job que re-asigna el histórico con los vectores de cláusulas guardados, sin que el texto salga de GCP ([plan de la épica de despliegue](../../backlog/epic_6.md)). La figura 4.2 muestra el flujo diario y el monitor semanal.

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
*Fuente:* [plan de la épica de despliegue](../../backlog/epic_6.md) y [contrato v3](../../contracts/analytics_outputs_v3.md#2-operación).

El primer *delta*, el 2026-10-25, falló dos veces: una columna con nombre reservado de SQL rompió la escritura de los eventos de revisión, y el reintento se quedó sin memoria con 2 GiB. Se corrigió la consulta, la memoria subió a 4 GiB y se repararon a mano 197 casos sin evento. La primera corrida programada, el 2026-10-26, tardó 6 min 44 s: 556 reseñas nuevas, 400 textos únicos, 135 con familias de Gemini (US$0.0114), 46 casos de revisión y un pico de 1 880 MiB ([plan de la épica de despliegue, carga en dev](../../backlog/epic_6.md#feature-66-carga-y-validación-en-dev)). Desde entonces corre cada día sin intervención; el del 2026-11-19 falló y su reintento del mismo día lo cubrió, sin hueco de predicciones ([estado del proyecto](../../backlog/epics.md)).

Una decisión de presupuesto deja un hueco declarado: Gemini solo etiqueta lo que nunca etiquetó. Si cambia el *prompt* de las familias, el histórico no se re-etiqueta salvo con un *backfill* estimado en US$60.61, con aprobación y tope, y la serie mezclaría dos *prompts* ([plan de la épica de despliegue](../../backlog/epic_6.md)).

### 4.2.3 Ciclo de vida del modelo

**El registro.** Cada versión se registra en Vertex AI Model Registry, con sus pesos en GCS, y un alias `produccion` señala la vigente; el registro nombra versiones, no sirve predicciones. El *delta* lee una tabla de versiones en BigQuery donde cada cambio de estado (candidata, promovida, retirada) es una fila nueva ([contrato v3, operación](../../contracts/analytics_outputs_v3.md#2-operación)).

**La promoción y el regreso.** El orden es registrar, volver a predecir y promover; promover antes del *re-scoring* dejaría el cockpit vacío. La regla compara candidata y vigente en el oro *dev* con la diferencia pareada en κ y en macro-F1, ponderadas por el diseño muestral, y un *bootstrap* estratificado por banco y periodo de 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)). Si la candidata mejora o empata, se puede promover; si algún intervalo queda entero bajo cero, solo de forma forzada y con motivo. Cada candidata se calibra antes con su temperatura en el oro *dev*, con su curva de cobertura y riesgo, su κ, su ECE y su AURC, para decidir con la misma información que eligió al vigente. El regreso (*rollback*) es promover una versión que ya estuvo promovida, y quién decidió (como hash) y por qué quedan en la tabla ([plan de la épica de despliegue](../../backlog/epic_6.md)).

**El reentrenamiento.** La señal es el κ trimestral contra una muestra humana a ciegas de 300 reseñas: bajo **0.89**, el monitor pide reentrenar ([contrato v3, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). En la política vigente el disparo es manual: el botón del portal se habilita solo con la señal activa. En modo automático el monitor entrenaría y volvería a predecir, como mucho una vez por trimestre, pero **la promoción siempre es humana**; pasar a automático equivale a aprobar de antemano que el entrenamiento salga a Kaggle sin aprobación por corrida, y por eso no se activó.

La receta parte del modelo base público, no del vigente, para que el error de una versión no se herede, con una semilla. Los datos son la partición de entrenamiento de la plata (63 720 textos), las revisiones humanas de baja confianza y de subidas por deriva, y 20 000 textos recientes etiquetados por Gemini con un tope de US$2; se excluyen las muestras de monitoreo y de acuerdo, que son las que miden al modelo ([plan de la épica de despliegue](../../backlog/epic_6.md)). La figura 4.3 resume el ciclo.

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
*Fuente:* [plan de la épica de despliegue](../../backlog/epic_6.md) y [Model Card, sección 6](../../governance/model_card.md#6-monitoreo-y-ciclo-de-vida).

**El primer ciclo real** se ejercitó entre el 2026-10-25 y el 26 y costó cuatro intentos: el primero murió al importar el cliente de Kaggle, porque el usuario sin privilegios de la imagen no tenía directorio de inicio; el segundo falló al subir el *dataset*, por un error transitorio de Kaggle justo después de crearlo y una carpeta que la subida descartaba; el tercero entrenó, pero la cobertura salió apenas mayor que 1 por redondeo y el contrato la rechazó. El cuarto terminó en 29 min 17 s con 83 179 ejemplos; el ciclo costó unos US$3.6 de Gemini, tres cuartas partes en intentos fallidos ([plan de la épica de despliegue, carga en dev](../../backlog/epic_6.md#feature-66-carga-y-validación-en-dev)).

La candidata salió ligeramente mejor en el oro *dev*: κ 0.9367 contra 0.9329, ECE 0.0106 contra 0.0109 y AURC 0.00181 contra 0.00211. El veredicto fue favorable con matices: la diferencia de κ, +0.0038 [−0.0037, +0.0124], cruza el cero, y la de macro-F1, +0.0122 [+0.0002, +0.0351], apenas lo supera, en 794 reseñas. Las versiones difieren en 14 571 de 2 168 990 predicciones (0.67 %). El autor no la promovió. El resultado vale por sí mismo: el ciclo funciona de punta a punta, y la regla evita confundir una mejora del orden del ruido entre anotadores con una razón para cambiar de modelo. Quedan dos deudas: la candidata sigue sin una decisión registrada, y tres corridas de entrenamiento de esos días aparecen como en curso ([pendientes técnicos](../../backlog/epic_8.md#pendientes)).

**Los tópicos** se re-ajustan por calendario cada trimestre o con un botón, sin Gemini, y una versión nueva solo se activa cuando el curador decide cada par entre un tópico nuevo y su más parecido de la versión anterior; los experimentos no dejaron evidencia para un umbral de re-ajuste. Al 2026-11-28 seguía vigente la primera versión ([pendientes técnicos, etiquetado](../../backlog/epic_8.md#etiquetado-en-streamlit)).

### 4.2.4 Monitoreo (AIOps)

El monitor corre los lunes a las 10:30 y vigila dos cosas distintas: si cambiaron los datos (deriva) y si el modelo sigue acertando (calidad). La deriva de concepto, el cambio en la relación entre el texto y su clase, es el riesgo clásico de un modelo que opera sobre un flujo de datos ([Gama et al., 2014](../05_referencias.md#gama2014)), y las reseñas cambian con cada versión de la app.

**La deriva por banco.** Cada banco tiene su política de deriva, porque cada uno tiene su volumen y su ritmo de versiones. El monitor compara cada mes cerrado con los 12 anteriores del banco (mínimo 6, con 200 filas por mes): la longitud media, los textos de una palabra y de más de 60, los no predecibles, el vocabulario fuera del entrenamiento y la proporción de negativas, con un z robusto ≥ 4; la distribución de la longitud, con un PSI ≥ 0.25, y, desde el 2026-10-25, las 11 familias y la marca de actualización con z ≥ 4. Los tópicos son contexto, sin umbral, y solo el último mes cerrado abre alerta ([contrato v3, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). Los umbrales salen de la línea base histórica ([escala y monitoreo, sección 2](../../analytics/scale/scale_report.md#2-línea-base-histórica-del-monitor-de-deriva-e3-p7-6)); los de las familias se pusieron sin incidentes con qué calibrarlos, para acumular alertas y calibrar después.

**Las señales de calidad.** La señal principal es el κ trimestral contra la muestra a ciegas. Entre trimestres hay dos avisos baratos, que no disparan nada por sí solos: la tasa de corrección de la cola de revisión en cuatro semanas (aviso sobre 28 %) y el acuerdo del modelo con Gemini en 500 textos por semana (aviso bajo 94 %). Una cuarta señal revalida las familias de Gemini contra las 300 reseñas de aspectos anotadas por el autor, con un piso de 53 % de acuerdo exacto ([contrato v3, políticas](../../contracts/analytics_outputs_v3.md#3-políticas-apetito-de-riesgo-global-y-alertas-de-deriva-por-banco)). Las alertas y los avisos se publican en dos tópicos de Pub/Sub, sin texto ni datos personales, y Cloud Monitoring manda un correo con los comandos de respaldo. En la prueba del canal, el 2026-10-25, el correo llegó y el incidente se cerró a los cinco minutos ([plan de la épica de despliegue](../../backlog/epic_6.md)).

**Lo que mostró la operación** al 2026-11-28 se resume en cuatro hechos ([estado del proyecto, operación en dev](../../backlog/epics.md)).

* El acuerdo semanal de RoBERTuito con Gemini fue de **0.970 a 0.982** en las semanas 42 a 47, holgado sobre el umbral de 0.94.
* La validación de las familias dio **0.553**, sobre el piso de 0.53 pero con poco margen.
* **El κ trimestral humano no se ha calculado**: la muestra a ciegas del trimestre lleva **22 de 300** revisiones.
* Hay **5 alertas de deriva** de octubre, emitidas el 2026-11-02 y **abiertas** desde entonces: tres del Banco Verde (las familias de atención y de dinero y cargos, y el vocabulario fuera del entrenamiento), una del Banco Azul (atención) y una del Banco Rojo (diseño visual), con z entre 4.4 y 7.7. No se ha comprobado que el correo llegara, porque el canal avisa a una cuenta distinta de la que revisa el autor ([pendientes técnicos](../../backlog/epic_8.md#pendientes)).

La lectura honesta es que las señales automáticas funcionan y la humana no. El monitor mide, alerta y publica, pero la señal que decide el reentrenamiento depende de revisiones que no se hicieron, y las alertas no tienen quien las atienda. Además, el acuerdo con Gemini mide si el modelo sigue a su maestro, no si acierta: un cambio en el lenguaje que confunda a los dos por igual no lo movería. Es un aviso, no un sustituto del κ humano.

### 4.2.5 Revisión humana en operación

**La cola calibrada.** El modelo acepta sin revisión el 90 % de sus predicciones más seguras y manda a revisión el resto. Con esa cobertura, la curva de calibración da un error de 0.42 % [0.03, 1.06] entre lo aceptado, la revisión atrapa el 87 % de los errores y una de cada cuatro reseñas revisadas necesita corrección, con unas 350 revisiones por semana; en la única semana real revisada, la cobertura fue de 86.4 % (387 casos) y la corrección, de 18.3 % ([Model Card, sección 3](../../governance/model_card.md#3-métricas); [calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido)). La cobertura es un parámetro versionado de la política de riesgo. Cada caso es una fila de solo inserción con su motivo, su modo y su prioridad, y la decisión humana se guarda aparte, inmutable ([contrato v3, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)).

**El modo ciego.** La muestra de monitoreo, la de acuerdo entre personas y todo caso que pueda entrar al oro se revisan **a ciegas**: la API no envía la predicción. La razón es empírica: al armar el oro se midió que ver la etiqueta de un modelo ancla al anotador, y un κ con revisiones ancladas mediría el acuerdo del revisor con el modelo, no la calidad del modelo. Los casos de baja confianza se revisan con la predicción a la vista, porque su objetivo es corregir, no medir. Por lo mismo, la explicación por oclusión nunca aparece en la revisión ([plan del portal, principios](../../backlog/epic_7.md)).

**Las subidas por deriva.** El contrato prevé que una alerta suba temporalmente la revisión de su banco. Esos parámetros son nulos en la política vigente, como el tope semanal de la cola y la doble revisión entre personas, porque los experimentos no dejaron evidencia para fijarlos: una alerta se registra, se publica y manda un correo, pero no cambia la cola ([plan de la épica de despliegue](../../backlog/epic_6.md)). El portal los muestra como avisos, para que su ausencia sea una decisión visible.

**La curaduría de aspectos y tópicos.** La cola admite también revisiones de las familias de Gemini y la curaduría de los tópicos de una versión nueva. Los comentarios del revisor pasan por Cloud DLP antes de guardarse; si DLP falla, no se guardan.

**La vuelta al oro.** Las revisiones de la muestra de monitoreo, aleatoria y a ciegas, pueden volverse oro nuevo, **separado por versión** y sin mezclarse con el de los experimentos: una versión es un criterio y una fecha de corte aplicados al historial, reproducibles ([contrato v3, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia)). Ese oro alimenta los KPI con PPI del cockpit ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)), y las revisiones de baja confianza, el reentrenamiento. La figura 4.4 muestra el bucle.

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
*Fuente:* [contrato v3, revisión humana](../../contracts/analytics_outputs_v3.md#4-hitl-estado-e-historia) y [plan del portal](../../backlog/epic_7.md).

**Lo que falta.** El diseño está desplegado, pero el bucle no se ha cerrado en la práctica. El 2026-11-28 el autor declaró la pantalla de revisión del portal inoperable para etiquetar, por lenta e incómoda, y decidió etiquetar con la app de Streamlit que usó para el oro, conectada a la misma cola de BigQuery; esa conexión está pendiente. En esa fecha la muestra a ciegas llevaba 22 de 300 revisiones, había 2 387 casos de baja confianza en cola sin revisar, que crecían entre 400 y 600 por semana, y no había muestras de aspectos ni tópicos por curar ([pendientes técnicos, etiquetado](../../backlog/epic_8.md#etiquetado-en-streamlit)). La lección es de producto, no de método: la revisión humana es la pieza más cara del sistema, y una interfaz lenta la detiene.

### 4.2.6 El portal

El portal es la cara del sistema. Un solo servicio de Cloud Run sirve la API (FastAPI) y el frontal (React con TypeScript) desde el mismo origen, sin CORS y con una sola protección ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)).

**Roles e IAP.** No hay cuentas propias. Identity-Aware Proxy (IAP) deja pasar solo las cuentas autorizadas con un JWT firmado, y la API verifica firma y audiencia y toma la identidad solo de ahí. Los roles (lector, analista, revisor y administrador) salen de un mapa cifrado en la configuración de Pulumi y publicado en Secret Manager, fuera de git; quien pasa IAP sin estar en el mapa recibe un 403, y toda acción registra a su autor como hash con sal, nunca como correo. Con un cliente OAuth propio entran cuentas de Gmail y de la universidad; la corporativa del patrocinador no, porque su administrador bloquea las aplicaciones de terceros ([despliegue, portal y API](../../operations/deployment.md#portal-y-api)). Una prueba con un texto centinela comprueba que ninguna ruta de lector devuelve texto, y las consultas a BigQuery son parametrizadas, sobre una lista cerrada de tablas y con tope de bytes ([stack del portal, backend](../../design/frontend_stack.md#2-backend)).

**Cockpit.** El lector ve solo agregados: vistas diaria, de evolución y de tópicos, la brecha entre estrellas y texto con su intervalo PPI y una pestaña por versión de la app. Los temas del día llevan un aviso: describen lo que dicen las negativas, no detectan un incidente.

**Explorador.** El analista lee reseñas sanitizadas con filtros y búsqueda semántica: la consulta se vuelve un vector de MiniLM ([Reimers y Gurevych, 2019](../05_referencias.md#reimers2019); [Wang et al., 2020](../05_referencias.md#wang2020minilm)) y se busca con `VECTOR_SEARCH` de BigQuery sobre *embeddings* particionados por mes ([escala y monitoreo, sección 5](../../analytics/scale/scale_report.md#5-búsqueda-semántica-con-vector_search-de-bigquery-p8-6)). Cada reseña puede mostrar su explicación por oclusión, el cambio de las tres probabilidades calibradas al quitar cada palabra, que dice hacia qué clase empuja cada una ([Li et al., 2016](../05_referencias.md#li2016erasure)). Se precalcula para los casos de baja confianza y se calcula bajo pedido en un servicio privado que escala a cero, porque el modelo no cabe en la API ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)). Su límite se declara: dice qué palabras movieron la predicción, no por qué falló el modelo.

**Alertas, administración y MLOps.** Cada alerta de deriva muestra 24 meses de su serie con la línea base y pasa de abierta a confirmada o descartada con una nota sanitizada. La administración edita la política de riesgo y la de deriva de cada banco: **configurar es crear una versión**, con quién y por qué, que usa la siguiente corrida; desde ahí se arma también el oro nuevo ([plan del portal](../../backlog/epic_7.md)). La página de MLOps muestra las señales de calidad, la deriva por banco y mes, el registro de versiones y las corridas, y ofrece al administrador reentrenar, volver a predecir, promover, regresar y re-ajustar tópicos, cada acción habilitada solo cuando su condición se cumple. La API **lanza** los Jobs con argumentos armados en el servidor, de una lista cerrada y con motivo obligatorio ([stack del portal, despliegue](../../design/frontend_stack.md#1-despliegue)). Esas acciones se probaron con datos de muestra y en local; falta ejercerlas en *dev* contra los Jobs reales ([pendientes técnicos](../../backlog/epic_8.md#pendientes)).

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

*Fuente:* [plan de la épica de despliegue](../../backlog/epic_6.md), [plan de la carga histórica, estimación](../../operations/full_backfill.md#estimación-previa-a-la-ingesta-ver-resultados-arriba), [escala y monitoreo, secciones 4 y 5](../../analytics/scale/scale_report.md#4-costo-de-la-explicabilidad-en-la-cola-hitl-p8-8) y [pendientes técnicos](../../backlog/epic_8.md#pendientes). Los topes dependen del precio introductorio de Gemini, que vence el 2026-12-31. La tabla de costo del portal está pendiente.

### 4.2.7 Gobernanza

Tres documentos fijan qué es el sistema y qué no promete. La [Model Card](../../governance/model_card.md) sigue el formato de Mitchell et al. ([2019](../05_referencias.md#mitchell2019)): el modelo, su uso previsto, sus métricas en el oro *test*, su costo, sus doce límites y su monitoreo. La [Data Card](../../governance/data_card.md) sigue el de Gebru et al. ([2021](../05_referencias.md#gebru2021)): cómo se recolectó el corpus, qué se sanitizó, qué cubre y qué no. La [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md) es un análisis de modos de falla: califica cada riesgo por severidad, ocurrencia y detección de 1 a 10, y exige una acción cuando el producto llega a 100 o la severidad a 8; ninguna fila calificada lo supera. Los tres son borradores del autor, y al 2026-11-28 se estaban actualizando con lo que agregó el despliegue y el portal ([plan de la gobernanza](../../backlog/epic_7/10_gobernanza.md)).

**Límites operativos.** El sistema opera con riesgos conocidos y declarados. La sanitización no detecta nombres de personas: la tasa medida es baja, pero un nombre que se escape llega al TDS, al Explorador, que amplía quién lee reseñas, y a Gemini, dentro del proyecto. El entrenamiento y el *re-scoring* salen a Kaggle con un riesgo aceptado, y la carga dependió de copias locales del TDS en la máquina del autor que no se han borrado porque falta respaldarlas en la nube. La sal del hash de usuarios viaja como variable de entorno en claro, y el permiso de IAP de cada persona se nombra con un hash sin sal de su correo. Las familias de Gemini tienen un acuerdo con el autor muy desigual según la familia, y el oro hereda el criterio de un solo anotador principal. El documento del caso de uso promete una sanitización del 100 % que el sistema no cumple. Y hay límites de ingeniería: un solo modelo y bancos fijos en el código, un monitor que no registra duración ni costo, días agrupados en UTC y *mocks* que no certifican permisos reales ([matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md); [pendientes técnicos](../../backlog/epic_8.md#pendientes)). Ninguno impide el uso que le da la tesis, medir y describir con agregados; todos impedirían usarlo así en producción real.
