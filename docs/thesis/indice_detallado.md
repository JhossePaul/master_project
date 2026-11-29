# Índice detallado de la tesis (propuesta para aprobar)

> **Estado (2026-11-28):** propuesta. Se redacta capítulo por capítulo cuando el autor la aprueba. Formato: Markdown en `docs/thesis/`; las figuras van como tablas generadas de los JSON de `docs/analytics/`, con su especificación para dibujarlas en D3 cuando se haga la sección del portal.

**Título:** *Label Noise Bias* y *Satisfaction Gap* en reseñas de apps bancarias mexicanas: estimación con PPI y operación con MLOps y revisión humana.

**Aporte (aprobado, opción A):** las estrellas de Google Play son una etiqueta ruidosa del sentimiento del texto. En cinco apps bancarias mexicanas, el 12.5 % de las reseñas tiene estrellas distintas de su texto, según un oro humano anotado a ciegas. La tesis mide ese sentimiento por separado con un modelo propio (RoBERTuito ajustado con etiquetas de Gemini), que empata con Gemini en un *test* de una sola evaluación (κ 0.929 contra 0.943) sin costo por texto. Estima con PPI la brecha entre estrellas y texto por banco, con intervalos válidos. Después lo opera con calibración y revisión humana, monitoreo de deriva, registro de modelos y gobernanza.

**Extensión objetivo:** ~30 000 palabras (rango aprobado: 25 000 a 35 000). Entre corchetes, la extensión de cada parte.

---

## Portada y resumen [~400]

* Título, autor, programa, asesor y año (de `thesis.json`; el programa, el asesor y el año quedan como marcadores hasta que el autor los dé).
* Resumen en español (~250 palabras): problema, datos, método, resultados con 4 o 5 cifras y aporte. Palabras clave.

## 1. Introducción [~3 000]

1.1 **Contexto.** Las reseñas de apps como voz del cliente de la banca móvil en México. Por qué las estrellas no bastan: hay quejas concretas escondidas en calificaciones altas (*Obligatory 5-Star*). Declaración de patrocinio: la maestría la patrocinó uno de los bancos, que recibe los beneficios del trabajo; los bancos se nombran con seudónimos y se acepta que se puede inferir el del patrocinador.
1.2 **Problema.** Medir el sentimiento del texto separado de las estrellas, a escala (2.6 M de reseñas) y con poco esfuerzo humano (~1 700 etiquetas de oro).
1.3 **Preguntas de investigación** P1 a P4 (las aprobadas).
1.4 **Aporte** (el aprobado) y lo que **no** se alcanzó: la detección automática de incidentes del planteamiento original (*Incident Analyzer*) pasó a trabajo futuro, con el porqué.
1.5 **Alcance, límites y consideraciones éticas:** solo agregados, sin texto de reseñas; sanitización y riesgos (enlace a la FMEA).
1.6 **Estructura del documento.**

* Tabla 1.1: los cinco bancos con su seudónimo y color (sin nombres reales).
* Fuentes: el aporte del autor, [`epics.md`](../backlog/epics.md), [la historia de los resultados](../analytics/README.md).

## 2. Antecedentes [~5 000]

