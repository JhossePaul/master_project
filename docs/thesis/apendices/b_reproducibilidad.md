# Apéndice B. Reproducibilidad

Los capítulos citan los informes técnicos del proyecto; este apéndice lleva cada cifra, figura o componente a los artefactos que la producen: los JSON de métricas de `docs/analytics/`, los programas que los calcularon y el código del sistema desplegado. Las rutas son relativas al repositorio del proyecto.

Los análisis se corren desde `experiments/analytics`, un proyecto de Python 3.11 con sus dependencias fijadas en `uv.lock`, como módulos (`uv run python -m voc_analytics.<etapa>.<programa>`). El sistema desplegado vive en `services/`, `packages/` e `infra/`, con su propio entorno. Los datos de reseñas y las etiquetas individuales no se versionan, porque contienen texto de personas; el repositorio guarda solo agregados, y quien tenga acceso a la tabla de reseñas sanitizadas puede regenerar los JSON con los mismos programas. La verificación del propio reporte (seudónimos, citas, enlaces, figuras) la hace `tools/check_thesis.py`.


## Capítulo 1. Introducción

| Afirmación o figura | Sección | Artefacto | Claves o funciones |
| :--- | :--- | :--- | :--- |
| *Gap* en estrellas por banco, de +0.10 a +0.26 | Resumen | [resultados del puntaje del texto](../../analytics/calibration/tnss_score_v0_metrics.json) | `estimaciones.estrellas`, `estimaciones.score_clase`, `estimaciones.gap_clase` (`ppi`, por banco y corpus) |

## Sección 3.1. Metodología

| Afirmación o figura | Sección | Artefacto | Claves o funciones |
| :--- | :--- | :--- | :--- |
| Curva de cobertura y riesgo en el *dev* aleatorio, coberturas del 100 % al 80 %, *bootstrap* de 1 000 réplicas, volumen semanal | 3.1.7 | [métricas de la clasificación selectiva](../../analytics/calibration/selective_v0_metrics.json) | curva por cobertura, AURC por señal, volumen por semana |
| PPI en 19 celdas con Gemini sobre la plata (794 del oro, 99 018 filas) | 3.1.8 | [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) | `n_oro`, `n_plata`, `celdas`, `objetivos` |
| Estabilidad de los tópicos entre semillas (índice de Rand ajustado) | 3.1.9 | [métricas del piloto de tópicos](../../analytics/topics/topics_pilot_v0_metrics.json) | ARI por configuración |
| Ecuaciones (3.1) a (3.3): media de Hájek, varianza linealizada y efecto de diseño de Kish | 3.1.1 | [cálculo de PPI](../../../experiments/analytics/src/voc_analytics/calibration/ppi.py); [muestreo de la segunda ronda del oro](../../../experiments/analytics/src/voc_analytics/sampling/sample_gold_v1.py); [datos de sentimiento](../../../experiments/analytics/src/voc_analytics/sentiment/data.py) | `wmean`, `wvar_of_mean`; `kish`; `_kish_scale` |
| Ecuaciones (3.4) a (3.6): *temperature scaling* y ECE | 3.1.7 | [calibración](../../../experiments/analytics/src/voc_analytics/calibration/calibrate.py); [métricas de sentimiento](../../../experiments/analytics/src/voc_analytics/sentiment/metrics.py) | `logits`, `apply`, `nll`, `fit`, `out_of_fold`; `ece` |
| Ecuaciones (3.7) a (3.9): cobertura, riesgo y AURC | 3.1.7 | [clasificación selectiva](../../../experiments/analytics/src/voc_analytics/calibration/selective.py) | `signals`, `curve`, `aurc`, `at_coverage` |
| Ecuaciones (3.10) a (3.15): PPI++ con λ recortado y combinación de celdas | 3.1.8 | [cálculo de PPI](../../../experiments/analytics/src/voc_analytics/calibration/ppi.py); [port de producción](../../../packages/voc-nlp/src/voc_nlp/ppi.py) | `cell`, `combine`; `ppi_mean`, `combine` |
| Ecuaciones (3.16) y (3.17): *gap* en estrellas y brecha neta ordinal | 3.1.8 | [puntaje del texto](../../../experiments/analytics/src/voc_analytics/calibration/tnss_score.py); [cálculo de PPI](../../../experiments/analytics/src/voc_analytics/calibration/ppi.py) | `MAP`, `predicted`, `human`; `SCORE`, `targets` |
| Ecuaciones (3.18) y (3.19): z robusto y PSI | 3.1.10 | [línea base de deriva](../../../experiments/analytics/src/voc_analytics/scale/drift_baseline.py); [port de producción](../../../packages/voc-nlp/src/voc_nlp/drift.py) | `robust_z`, `psi_series`, `BINS`; `robust_z`, `psi` |