2.1 **Reseñas de apps y voz del cliente.** Incongruencia entre calificación y texto (Gantayat y Mohapatra, 2017; Abaliyan et al., 2026; *Beyond Stars*, 2025; Molla et al., 2026 en apps bancarias).
2.2 **Aprendizaje con etiquetas ruidosas.** Taxonomía (Song et al., 2023), corrección de pérdida (Patrini et al., 2017), *confident learning* (Northcutt et al., 2021), *label smoothing* (Szegedy et al., 2016; Müller et al., 2019) y Delora (Yuan et al., 2025) con LoRA (Hu et al., 2022).
2.3 **Modelos de lenguaje para el español.** BERT y RoBERTa (Devlin et al., 2019; Liu et al., 2019), BETO (Cañete et al., 2020), RoBERTuito y `pysentimiento` (Pérez et al., 2022), con su licencia.
2.4 **Los LLM como anotadores y la destilación.** Gilardi et al. (2023) y otros; destilación (Hinton et al., 2015); anclaje del anotador.
2.5 **Acuerdo, incertidumbre y calibración.** κ (Cohen, 1960; Landis y Koch, 1977), *bootstrap* (Efron y Tibshirani, 1993), calibración y ECE (Guo et al., 2017; Naeini et al., 2015).
2.6 **Clasificación con rechazo y revisión humana.** Chow (1970), Geifman y El-Yaniv (2017).
2.7 **Inferencia con predicciones (PPI).** Angelopoulos et al. (2023) y PPI++.
2.8 **Tópicos.** BERTopic, Sentence-BERT y MiniLM, UMAP y HDBSCAN.
2.9 **MLOps, deriva y documentación.** Sculley et al. (2015), Kreuzberger et al. (2023), Gama et al. (2014), z robusto y PSI, Model Cards y Datasheets (Mitchell et al., 2019; Gebru et al., 2021), NIST AI RMF.
2.10 **Hueco que cubre la tesis.** No hay trabajo en español para apps bancarias que separe el sentimiento del texto de las estrellas con intervalos válidos y lo opere.

* Solo se citan entradas verificadas (`references.json`); lo que no se verifique se retira del texto.

## 3. Análisis

### 3.1 Metodología [~6 000]

3.1.1 **Diseño general:** la estrategia de oro y plata (un oro humano mide; una plata del LLM entrena), la estratificación por banco y periodo, y la regla de "una sola evaluación del *test*" fijada antes de mirar. Diagrama Mermaid del flujo de la experimentación.
3.1.2 **Corpus:** 2 649 047 reseñas, 2011-04 a 2026-10, cinco bancos, la sanitización y los límites (fecha de última edición, PII residual).
3.1.3 **Análisis exploratorio:** la longitud predice las estrellas, la concentración de textos, el idioma y los picos.
3.1.4 **Reglas de elegibilidad:** por tarea, con código de motivo; el léxico de una palabra.
3.1.5 **Etiquetado:** la guía (clases, regla de la queja concreta), el piloto de Gemini, el anclaje y la anotación a ciegas, el oro (particiones) y la plata, y el segundo anotador.
3.1.6 **Modelos candidatos y protocolo:** la escalera (de las estrellas a Gemini), las métricas (κ, F1, recall de `NEG`), el *bootstrap* pareado y la regla de decisión, con la carga de la prueba en el modelo caro.
3.1.7 **Calibración y revisión humana:** *temperature scaling*, ECE, la curva de cobertura y riesgo, y el umbral configurable.
3.1.8 **Estimación poblacional con PPI** y definición del *gap* en estrellas (`NEG` = 1, `NEU` = 3, `POS` = 5).
3.1.9 **Familias de aspectos y tópicos:** las 11 familias con Gemini, BERTopic por cláusulas y la estabilidad entre semillas.
3.1.10 **Escala y monitoreo:** los *benchmarks*, la línea base de deriva (z ≥ 4, PSI ≥ 0.25) y los umbrales del modelo.

* Tabla 3.1: particiones del oro. Tabla 3.2: modelos candidatos. Tabla 3.3: elegibilidad por tarea.
* Fuentes: reportes de EDA, [reglas de elegibilidad](../analytics/eda/eligibility_rules.md), `labeling/`, [protocolo de modelos](../analytics/sentiment/sentiment_models_protocol.md), diseños de calibración, tópicos y escala.

### 3.2 Resultados [~7 000]

Cada resultado responde a una pregunta; los negativos van con el mismo peso que los positivos.

3.2.1 **Las estrellas como etiqueta (P1):** 12.5 % de estrellas distintas del texto, 5.7 % de incongruencia en los extremos, κ 0.68 de las estrellas contra el oro; la dirección (10.5 % del texto más negativo contra 0.9 % más positivo); el 28.5 % de las 4★ es `NEG`.
3.2.2 **Calidad de las etiquetas:** κ humano–Gemini 0.92, segundo anotador (0.81 y 0.87), consistencia del anotador (0.93) y el anclaje (+7 puntos).
3.2.3 **Competencia de modelos (P2):** la escalera en el *dev*; los encoders sin ajuste no superan a las estrellas; el modelo clásico compite; RoBERTuito ajustado con la plata gana al clásico y queda a +0.021 de Gemini.
3.2.4 **Resultados negativos de los modelos:** Delora es peor que el ajuste simple (−0.04 a −0.05 de κ) y se descarta, con los errores del paper en las Eq. 5 y 6; el *label smoothing* empata y calibra peor.
3.2.5 **La evaluación única en el *test*:** κ 0.929 contra 0.943, diferencia no significativa, sin diferencia en `NEG`; la regla elige a RoBERTuito.
3.2.6 **Calibración y revisión humana:** ECE de ~0.025 a ~0.01; con el 90 % de cobertura, el error entre lo aceptado baja de 2.8 % a 0.4 % con ~350 textos por semana; los casos difíciles.
3.2.7 **El *Satisfaction Gap* por banco (P3):** *gap* de +0.21 [0.17, 0.24] estrellas en el corpus, de +0.10 a +0.27 por banco; intervalos con PPI de 2 a 4 veces más estrechos que con el oro solo; por qué se descartaron 1 + 4·p(`POS`) y el α.
3.2.8 **Familias y tópicos:** prevalencia y κ por familia (0.55 a 0.86); la inestabilidad de los tópicos entre semillas (resultado negativo) y el diseño híbrido.
3.2.9 **Escala y costo:** 22.6 textos/s en Cloud Run, ~9 min en la T4, $0.091 por 1 000 textos de familias.
3.2.10 **Temas por día y la señal de incidentes (resultado no alcanzado):** la comparación de ventanas como hallazgo exploratorio; por qué no se pudo validar un detector.

* Figuras: 3.1 matriz de estrellas contra clase del oro; 3.2 escalera de modelos con κ e IC; 3.3 matriz de confusión en el *test*; 3.4 confiabilidad antes y después de la temperatura; 3.5 cobertura y riesgo; 3.6 ancho del IC con PPI frente al oro solo; 3.7 *gap* por banco; 3.8 elegibilidad por banco; 3.9 prevalencia y κ de las familias; 3.10 estabilidad de los tópicos; 3.11 costos y *benchmarks*; 3.12 comparación de ventanas de la señal.
* Fuentes: [registro de decisión](../analytics/decision_record.md) y los reportes de cada etapa, con sus JSON.

### 3.3 Discusión [~2 500]

3.3.1 **Qué significa el ruido de las estrellas** para quien lee las calificaciones (el sesgo es asimétrico: el texto es más negativo que las estrellas).
3.3.2 **Un modelo propio frente a un LLM:** las diferencias de ~0.02 quedan por debajo del ruido entre anotadores; el costo, la dependencia y la licencia deciden.
3.3.3 **Por qué el aprendizaje robusto al ruido no ayudó aquí:** la plata del LLM ya es limpia; el ruido de las estrellas depende del texto.
3.3.4 **PPI como puente** entre pocas etiquetas humanas y un KPI con intervalo.
3.3.5 **Amenazas a la validez:** un solo anotador principal, fecha de última edición, sesgo del anotador, licencia no comercial, familias de un LLM, PII residual, la tesis como foto al 2026-10.

### 3.4 Conclusiones [~1 500]

* Respuesta a P1 a P4, en una o dos frases cada una.
* Aporte, en el lenguaje de la introducción.
* **Trabajo futuro:** la detección de incidentes (series, umbrales, validación con medios), un segundo anotador a escala, un modelo con licencia comercial, el κ trimestral humano cuando la muestra llegue a 300 y el cruce con redes sociales.