## Sección 3.2. Resultados

| Afirmación o figura | Sección | Artefacto | Claves o funciones |
| :--- | :--- | :--- | :--- |
| Elegibilidad por tarea con las reglas vigentes (tabla 3.4) y exclusión por banco | 3.2.1 | [conteos de elegibilidad](../../analytics/eda/eligibility_v1_counts.json) | `tnss.por_motivo`, `topicos.por_motivo`, `tnss_por_banco` |
| Estrellas contra la clase del texto en el oro (figura 3.1) | 3.2.2 | [métricas del oro de la segunda ronda](../../analytics/labeling/gold_v1_metrics.json) | `poblacion_dev_aleatorio.confusion_estrellas` |
| Estrellas contra la clase del texto en la plata, ponderada (figura 3.1) | 3.2.2 | [métricas de la plata](../../analytics/labeling/silver_v0_metrics.json) | `plata_por_estrellas` |
| Acuerdo del segundo anotador con el autor y con Gemini (κ 0.81 y 0.87) | 3.2.3 | [métricas del segundo anotador](../../analytics/labeling/gold_v1_a2_metrics.json) | κ con cuatro y tres clases, acuerdo con Gemini y con las estrellas en el *dev* |
| Consistencia del autor al re-anotar 50 ítems (96 %, κ 0.93) | 3.2.3 | [métricas del oro de la segunda ronda](../../analytics/labeling/gold_v1_metrics.json) | consistencia de la re-anotación |
| Escalera de modelos en el *dev* aleatorio y el dirigido (figura 3.2) | 3.2.4 | [métricas de los modelos en el oro](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json) | `oro_dev.<modelo>.muestra`, `oro_dev_dirigido.<modelo>.muestra` |
| RoBERTuito ajustado contra Gemini en el *dev* (+0.021) y *recall* de `NEG`; 60 287 textos de entrenamiento | 3.2.4 | [métricas de los modelos en el oro](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json) | diferencias pareadas, `textos_entrenamiento` |
| Matriz de confusión en el *dev* aleatorio (figura 3.3a) | 3.2.6 | [métricas de los modelos en el oro](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json) | `oro_dev_confusion` |
| Métricas por clase en el *test* (figura 3.3b) | 3.2.6 | [métricas de la evaluación del *test*](../../analytics/sentiment/sentiment_models_test_metrics.json) | `modelos.<modelo>.muestra` y la diferencia que usa la regla de decisión |
| Temperatura y ECE de las tres semillas | 3.2.7 | [métricas de calibración](../../analytics/calibration/calibration_v0_metrics.json) | temperatura y ECE por semilla, *vector scaling* |
| Confiabilidad antes y después de la temperatura (figura 3.4) | 3.2.7 | [métricas de calibración](../../analytics/calibration/calibration_v0_metrics.json) | tablas de fiabilidad de la semilla desplegada, sin calibrar y con temperatura, fuera de partición |
| Cobertura y riesgo, umbrales y revisiones por semana (figura 3.5) | 3.2.7 | [métricas de la clasificación selectiva](../../analytics/calibration/selective_v0_metrics.json) | curvas por cobertura en el *dev* aleatorio y el dirigido, volumen semanal |
| Error en el *dev* dirigido con y sin revisión (23 % y 17–18 %) | 3.2.7 | [métricas de la clasificación selectiva](../../analytics/calibration/selective_v0_metrics.json) | curva del *dev* dirigido |
| Validación de la cola de una semana (387 textos, 86.4 %, 18.3 %) | 3.2.7 | [métricas de la validación de la cola](../../analytics/incidents/hitl_validation_v0_metrics.json) | cobertura real, tasa de corrección por clase predicha, tiempo |
| Estimaciones para el corpus con PPI y el oro solo (tabla 3.5) | 3.2.8 | [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) | `objetivos.<medida>.corpus` (`ppi`, `solo_oro`); `n_oro`, `n_plata`, `celdas` |
| Estimaciones para el corpus con PPI y RoBERTuito (tabla 3.5) | 3.2.8 | [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json) | `objetivos.<medida>.corpus`; `n_plata` |
| Ancho de los intervalos con Gemini (figura 3.6) | 3.2.8 | [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) | `objetivos.neg` y `objetivos.estrellas_difiere`, en `corpus` y `por_banco.<banco>` (`ppi.ancho`, `solo_oro.ancho`) |
| Ancho de los intervalos con RoBERTuito (figura 3.6) | 3.2.8 | [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json) | `objetivos.neg` y `objetivos.estrellas_difiere`, en `corpus` y `por_banco.<banco>` (`ppi.ancho`, `solo_oro.ancho`) |
| *Gap* en estrellas por banco, con PPI y con el oro solo (figura 3.7) | 3.2.8 | [métricas del puntaje del texto](../../analytics/calibration/tnss_score_v0_metrics.json) | `estimaciones.estrellas`, `estimaciones.score_clase`, `estimaciones.gap_clase` (`ppi`, `solo_oro`); `n_ppi` |
| Brecha neta ordinal por banco (figura 3.7) | 3.2.8 | [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json) | `objetivos.brecha_neta.por_banco` |
| Definiciones descartadas del *gap* (probabilidades, 1 + 4·p, factor α) | 3.2.8 | [métricas del puntaje del texto](../../analytics/calibration/tnss_score_v0_metrics.json) | variantes del puntaje y error absoluto medio contra el oro |
| Elegibilidad por banco (figura 3.8) | 3.2.9 | [conteos de elegibilidad](../../analytics/eda/eligibility_v1_counts.json) | `tnss_por_banco.<banco>.por_motivo`, `topicos_por_banco.<banco>.por_motivo.ELEGIBLE` |
| Prevalencia ponderada de las familias y κ autor–Gemini (figura 3.9) | 3.2.9 | [métricas de la guía de aspectos](../../analytics/eda/aspects_v2_1_metrics.json) | `poblacion_filas_neg`, `validacion_autor.muestra` |
| κ por familia en la muestra del monitor (figura 3.9) | 3.2.9 | [métricas del monitor del modelo](../../analytics/scale/model_monitor_v0_metrics.json) | `familias_gemini_muestra_v21.por_familia` |
| Prevalencia por texto único en el histórico (figura 3.9) | 3.2.9 | [métricas del histórico de familias](../../analytics/incidents/backfill_aspects_v0_metrics.json) | `prevalencia_por_texto` |
| Estabilidad de los tópicos entre semillas (figura 3.10) | 3.2.9 | [métricas del piloto de tópicos](../../analytics/topics/topics_pilot_v0_metrics.json) | `grid.results` (`topicos`, `ruido_semillas`, `ari_semillas`) |
| Velocidad y memoria en Apple Silicon (figura 3.11a) | 3.2.10 | [*benchmark* en Apple Silicon](../../analytics/scale/benchmark_mac.json) | `corridas` |
| Velocidad y memoria en Cloud Run, 1 vCPU (figura 3.11a) | 3.2.10 | [*benchmark* en Cloud Run con 1 vCPU](../../analytics/scale/benchmark_cloudrun-1cpu-2gi.json) | `corridas` |
| Velocidad y memoria en Cloud Run, 2 vCPU (figura 3.11a) | 3.2.10 | [*benchmark* en Cloud Run con 2 vCPU](../../analytics/scale/benchmark_cloudrun-2cpu-4gi.json) | `corridas` |
| Costo de las familias en la plata (figura 3.11b) | 3.2.10 | [métricas de tópicos y aspectos a escala](../../analytics/topics/topics_aspects_scale_v0_metrics.json) | `costo_usd_total`, `textos` |
| Costo de las familias en la muestra de PPI (figura 3.11b) y proyección del histórico | 3.2.10 | [métricas del costo de las familias](../../analytics/scale/aspects_cost_v0_metrics.json) | `costo_usd`, `costo_por_1000_textos_usd`, `proyeccion_corpus` |
| Costo del histórico de familias, 60.61 USD (figura 3.11b) | 3.2.10 | [métricas del histórico de familias](../../analytics/incidents/backfill_aspects_v0_metrics.json) | `costo_usd`, `textos` |
| Histórico de sentimiento en la T4: textos, filas y tiempos (figura 3.11b) | 3.2.10 | [métricas del histórico de sentimiento](../../analytics/scale/backfill_v0_metrics.json) | `log_kaggle`, `textos_exportados`, `filas_tds` |
| Umbral de reentrenamiento por simulación (κ 0.894 y 0.89) | 3.2.10 | [métricas del monitor del modelo](../../analytics/scale/model_monitor_v0_metrics.json) | simulación del κ trimestral con 300 revisiones |
| Prioridad ponderada por votos (julio de 2024 al lugar 17) | 3.2.11 | [métricas de priorización](../../analytics/calibration/priority_v0_metrics.json) | rangos por puntuación de los tres incidentes |
| Recall por ventana y presupuesto (figura 3.12) | 3.2.11 | [métricas de la señal de incidentes](../../analytics/incidents/signal_v0_metrics.json) | `comparacion.<presupuesto>.<ventana>.recall`, `.detectados` |
| Recall de la señal por banco | 3.2.11 | [métricas de la señal de incidentes](../../analytics/incidents/signal_v0_metrics.json) | recall por banco |

## Secciones 3.3 y 3.4. Discusión y conclusiones

| Afirmación o figura | Sección | Artefacto | Claves o funciones |
| :--- | :--- | :--- | :--- |
| *Gap* en estrellas por banco, de +0.10 en el Banco Verde a +0.26 en el Banco Azul | 3.3.1, 3.4.1 | [resultados del puntaje del texto](../../analytics/calibration/tnss_score_v0_metrics.json) | `estimaciones.gap_clase` (`ppi`, por banco y corpus) |
| Intervalos de PPI de 2 a 4 veces más estrechos que el oro solo en el corpus y de 1.5 a 5.7 veces por banco | 3.3.4 | [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json) y [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) | `objetivos.neg` y `objetivos.estrellas_difiere`, `corpus` y `por_banco.<banco>` (`ppi.ancho`, `solo_oro.ancho`) |
| Muestras sin etiqueta de PPI: 99 018 filas (plata, Gemini) y 99 789 filas (muestra nueva, RoBERTuito), con 794 etiquetas del *dev* aleatorio | 3.3.4, 3.4.1 | [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) y [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json); [estimador de PPI](../../../experiments/analytics/src/voc_analytics/calibration/ppi.py) | `n_oro`, `n_plata`, `celdas`; `unlabeled()`, `cell()`, `combine()` |
| Índice de Rand ajustado entre semillas de UMAP, de 0.40 a 0.975, y 0.113 en la configuración que colapsa | 3.3.5 | [métricas del piloto de tópicos](../../analytics/topics/topics_pilot_v0_metrics.json) | ARI entre semillas por configuración |
| Validación única de la cola de revisión: una persona corrigió el 18.3 % [14.6, 22.6] de lo enviado | 3.3.6 | [validación de la cola de revisión](../../analytics/incidents/hitl_validation_v0_metrics.json) | tasa de corrección con su IC |