## 4. Despliegue y operativización

### 4.1 Sistema de extracción y sanitización [~2 500]

4.1.1 **Requisitos:** reanudable, idempotente, de mínimo privilegio y dentro del free tier.
4.1.2 **Ingesta desde Google Play:** el cliente, el estado por página, los modos histórico e incremental, y la carga histórica completa (5 bancos hasta agotar el cursor).
4.1.3 **Sanitización:** Pub/Sub, regex, `MERGE` en BigQuery, el *ledger* de recibos y el *replay*; qué detecta y qué no (nombres de personas: 0 de 1 000).
4.1.4 **Infraestructura como código y CI:** Pulumi (54 recursos), *quality gates*.
4.1.5 **Lo aprendido en la puesta en marcha.**

* Figura 4.1: diagrama Mermaid de extracción y sanitización.
* Fuentes: [cierre de EPIC-1 a EPIC-4](../backlog/epics.md#cierre-de-las-épicas-1-a-4), [contrato de ingesta](../contracts/ingestion_v2.md), [despliegue](../operations/deployment.md), [carga histórica](../operations/full_backfill.md).

### 4.2 Sistema de MLOps y AIOps [~4 000]

4.2.1 **De la experimentación a producción:** el paquete compartido que porta los criterios de EPIC-5 sin cambiarlos, el contrato de salidas v3.
4.2.2 **Inferencia:** el *backfill* en Kaggle desde GCP y el delta diario en Cloud Run.
4.2.3 **Ciclo de vida del modelo:** el registro, la promoción y el regreso, y el reentrenamiento.
4.2.4 **Monitoreo (AIOps):** la deriva por banco, el acuerdo con Gemini, la validación de las familias y el κ humano trimestral; cifras de operación al 2026-11-28 (acuerdo de 0.970 a 0.982, familias 0.553, 22 de 300 revisiones, 5 alertas abiertas).
4.2.5 **Revisión humana en operación:** la cola calibrada, el modo ciego, las subidas por deriva, la curaduría de aspectos y tópicos, y la vuelta al oro.
4.2.6 **El portal:** roles e IAP, cockpit, explorador con búsqueda semántica y explicación por oclusión, administración de políticas y la página de MLOps.
4.2.7 **Gobernanza:** Model Card, Data Card y FMEA.

* Figuras 4.2 a 4.4: diagramas Mermaid del flujo diario, del ciclo de vida del modelo y del bucle HITL. Tabla 4.1: costo de operación.
* Fuentes: [`epic_6.md`](../backlog/epic_6.md), [contrato v3](../contracts/analytics_outputs_v3.md), [`epic_7.md`](../backlog/epic_7.md) y el portal.

## 5. Referencias

* Generadas de `references.json`, en APA 7; solo entradas verificadas.

## Glosario [~1 000]

* Cada término una vez: *gold* y *silver labels*, κ, ECE, *temperature scaling*, *coverage*, PPI, *drift*, PSI, HITL, *backfill*, delta, familia, tópico, *Label Noise Bias*, *Satisfaction Gap*, *Obligatory 5-Star*…

---

## Convenciones de la redacción

* **Bancos:** Banco Azul, Verde, Rojo, Morado y Gris, siempre. El nombre real aparece solo en la declaración de patrocinio de la introducción.
* **Citas:** APA 7 en el texto, con enlace a su entrada de `05_referencias.md`.
* **Cifras:** cada una con su fuente (reporte o JSON de `docs/analytics/`) en la nota de la tabla o al final del párrafo.
* **Figuras:** número por capítulo, leyenda, "Cómo leerla", fuente y, si corresponde, intervalo. En esta versión, la figura es una tabla con los datos del JSON; el registro `figuras.json` dice qué gráfica de D3 la dibujará.
* **Lenguaje común:** sin códigos del backlog; los modelos por su nombre ("RoBERTuito ajustado con la plata de Gemini").