## Capítulo 4. Despliegue y operativización

| Afirmación o figura | Sección | Artefacto | Claves o funciones |
| :--- | :--- | :--- | :--- |
| Toda la infraestructura de extracción, inferencia y portal se declara como código en Pulumi | 4.1.1, 4.1.4 | [programa de infraestructura](../../../infra/__main__.py) | programa principal del stack |
| El cliente del protocolo de la tienda clasifica cada respuesta (página con cursor, final, vacía, limitación de ritmo, error) | 4.1.2 | [cliente del protocolo de Google Play](../../../services/ingestion-worker/src/ingestion_worker/playstore_protocol.py) | `PageClassification`, `RpcPageResult`, `RateLimitedError` |
| Pub/Sub con retención de 7 días y cola de mensajes fallidos tras 5 intentos | 4.1.3 | [Pub/Sub en la infraestructura](../../../infra/modules/pubsub.py) | `create_pubsub_resources` |
| La respuesta del banco saludaba por su nombre de pila al autor de la reseña en el 82.5 % de los casos medidos (249 de 302), por eso se descarta antes de sanitizar | 4.1.3 | [política de sanitización del servicio](../../../services/sanitization-pipeline/README.md#política-de-sanitización-decisión-basada-en-datos) | tabla de la política de sanitización |
| *Quality gates* de la integración continua (Ruff, Pyrefly, Bandit, pytest con cobertura, imágenes, portal) | 4.1.4 | [flujo de integración continua](../../../.github/workflows/ci.yaml) | trabajo `quality` |
| Paquete de contratos: cada tabla y cada mensaje como modelo tipado | 4.2.1 | [contratos de predicciones](../../../packages/voc-common/src/voc_common/predictions_v3.py) | `ReviewPrediction`, `ReviewAspects`, `TopicAssignment` |
| Lógica portada de los experimentos sin cambiar el criterio (política de revisión) | 4.2.1 | [lógica portada de la política de riesgo](../../../packages/voc-nlp/src/voc_nlp/policy.py) | `point_for`, `propose_risk_policy`, `next_risk_policy` |
| Imagen de inferencia con varios comandos (predecir el día, monitorear, entrenar, volver a predecir, promover) | 4.2.1 | [comandos de la inferencia](../../../services/ml-inference/src/ml_inference/__main__.py) | `parser`, `main` |
| Carga única del histórico a BigQuery el 25 de octubre de 2026 (≈2.65 millones de filas de sentimiento, ≈700 000 de familias, algo más de un millón de asignaciones de tópicos) | 4.2.2 | [carga única del histórico](../../../services/ml-inference/src/ml_inference/load_local.py) | `LocalBackfill`, `Loader` |
| *Re-scoring* desde GCP en la GPU de Kaggle, con *dataset* privado por corrida que se borra al terminar | 4.2.2 | [*re-scoring*](../../../services/ml-inference/src/ml_inference/rescore.py) | `KaggleApiClient`, `kernel_script`, `wait_for` |
| *Delta* diario en pasos en serie, con un modelo en memoria a la vez | 4.2.2, figura 4.2 | [*delta* diario](../../../services/ml-inference/src/ml_inference/delta.py) | `run_delta`, `peak_memory_mib` |
| Programación de los Jobs (sanitización 08:30, *delta* 09:30, monitor los lunes 10:30) | 4.2.2, 4.2.4, figura 4.2 | [programación de los Jobs](../../../infra/modules/cloud_scheduler.py) | `create_scheduler_jobs` |
| Gemini solo etiqueta lo que nunca etiquetó; re-etiquetar el histórico exige aprobación y tope; plata reciente de 20 000 textos con tope de costo (2 USD al corte del reporte; 3 USD desde el 30 de noviembre) | 4.2.2, 4.2.3, tabla 4.1 | [configuración de la inferencia](../../../services/ml-inference/src/ml_inference/config.py) | `InferenceSettings.recent_silver_max_usd`, tamaño de la plata reciente |
| Regla de promoción con diferencia pareada de κ y macro-F1 y *bootstrap* estratificado de 2 000 réplicas; regreso y registro de quién decidió | 4.2.3, figura 4.3 | [ciclo de vida](../../../services/ml-inference/src/ml_inference/lifecycle.py) | `check_promotion`, `PromotionCheck`, `build_curve` |
| Receta de reentrenamiento desde el modelo base público, con semilla fija, plata, revisiones humanas y plata reciente de Gemini | 4.2.3 | [entrenamiento](../../../services/ml-inference/src/ml_inference/training.py) | `Training`, `TrainingSet`, `run_training` |
| Re-ajuste trimestral de tópicos y curaduría por pares antes de activar una versión | 4.2.3 | [re-ajuste de tópicos](../../../services/ml-inference/src/ml_inference/topics_refit.py) | `is_due`, `TopicsRefit`, `catalog` |
| Alertas y avisos en dos tópicos de Pub/Sub, sin texto, y correo de Cloud Monitoring con los comandos de respaldo | 4.2.4 | [alertas en la infraestructura](../../../infra/modules/alerting.py) | `create_alerting_resources`, `AlertTopic` |
| Subidas de revisión por deriva, tope semanal y doble revisión: parámetros nulos en la política vigente | 4.2.5, figura 4.4 | [políticas en el contrato](../../../packages/voc-common/src/voc_common/policies.py) | `RiskPolicy`, `HitlBoost`, `DriftPolicy` |
| La API solo lanza Jobs con argumentos armados en el servidor desde una lista cerrada y con motivo obligatorio | 4.2.6 | [lanzamiento de Jobs desde la API](../../../services/api-backend/src/api_backend/jobs.py) | `CloudRunJobs`, `JobRunner` |
