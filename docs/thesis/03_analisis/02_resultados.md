# 3.2 Resultados

Esta sección presenta lo que se midió, en el orden de las preguntas. Las subsecciones 3.2.1 y 3.2.2 responden a P1; de la 3.2.3 a la 3.2.5, a P2; la 3.2.7, a P3, y las 3.2.6, 3.2.8, 3.2.9 y 3.2.10 aportan la evidencia de P4. Los resultados negativos van con el mismo detalle que los positivos, porque de ellos salieron varias decisiones; la interpretación queda para la sección 3.3. Las cifras son las del cierre de la experimentación (2026-10-23), sobre el corpus de 2 649 047 reseñas tomado el 2026-10-16; las de la operación van en el capítulo 4. Cada figura es, en esta versión, una tabla con los datos del JSON que la dibujará.

## 3.2.1 Las estrellas como etiqueta

Esta subsección responde a P1: qué tan ruidosas son las estrellas como etiqueta del sentimiento del texto, y en qué dirección.

La medida principal sale del *dev* aleatorio de la segunda ronda del oro: 600 reseñas estratificadas por banco, periodo y estrellas, anotadas a ciegas y ponderadas por el inverso de su probabilidad de inclusión. Con las estrellas convertidas en clase (1–2★ `NEG`, 3★ `NEU`, 4–5★ `POS`), el **12.5 % (EE 1.3)** de los textos evaluables tiene estrellas distintas de su texto y el **5.7 % (EE 1.0)** cae en la incongruencia de los extremos. El κ de las estrellas contra el oro es de **0.68**, con un acuerdo del 83.2 % ([oro, segunda ronda, sección 2](../../analytics/labeling/gold_v1_report.md#2-población-con-dev-aleatorio-n--600)). La cifra es estable: la primera ronda había dado 10.4 % (EE 1.7) y su re-anotación a ciegas 9.9 % (EE 1.7), dentro de unos 1.2 errores estándar combinados ([historia de los resultados, «Qué cifra citar»](../../analytics/README.md#qué-cifra-citar)).

El ruido se concentra en los niveles intermedios (figura 3.1). En el oro, 38 de las 49 reseñas de 3★ y 28 de las 95 de 4★ tienen texto negativo; en las de 5★, 11 de 291. La plata de Gemini, con unas 100 000 filas ponderadas, da la misma forma con más precisión: el texto es negativo en el 73.3 % de las reseñas de 3★, en el **28.5 %** de las de 4★ y en el 2.8 % de las de 5★ ([plata](../../analytics/labeling/silver_v0_report.md#sentimiento-del-texto-por-estrellas-ponderado)).

<!-- figura: fig3_01_estrellas_vs_oro -->
**Figura 3.1.** Estrellas contra la clase del texto: conteos del oro (*dev* aleatorio de la segunda ronda) y proporciones ponderadas de la plata de Gemini.

| Estrellas | Oro `NEG` | Oro `NEU` | Oro `POS` | Oro n | Plata `NEG` | Plata `NEU` | Plata `POS` | Plata, filas |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1★ | 129 | 5 | 1 | 135 | 97.7 % | 0.9 % | 1.2 % | 20 374 |
| 2★ | 22 | 1 | 2 | 25 | 93.4 % | 2.3 % | 3.7 % | 9 348 |
| 3★ | 38 | 7 | 4 | 49 | 73.3 % | 5.8 % | 20.2 % | 11 002 |
| 4★ | 28 | 4 | 63 | 95 | 28.5 % | 3.7 % | 67.3 % | 15 936 |
| 5★ | 11 | 6 | 274 | 291 | 2.8 % | 1.5 % | 95.3 % | 43 266 |

*Cómo leerla:* con una etiqueta perfecta, las 1–2★ serían todas `NEG` y las 4–5★ todas `POS`. Los conteos del oro no son proporciones poblacionales (el diseño sobremuestrea las 3–4★); los de la plata sí están ponderados, y lo que falta para 100 % es `NO_EVALUABLE`.
*Fuente:* [`gold_v1_metrics.json`](../../analytics/labeling/gold_v1_metrics.json), clave `poblacion_dev_aleatorio.confusion_estrellas`; [`silver_v0_metrics.json`](../../analytics/labeling/silver_v0_metrics.json), clave `plata_por_estrellas`.

La **dirección** se estimó en el corpus con *prediction-powered inference* (PPI), que combina las predicciones de un modelo sobre una muestra grande con las 794 etiquetas evaluables del *dev* aleatorio ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)). Con Gemini como predictor, el texto es **más negativo** que las estrellas en el **10.5 % [9.4, 11.5]** de las reseñas y **más positivo** en el **0.9 % [0.7, 1.1]**; con RoBERTuito ajustado, 10.5 % [9.4, 11.7] y 0.8 % [0.5, 1.1]. Las reseñas de 4–5★ con texto negativo son el 4.5 % del corpus; las de 1–2★ con texto positivo, el 0.04 % ([registro de decisión, sección 5](../../analytics/decision_record.md#5-satisfaction-gap-y-estimaciones-p8-9-p8-10); [`ppi_v0_gemini_metrics.json`](../../analytics/calibration/ppi_v0_gemini_metrics.json), claves `objetivos.texto_peor`, `objetivos.texto_mejor` y `objetivos.m_*`). Con PPI, las estrellas distintas del texto son el 11.6 % [10.5, 12.6] con Gemini y el 11.7 % [10.6, 12.8] con RoBERTuito, compatibles con el 12.5 % del oro solo ([calibración, sección 3](../../analytics/calibration/calibration_report.md#3-estimaciones-poblacionales-con-ppi)).

## 3.2.2 Calidad de las etiquetas

Esta subsección sostiene la respuesta a P1 y prepara la de P2: el ruido de las estrellas solo se puede afirmar si el oro es confiable, y la comparación con Gemini necesita saber cuánto discrepan dos personas.

**Gemini contra el oro.** Con la versión vigente del prompt, Gemini coincide con el autor en el 95.7 % del *dev* aleatorio de la segunda ronda, con κ **0.92** (n = 600). Es la mejor estimación, porque ni la guía ni el prompt se ajustaron con esos textos. En el *dev* dirigido, el de los casos difíciles, baja a 0.60. Su punto débil es la clase neutra: acierta 12 de 23 `NEU` ([oro, segunda ronda, sección 3](../../analytics/labeling/gold_v1_report.md#3-gemini-prompt_v3-contra-el-oro)).

**Segundo anotador.** Una persona independiente anotó a ciegas 100 ítems del bloque aleatorio con la misma guía. El acuerdo con el autor fue de κ **0.81** [0.70, 0.91] con cuatro clases y de **0.87** [0.75, 0.96] con tres, en los 94 ítems que ambos juzgaron evaluables. En los 68 ítems del *dev*, Gemini coincidió con el autor (κ 0.91) y con el segundo anotador (0.88) más que ellos entre sí (0.80); las estrellas, 0.67 y 0.76. De los 10 desacuerdos, 4 son textos con elogios y una queja concreta, que la guía manda a `NEG` y una lectura de tono general a `POS` ([oro, segunda ronda, sección 7](../../analytics/labeling/gold_v1_report.md#7-acuerdo-entre-anotadores-gold_v1_a2); [`gold_v1_a2_metrics.json`](../../analytics/labeling/gold_v1_a2_metrics.json), claves `acuerdo_sentimiento` y `dev_contra_modelos`).

**Consistencia y anclaje.** Al re-anotar 50 ítems, el autor repitió su etiqueta en el 96 % (κ **0.93**) ([`gold_v1_metrics.json`](../../analytics/labeling/gold_v1_metrics.json), clave `consistencia_reanotacion`). En la primera ronda, la mitad de las reseñas se anotó viendo la propuesta de Gemini: el acuerdo con Gemini subió de 92.5 % (κ 0.84) a 99.5 % (κ 0.99), **siete puntos**, y la mediana de tiempo bajó de 2.4 s a 1.3 s. Re-anotadas a ciegas, esas reseñas quedaron dos puntos por encima del bloque siempre ciego: el anclaje deja un residuo ([oro, primera ronda, sección 1.4](../../analytics/labeling/gold_v0_report.md#14-anclaje); [`gold_v0_metrics.json`](../../analytics/labeling/gold_v0_metrics.json), clave `anclaje`). Desde entonces todo lo que puede volver al oro se anota a ciegas. El anclaje también infló a los modelos: en las 199 reseñas asistidas, RoBERTuito ajustado daba κ 0.95, y en las 595 nuevas, 0.90 ([oro, segunda ronda, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado)).

Dos hallazgos del etiquetado son negativos. La marca de duda de Gemini aparece en el 3 % de los textos y no separa los casos difíciles ([piloto de Gemini, sección 3](../../analytics/labeling/labeling_pilot_v0.md#3-comportamiento-de-las-etiquetas)). Y la temperatura 0 no hace a Gemini determinista: con la versión compacta del prompt cambió cerca del 5 % de las etiquetas entre dos corridas; con la vigente, la estabilidad es del 99.8 %. Ninguna versión del prompt fue significativamente mejor que otra con 400 reseñas (vigente contra original: +0.017 [−0.012, 0.049] de κ) ([piloto de Gemini, sección 4](../../analytics/labeling/labeling_pilot_v0.md#4-segundo-piloto-salida-compacta-prompt_v1); [`gold_v0_r2_metrics.json`](../../analytics/labeling/gold_v0_r2_metrics.json), claves `estabilidad` y `prompts_vs_oro_r2.v3_menos_v0`).

## 3.2.3 Competencia de modelos

Esta subsección responde a la primera parte de P2: si un modelo propio y barato, ajustado con etiquetas de un LLM, iguala al LLM frente al oro.

La escalera va de las estrellas usadas como clasificador a Gemini como clasificador directo. La figura 3.2 la resume en el *dev* aleatorio (794 textos evaluables) y en el dirigido (297), con IC por *bootstrap* estratificado de 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)).

<!-- figura: fig3_02_escalera -->
**Figura 3.2.** Escalera de modelos en el oro *dev*: κ con IC 95 % en el bloque aleatorio y en el dirigido, macro-F1 y F1 de `NEU` (muestra sin ponderar).

| Modelo | κ *dev* aleatorio [IC 95 %] | κ *dev* dirigido [IC 95 %] | Macro-F1 | F1 `NEU` |
| :--- | :--- | :--- | ---: | ---: |
| Las estrellas como clasificador | 0.684 [0.648, 0.720] | 0.137 [0.079, 0.199] | 0.624 | 0.159 |
| `TextBlob` (léxico en inglés) | 0.017 [0.008, 0.026] | 0.001 [−0.012, 0.014] | 0.078 | 0.074 |
| RoBERTuito sin ajuste | 0.530 [0.495, 0.566] | 0.421 [0.336, 0.497] | 0.603 | 0.154 |
| BETO sin ajuste | 0.600 [0.562, 0.640] | 0.346 [0.274, 0.423] | 0.621 | 0.187 |
| TF-IDF entrenado con las estrellas | 0.708 [0.670, 0.747] | 0.092 [0.017, 0.169] | 0.637 | 0.162 |
| TF-IDF con estrellas y *confident learning* | 0.643 [0.603, 0.684] | 0.152 [0.077, 0.229] | 0.607 | 0.099 |
| TF-IDF con estrellas y corrección *forward* | 0.831 [0.795, 0.865] | 0.141 [0.069, 0.213] | 0.621 | 0.000 |
| TF-IDF con regresión logística entrenado con la plata | 0.869 [0.837, 0.900] | 0.457 [0.376, 0.528] | 0.771 | 0.415 |
| Delora (limpias y RCE), 3 semillas | 0.860–0.874 | 0.383–0.431 | 0.704–0.750 | 0.216–0.350 |
| Delora (solo limpias), 3 semillas | 0.805–0.841 | 0.246–0.395 | 0.613–0.693 | 0.000–0.205 |
| RoBERTuito con *label smoothing* (ε = 0.1), 3 semillas | 0.912–0.915 | 0.630–0.631 | 0.819–0.840 | 0.522–0.583 |
| BETO ajustado con la plata, 3 semillas | 0.912–0.923 | 0.569–0.587 | 0.823–0.846 | 0.533–0.596 |
| **RoBERTuito ajustado con la plata**, 3 semillas | **0.912–0.922** | **0.625–0.638** | 0.821–0.839 | 0.522–0.583 |
| **Gemini como clasificador directo** | **0.933 [0.910, 0.956]** | 0.607 [0.531, 0.680] | 0.892 | 0.731 |

*Cómo leerla:* el bloque aleatorio mide cómo reproduce cada modelo al oro en una muestra representativa; el dirigido, los casos difíciles, y no es poblacional. Con tres semillas se da el rango; el IC de una semilla de RoBERTuito ajustado es de unos ±0.025.
*Fuente:* [`sentiment_models_gold_v1_metrics.json`](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json), claves `oro_dev.<modelo>.muestra` y `oro_dev_dirigido.<modelo>.muestra`.

**Los encoders sin ajuste no superan a las estrellas.** RoBERTuito y BETO de `pysentimiento`, tal como se publican ([Pérez et al., 2022](../05_referencias.md#perez2022robertuito); [Cañete et al., 2020](../05_referencias.md#canete2020)), quedan en κ 0.530 y 0.600, con diferencias contra las estrellas de −0.153 [−0.204, −0.102] y −0.084 [−0.134, −0.033]. La causa es de esquema: se entrenaron con tuits cuyo criterio llama neutra a la mezcla de elogio y queja, que la guía marca `NEG`. `TextBlob` no sirve para este corpus (κ 0.017) ([competencia de modelos, sección 1](../../analytics/sentiment/sentiment_models_v0_report.md#1-resultados-en-el-oro-dev)).

**Aprender de las estrellas no alcanza a aprender de la plata.** Un TF-IDF entrenado con las estrellas las reproduce (+0.024 [−0.016, 0.068] sobre ellas). La corrección *forward* con una matriz de transición estimada con la plata ([Patrini et al., 2017](../05_referencias.md#patrini2017)) sube a 0.831, pero nunca predice `NEU` y queda por debajo del TF-IDF entrenado con la plata: −0.039 [−0.070, −0.005]. *Confident learning* ([Northcutt et al., 2021](../05_referencias.md#northcutt2021)) empeora en −0.065 [−0.100, −0.027]; de lo que marcó como ruido, solo el 48 % lo era según la plata ([competencia de modelos, sección 9](../../analytics/sentiment/sentiment_models_v0_report.md#9-escalera-de-ruido-con-tf-idf-m3-m6-y-m7-2026-10-19)).

**El modelo clásico compite.** El TF-IDF con regresión logística entrenado con la plata llega a κ 0.869, +0.186 [0.138, 0.228] sobre las estrellas, con un modelo de 6.8 MB. Un modelo más caro solo lo reemplaza si su diferencia pareada excluye el cero.

**RoBERTuito ajustado gana al clásico y queda cerca de Gemini.** Ajustado con 60 287 textos de la plata, RoBERTuito alcanza κ 0.917 de media (0.912–0.922) y supera al clásico en las tres semillas: +0.048 [0.023, 0.075], +0.043 [0.016, 0.070] y +0.053 [0.030, 0.079]. BETO ajustado empata en el bloque aleatorio, pero queda por debajo en el dirigido (0.578 contra 0.630 de media) y su señal de incertidumbre es peor (3.2.6). Gemini llega a 0.933; su ventaja sobre una corrida de RoBERTuito es de **+0.021 [−0.000, 0.043]**, en el borde y sin excluir el cero, y en el dirigido se invierte: −0.025 [−0.097, 0.049]. La ventaja de Gemini está en `NEU`: acierta 19 de los 30 neutros del *dev*, contra 12 a 14 de RoBERTuito; en `NEG` el recall de los dos es de 0.96 ([oro, segunda ronda, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado); [`sentiment_models_gold_v1_metrics.json`](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json), claves `oro_dev.<modelo>.menos_<modelo>` y `oro_dev_confusion`). En las 123 reseñas donde las estrellas difieren del oro, el clásico acierta el 78.0 %, RoBERTuito del 81.3 al 82.1 % y Gemini el 85.4 % (clave `oro_dev_desgloses.estrellas_distintas_del_oro`).

## 3.2.4 Resultados negativos de los modelos

Esta subsección responde a la segunda parte de P2: si el aprendizaje robusto al ruido ayuda. La respuesta es que no.

**Delora.** El método que motivó el proyecto ([Yuan et al., 2025](../05_referencias.md#yuan2025delora)) separa las muestras limpias de las ruidosas con dos adaptadores LoRA ([Hu et al., 2022](../05_referencias.md#hu2022lora)) sobre el mismo modelo y entrena después el clasificador con las limpias. Aquí la etiqueta ruidosa son las estrellas y la pseudo-etiqueta del detector, la plata. Se adaptó a RoBERTuito (unos 110 millones de parámetros, contra los 8 000 millones del artículo). El detector, elegido contra la plata sin mirar el oro, tuvo una precisión de 0.79 a 0.87 contra el oro *dev* según la semilla, y marcó como ruidosas del 17 al 19 % de las estrellas, cuando la plata discrepa de ellas en el 23.6 % ([competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md#búsqueda-del-detector-de-delora)).

El clasificador resultante fue peor que el ajuste simple en las tres semillas: −0.050 [−0.074, −0.026], −0.052 [−0.080, −0.027] y −0.039 [−0.063, −0.015] de κ, y empató con el clásico (de −0.010 a +0.004). Perdió sobre todo en `NEU` (F1 de 0.28 contra 0.55), en los casos difíciles (κ dirigido de 0.40 contra 0.63) y en calibración (ECE de 0.053 contra 0.035), y costó unas diez veces más: cerca de una hora por semilla en la GPU T4 de Kaggle, contra unos seis minutos ([competencia de modelos, sección 13](../../analytics/sentiment/sentiment_models_v0_report.md#13-m8-delora-completo-2026-10-20)). El mecanismo se ve en la figura 3.1: la segunda etapa entrena con las estrellas, y la clase neutra solo puede salir de las 3★, que casi nunca son texto neutro. Por la regla del protocolo, Delora se descartó.

Al implementarlo se verificaron dos errores del artículo ([competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md#errores-del-paper-en-las-eq-5-y-6)):

* **Ecuación 5.** La probabilidad de muestra limpia se escribe σ(CE_c − CE_n), que da más probabilidad de limpia cuanto peor ajusta el adaptador limpio, en contra de la ecuación 3 y del propio texto. Se implementó σ(CE_n − CE_c); con ese signo el detector alcanza una precisión de 0.93 contra la plata, y con el del artículo quedaría bajo el azar.
* **Ecuación 6.** La pérdida del detector arrastra ese signo, aplica una verosimilitud multiclase a una probabilidad escalar y no dice que el segundo término usa la etiqueta volteada; así escrita, es degenerada. Se implementó una entropía cruzada binaria entre los pares observados y los pares con la etiqueta volteada al azar.

**Label smoothing.** Suavizar las etiquetas de la plata ([Szegedy et al., 2016](../05_referencias.md#szegedy2016); [Müller et al., 2019](../05_referencias.md#muller2019)) con ε de 0.1 y 0.2 empató en clasificación (de −0.000 a +0.002 de κ, todos los IC con el cero) y **calibró peor**, por subconfianza: ECE de 0.052 y 0.103 contra 0.035 ([competencia de modelos, sección 14](../../analytics/sentiment/sentiment_models_v0_report.md#14-m5-m4-robertuito-con-label-smoothing-2026-10-20)). Como las probabilidades deciden la revisión humana, es una pérdida neta.

**Otros intentos.** Un sesgo aditivo a la clase neutra, elegido con la plata reciente, no mejoró en el oro (Δκ medio de −0.001). Limpiar el texto no aportó (+0.008 [−0.005, 0.020]), y ponderar por el número de filas de cada texto quedó en el borde en el bloque aleatorio (+0.013 [0.001, 0.027]) y por debajo en el dirigido (−0.024) ([competencia de modelos, sección 2](../../analytics/sentiment/sentiment_models_v0_report.md#2-limpieza-del-texto-y-ponderación-ablaciones)). Ninguno se adoptó.

## 3.2.5 La evaluación única en el *test*

Esta subsección cierra P2 con la única evaluación del *test*, la partición reservada desde el principio.

La regla, fijada el 2026-10-22 antes de mirar, elegía a Gemini solo si su ventaja en κ era significativa y RoBERTuito perdía en `NEG`; la carga de la prueba estaba en el modelo que cobra cada texto nuevo ([registro de decisión, sección 1](../../analytics/decision_record.md#1-modelo-de-sentimiento-p8-1-p8-2)).

El *test* tiene 594 textos evaluables (de 601): 212 `NEG`, 22 `NEU` y 360 `POS`. RoBERTuito ajustado obtuvo κ **0.929** (media de tres semillas, de 0.925 a 0.932) y Gemini **0.943** [0.917, 0.966]. La diferencia va de **+0.010 a +0.017** según la semilla y **todos los IC 95 % contienen el cero**, en la muestra y ponderados. En `NEG` no hay diferencia (recall de 0.975 contra 0.981; precisión de 0.964 contra 0.977); la ventaja de Gemini está en `NEU`, con 22 ítems ([competencia de modelos, sección 15](../../analytics/sentiment/sentiment_models_v0_report.md#15-evaluación-única-en-el-oro-test-58-2026-10-22); [`sentiment_models_test_metrics.json`](../../analytics/sentiment/sentiment_models_test_metrics.json), claves `modelos`, `m4_media_3_semillas` y `m9_menos_m4_regla`). Las predicciones individuales del *test* no se guardaron, así que no tiene matriz de confusión: la figura 3.3 muestra la del *dev* aleatorio y, al lado, las métricas por clase del *test*.

<!-- figura: fig3_03_confusion -->
**Figura 3.3.** Errores por clase. (a) Matriz de confusión en el *dev* aleatorio (n = 794; el *test* no tiene matriz porque sus predicciones no se guardaron). (b) Métricas por clase en el *test* (n = 594).

(a) *Dev* aleatorio; filas = oro, columnas = predicción.

| Oro | RoBERTuito ajustado (semilla 1): `NEG` / `NEU` / `POS` | Gemini: `NEG` / `NEU` / `POS` |
| :--- | :---: | :---: |
| `NEG` (273) | 263 / 2 / 8 | 263 / 2 / 8 |
| `NEU` (30) | 9 / 12 / 9 | 4 / 19 / 7 |
| `POS` (491) | 2 / 2 / 487 | 4 / 1 / 486 |

(b) *Test*.

| Métrica | RoBERTuito, semilla 1 | Semilla 2 | Semilla 3 | Gemini | Gemini − semilla 1 [IC 95 %] |
| :--- | ---: | ---: | ---: | ---: | :--- |
| κ | 0.929 | 0.925 | 0.932 | 0.943 | +0.014 [−0.010, 0.037] |
| F1 `NEG` | 0.970 | 0.967 | 0.972 | 0.979 | +0.009 [−0.005, 0.024] |
| F1 `NEU` | 0.629 | 0.629 | 0.667 | 0.718 | +0.089 [−0.060, 0.261] |
| F1 `POS` | 0.978 | 0.977 | 0.978 | 0.981 | +0.003 [−0.006, 0.011] |
| Recall `NEG` | 0.976 | 0.972 | 0.976 | 0.981 | +0.005 [−0.014, 0.024] |
| Precisión `NEG` | 0.963 | 0.963 | 0.967 | 0.977 | +0.014 [−0.005, 0.036] |

*Cómo leerla:* en (a), la diagonal son los aciertos; los dos modelos fallan igual en `NEG` y Gemini acierta más neutros. En (b), ningún IC de la diferencia excluye el cero.
*Fuente:* [`sentiment_models_gold_v1_metrics.json`](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json), clave `oro_dev_confusion`; [`sentiment_models_test_metrics.json`](../../analytics/sentiment/sentiment_models_test_metrics.json), claves `modelos.<modelo>.muestra` y `m9_menos_m4_regla`.

El *test* confirmó el *dev* sin optimismo: RoBERTuito pasó de 0.917 a 0.929, Gemini de 0.933 a 0.943, y la brecha media bajó de +0.021 a +0.014. RoBERTuito pierde 5 de las 212 quejas con las semillas 1 y 3 ([registro de decisión, sección 11](../../analytics/decision_record.md#11-límites-y-riesgos-para-la-model-card-y-la-fmea)). Por la regla aprobada, el modelo elegido es **RoBERTuito ajustado con la plata de Gemini**; en producción se usa la semilla 1, la del monitoreo, y el *test* quedó consumido.

## 3.2.6 Calibración y revisión humana

Esta subsección aporta la primera evidencia de P4: si el modelo da probabilidades que permitan decidir qué revisa una persona, y cuánto mejora la revisión.

**Calibración.** Sin calibrar, RoBERTuito ajustado está sobreconfiado: confianza media de 0.995 y exactitud de 0.971 en el *dev*. Con *temperature scaling* ([Guo et al., 2017](../05_referencias.md#guo2017)), una T por semilla ajustada con validación cruzada dentro del *dev*, la T queda entre 1.68 y 1.75 y el ECE poblacional ([Naeini et al., 2015](../05_referencias.md#naeini2015)) baja de **0.023–0.026 a 0.009–0.013**. Para la semilla desplegada, de 0.0256 a 0.0109 en el *dev* (fuera de partición), de 0.0287 a 0.0099 en el *test* y de 0.0188 a 0.0093 en la plata reciente. La mejora es chica: su IC roza el cero en esta semilla ([−0.0178, 0.0014]). En los casos difíciles el ECE sigue alto (0.154 → 0.108), y el *vector scaling* no mejoró a la temperatura ([calibración, sección 1](../../analytics/calibration/calibration_report.md#1-calibración-decidido); [`calibration_v0_metrics.json`](../../analytics/calibration/calibration_v0_metrics.json), clave `modelos.<modelo>.temperature`; [`sentiment_models_test_metrics.json`](../../analytics/sentiment/sentiment_models_test_metrics.json), clave `ece_m4`).

<!-- figura: fig3_04_confiabilidad -->
**Figura 3.4.** Confiabilidad de RoBERTuito ajustado (semilla desplegada) en el *dev* aleatorio, antes y después de la temperatura, ponderada por población.

| Intervalo de confianza | Sin calibrar: n / peso / confianza / acierto | Con temperatura: n / peso / confianza / acierto |
| :---: | :--- | :--- |
| 0.4–0.5 | — | 2 / 0.0013 / 0.4743 / 0.1145 |
| 0.5–0.6 | 5 / 0.0030 / 0.5546 / 0.0500 | 6 / 0.0045 / 0.5581 / 0.6282 |
| 0.6–0.7 | 2 / 0.0020 / 0.6756 / 1.0000 | 4 / 0.0026 / 0.6731 / 0.7287 |
| 0.7–0.8 | 2 / 0.0010 / 0.7433 / 1.0000 | 11 / 0.0076 / 0.7458 / 0.3955 |
| 0.8–0.9 | 10 / 0.0075 / 0.8582 / 0.4783 | 20 / 0.0191 / 0.8626 / 0.5294 |
| 0.9–1.0 | 775 / 0.9866 / 0.9984 / 0.9778 | 751 / 0.9650 / 0.9870 / 0.9881 |
| **ECE** | **0.0256** | **0.0109** |

*Cómo leerla:* en un modelo calibrado, confianza y acierto coinciden en cada intervalo. Casi todo el peso está en el último, donde la temperatura baja la confianza de 0.9984 a 0.9870 y la acerca al acierto; los intervalos bajos tienen de 2 a 20 casos y son ruidosos.
*Fuente:* [`calibration_v0_metrics.json`](../../analytics/calibration/calibration_v0_metrics.json), claves `modelos.M4_robertuito_s1_ppi.sin_calibrar.fiabilidad` y `modelos.M4_robertuito_s1_ppi.temperature.dev_fuera_de_particion.fiabilidad`.

**Cobertura y riesgo.** La señal de revisión es la probabilidad máxima calibrada: se aceptan las predicciones más seguras y las demás van a revisión, como en la clasificación con rechazo ([Chow, 1970](../05_referencias.md#chow1970); [Geifman y El-Yaniv, 2017](../05_referencias.md#geifman2017)). Un ensamble de tres semillas no mejora en la práctica y BETO ajustado da el doble de área bajo la curva de riesgo.

<!-- figura: fig3_05_cobertura_riesgo -->
**Figura 3.5.** Cobertura y riesgo de RoBERTuito ajustado (semilla desplegada, calibrado): error entre lo aceptado en el *dev* aleatorio (ponderado, con IC 95 %) y en el dirigido.

| Cobertura objetivo | Cobertura real | Riesgo, aleatorio [IC 95 %] | Umbral | Errores que van a revisión | Riesgo, dirigido | Revisiones por semana |
| :---: | ---: | :--- | ---: | ---: | ---: | ---: |
| 100 % | 1.000 | 2.86 % | 0.439 | 0 % | 22.9 % | 0 |
| 98 % | 0.981 | 2.01 % [0.93, 3.25] | 0.852 | 31.1 % | 22.3 % | ~70 |
| 95 % | 0.950 | 0.53 % [0.11, 1.62] | 0.936 | 82.5 % | 20.5 % | ~175 |
| **90 %** | **0.901** | **0.42 % [0.03, 1.06]** | **0.974** | **86.6 %** | **18.3 %** | **~350** |
| 85 % | 0.851 | 0.45 % [0.03, 1.12] | 0.983 | 86.6 % | 18.2 % | ~520 |
| 80 % | 0.801 | 0.40 % [0.00, 1.09] | 0.985 | 88.8 % | 17.2 % | ~700 |

*Cómo leerla:* bajar la cobertura manda más textos a revisión y baja el error de lo aceptado. En el bloque aleatorio la curva se aplana después del 90 %; en el dirigido apenas baja. Las revisiones por semana son (1 − cobertura) × 3 492.8 textos únicos por semana, el volumen de agosto a octubre de 2026.
*Fuente:* [`selective_v0_metrics.json`](../../analytics/calibration/selective_v0_metrics.json), claves `modelos.M4_robertuito_s1_ppi.por_cobertura`, `modelos.M4_robertuito_s1_ppi.dirigido.por_cobertura` y `volumen`.

Con el 90 % de cobertura, el error entre lo aceptado baja de 2.86 % a **0.42 % [0.03, 1.06]**, el 86.6 % de los errores cae en revisión y la carga es de **~350 textos por semana**. Revisar más casi no ayuda (0.40 % al 80 %), porque queda entre el 11 y el 14 % de errores con mucha confianza. El autor fijó el 90 % como valor por defecto de un parámetro configurable ([calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido)).

**Los casos difíciles.** En el *dev* dirigido el error entre lo aceptado es de **~23 % sin revisión** (22.9–23.2 % según la semilla) y de **~17–18 % revisando el 20 % menos seguro** (17.2–18.5 %): ahí la confianza calibrada vale menos ([`selective_v0_metrics.json`](../../analytics/calibration/selective_v0_metrics.json), clave `modelos.<modelo>.dirigido`). La marca de duda de Gemini, como alternativa, no apareció en ninguna de 199 reseñas.

**Una semana real.** El umbral se probó una vez con la última semana completa del corpus (2026-10-05 a 2026-10-11), revisada por el autor a ciegas. Con el mismo umbral, la cola fue de 387 textos: la cobertura real fue de **86.4 %**, no de 90 %. De la cola, 31 textos (8.0 %) no eran evaluables, y en los 356 restantes la revisión corrigió el **18.3 % [14.6, 22.6]** (65 de 356), menos que el 24.9 % esperado del *dev* y fuera de su IC. La corrección se concentra en lo predicho `POS` que era una queja: el 32.8 % de esas predicciones (45 de 137), contra el 20.8 % de las `NEU` y el 5.4 % de las `NEG`. La cola tomó unos 80 minutos activos, más que los 40 a 60 estimados ([temas por día y versiones, sección 6](../../analytics/incidents/incidents_report.md#6-validación-única-de-la-cola-hitl-heredada-de-56); [`hitl_validation_v0_metrics.json`](../../analytics/incidents/hitl_validation_v0_metrics.json), claves `cobertura_real_semana`, `tasa_correccion` y `por_prediccion`).

## 3.2.7 El *Satisfaction Gap* por banco

Esta subsección responde a P3: cómo estimar la brecha entre estrellas y texto por banco, con intervalos válidos, con unas 1 700 etiquetas humanas.

**Las estimaciones no dependen del predictor.** PPI se corrió con dos predictores: Gemini sobre la plata (99 018 filas) y RoBERTuito calibrado sobre una muestra nueva (99 789 filas), necesaria porque PPI exige que la muestra sin etiqueta sea independiente del entrenamiento del predictor. Se usó PPI++, que ajusta por celda el peso de las predicciones y nunca deja el intervalo más ancho que el del oro solo ([Angelopoulos et al., 2026](../05_referencias.md#angelopoulos2026ppiplus)), en 19 celdas de banco y periodo. Los dos predictores dan cifras compatibles entre sí y con el oro solo (tabla 3.4).

**Tabla 3.4.** Estimaciones en el corpus con PPI y dos predictores, frente al oro solo.

| Medida | PPI con Gemini | PPI con RoBERTuito ajustado | Oro solo |
| :--- | :--- | :--- | :--- |
| Texto `NEG` | 27.4 % [26.6, 28.2] | 26.3 % [25.4, 27.2] | 27.0 % [23.7, 30.2] |
| Estrellas distintas del texto | 11.6 % [10.5, 12.6] | 11.7 % [10.6, 12.8] | 12.1 % [9.7, 14.5] |
| Incongruencia en los extremos | 4.7 % [4.1, 5.4] | 4.8 % [4.2, 5.5] | 5.2 % [3.6, 6.9] |
| Texto más negativo que las estrellas | 10.5 % [9.4, 11.5] | 10.5 % [9.4, 11.7] | 11.0 % [8.7, 13.4] |
| Texto más positivo que las estrellas | 0.9 % [0.7, 1.1] | 0.8 % [0.5, 1.1] | 1.0 % [0.4, 1.7] |
| Brecha neta ordinal (de −2 a +2) | −0.142 [−0.158, −0.126] | −0.138 [−0.154, −0.122] | −0.150 [−0.187, −0.112] |

*Fuente:* [`ppi_v0_gemini_metrics.json`](../../analytics/calibration/ppi_v0_gemini_metrics.json) y [`ppi_v0_m4_metrics.json`](../../analytics/calibration/ppi_v0_m4_metrics.json), claves `objetivos.<medida>.corpus`; el oro solo es el del archivo de Gemini.

**El ancho de los intervalos.** En el corpus, según la medida, los intervalos con PPI son **de 2.0 a 4.1 veces más estrechos** que con el oro solo; por banco, en el texto `NEG` y en las estrellas distintas del texto, **de 1.5 a 5.7 veces** (figura 3.6). PPI ayuda menos en 2023–2024 y en las medidas raras, donde el oro casi no tiene casos ([calibración, sección 3.1](../../analytics/calibration/calibration_report.md#31-con-gemini-opción-a-hecho)).

<!-- figura: fig3_06_ancho_ppi -->
**Figura 3.6.** Ancho del IC 95 % con PPI frente al oro solo, en puntos porcentuales, para el texto `NEG` y las estrellas distintas del texto. Entre paréntesis, cuántas veces más estrecho es el intervalo de PPI.

| Ámbito | `NEG`: oro solo | `NEG`: PPI Gemini | `NEG`: PPI RoBERTuito | Estrellas ≠ texto: oro solo | Estrellas ≠ texto: PPI Gemini | Estrellas ≠ texto: PPI RoBERTuito |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Banco Azul | 15.3 | 3.5 (4.4×) | 4.5 (3.4×) | 11.1 | 6.3 (1.8×) | 6.4 (1.7×) |
| Banco Rojo | 12.5 | 3.4 (3.7×) | 3.1 (4.0×) | 8.5 | 3.1 (2.8×) | 2.6 (3.3×) |
| Banco Verde | 10.5 | 3.3 (3.2×) | 3.0 (3.5×) | 8.4 | 1.9 (4.5×) | 3.5 (2.4×) |
| Banco Gris | 13.3 | 2.3 (5.7×) | 3.4 (3.9×) | 10.8 | 2.3 (4.7×) | 2.6 (4.2×) |
| Banco Morado | 11.6 | 4.4 (2.6×) | 4.8 (2.5×) | 10.2 | 4.8 (2.1×) | 6.9 (1.5×) |
| **Corpus** | 6.5 | 1.6 (4.1×) | 1.8 (3.6×) | 4.8 | 2.1 (2.3×) | 2.3 (2.1×) |

*Cómo leerla:* un ancho menor es una estimación más precisa con las mismas 794 etiquetas humanas. La razón usa el ancho del oro solo de cada archivo, que difiere del otro en la tercera decimal.
*Fuente:* [`ppi_v0_gemini_metrics.json`](../../analytics/calibration/ppi_v0_gemini_metrics.json) y [`ppi_v0_m4_metrics.json`](../../analytics/calibration/ppi_v0_m4_metrics.json), claves `objetivos.neg` y `objetivos.estrellas_difiere`, en `corpus` y `por_banco.<banco>` (`ppi.ancho`, `solo_oro.ancho`).

**El gap en estrellas.** El KPI es el promedio de estrellas menos el puntaje del texto (`NEG` = 1, `NEU` = 3, `POS` = 5), estimado con PPI y RoBERTuito calibrado. En el corpus, las estrellas promedian 4.087 [4.077, 4.097] y el texto 3.878 [3.842, 3.913]: las estrellas quedan **+0.21 [0.17, 0.24]** por encima de lo que expresa el texto; con el oro solo, +0.23 [0.16, 0.30], con un intervalo 2.2 veces más ancho ([calibración, sección 3.5](../../analytics/calibration/calibration_report.md#35-puntaje-continuo-de-1-a-5-tnss-original-p8-9-58-2026-10-22)).

<!-- figura: fig3_07_gap_banco -->
**Figura 3.7.** *Gap* en estrellas por banco (estrellas − puntaje del texto, con PPI y RoBERTuito calibrado), con el oro solo y la brecha neta ordinal como referencia.

| Banco | Estrellas | Puntaje del texto | ***Gap* con PPI [IC 95 %]** | *Gap* con el oro solo [IC 95 %] | Brecha neta ordinal [IC 95 %] |
| :--- | ---: | ---: | :--- | :--- | :--- |
| Banco Azul | 3.720 | 3.470 | **+0.262 [0.181, 0.344]** | +0.343 [0.182, 0.503] | −0.147 [−0.187, −0.106] |
| Banco Rojo | 4.047 | 3.814 | **+0.218 [0.161, 0.275]** | +0.143 [0.021, 0.264] | −0.156 [−0.185, −0.127] |
| Banco Verde | 4.419 | 4.314 | **+0.097 [0.041, 0.153]** | +0.070 [−0.051, 0.190] | −0.089 [−0.117, −0.061] |
| Banco Gris | 4.272 | 4.041 | **+0.232 [0.182, 0.281]** | +0.363 [0.185, 0.541] | −0.163 [−0.187, −0.139] |
| Banco Morado | 4.324 | 4.081 | **+0.212 [0.129, 0.294]** | +0.112 [−0.020, 0.244] | −0.123 [−0.164, −0.082] |
| **Corpus** | 4.087 | 3.878 | **+0.207 [0.175, 0.239]** | +0.229 [0.157, 0.300] | −0.138 [−0.154, −0.122] |

*Cómo leerla:* un *gap* positivo dice que las estrellas son más altas de lo que expresa el texto. Con el oro solo, los intervalos del Banco Verde y del Banco Morado cruzarían el cero. La brecha ordinal mide lo mismo en clases, sin el artefacto de la escala de 1 a 5.
*Fuente:* [`tnss_score_v0_metrics.json`](../../analytics/calibration/tnss_score_v0_metrics.json), claves `estimaciones.estrellas`, `estimaciones.score_clase` y `estimaciones.gap_clase` (`ppi` y `solo_oro`); [`ppi_v0_m4_metrics.json`](../../analytics/calibration/ppi_v0_m4_metrics.json), clave `objetivos.brecha_neta.por_banco`.

Por banco, el *gap* va de **+0.10** (Banco Verde) a **+0.26** (Banco Azul), y solo el Banco Verde se separa: los intervalos de los otros cuatro se traslapan. La propuesta original suponía alrededor de +0.8 para el Banco Azul y +0.2 para el Banco Morado; lo medido es +0.26 y +0.21, así que **la hipótesis inicial no se confirma** ([calibración, sección 3.5](../../analytics/calibration/calibration_report.md#35-puntaje-continuo-de-1-a-5-tnss-original-p8-9-58-2026-10-22)). La brecha ordinal también deja al Banco Verde como el más bajo (−0.089); los otros cuatro van de −0.123 a −0.163, en un orden distinto del del *gap* y con intervalos traslapados.

**Las definiciones descartadas** ([calibración, sección 3.5](../../analytics/calibration/calibration_report.md#35-puntaje-continuo-de-1-a-5-tnss-original-p8-9-58-2026-10-22); [`tnss_score_v0_metrics.json`](../../analytics/calibration/tnss_score_v0_metrics.json), claves `estimaciones.gap_esperado`, `estimaciones.gap_original`, `por_resena_oro_dev` y `descomposicion_gap_clase`):

* **Con las probabilidades** (1·p(`NEG`) + 3·p(`NEU`) + 5·p(`POS`)), el agregado es el mismo (*gap* de +0.209 [0.180, 0.238]), pero por reseña es peor: error absoluto medio contra el oro de 0.107, contra 0.075 con la clase. Con esta variante, el Banco Azul daría +0.27, la cifra que citan algunos reportes y que no es la del KPI.
* **Con 1 + 4·p(`POS`)**, la propuesta original, lo neutro cuenta como queja y el *gap* sube a **+0.28** [0.23, 0.32].
* **Con el factor α** de la propuesta original, el *gap* solo se escala por (1 − α), y α no se puede estimar sin una calificación verdadera de 1 a 5.

La escala de clases tiene un artefacto conocido: del *gap* puntual del predictor (+0.19), las reseñas discordantes aportan +0.23 y las concordantes −0.04, porque cada 4★ con texto positivo (el 6.6 % del corpus) cuenta −1. La brecha ordinal no lo tiene, y por eso se publica al lado.

## 3.2.8 Familias y tópicos

Esta subsección aporta evidencia a P4: qué capa de temas necesita la medición para operar y para cualquier intento de detectar incidentes. Las familias y los tópicos se calculan sobre las negativas de dos palabras o más, el 26.6 % de las filas (figura 3.8).

<!-- figura: fig3_08_elegibilidad_banco -->
**Figura 3.8.** Elegibilidad por banco: cómo se resuelve el sentimiento de cada fila y qué parte entra a familias y tópicos.

| Banco | Filas | Por el modelo | Por el léxico | Excluidas | Elegibles para familias y tópicos |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Banco Azul | 787 875 | 83.2 % | 15.3 % | 1.5 % | 292 190 (37.1 %) |
| Banco Rojo | 623 594 | 81.8 % | 16.7 % | 1.5 % | 166 635 (26.7 %) |
| Banco Verde | 590 981 | 78.0 % | 20.1 % | 1.9 % | 93 004 (15.7 %) |
| Banco Gris | 518 393 | 82.5 % | 16.1 % | 1.5 % | 120 675 (23.3 %) |
| Banco Morado | 128 204 | 85.2 % | 13.3 % | 1.5 % | 30 849 (24.1 %) |
| **Corpus** | 2 649 047 | 81.7 % | 16.7 % | 1.6 % | 703 353 (26.6 %) |

*Cómo leerla:* las tres primeras columnas de porcentajes suman 100 % por banco; la última es la fracción de las filas del banco que son negativas de dos palabras o más. Las excluidas del Banco Morado incluyen 174 reseñas anteriores a 2020, cuando la app casi no tenía actividad.
*Fuente:* [`eligibility_v1_counts.json`](../../analytics/eda/eligibility_v1_counts.json), claves `tnss_por_banco.<banco>.por_motivo` y `topicos_por_banco.<banco>.por_motivo.ELEGIBLE`.

**Las familias.** Gemini asigna a cada negativa una o varias de 11 familias y dos marcas aparte: `u` (la queja se atribuye a una actualización) y `s` (seguridad o privacidad). Con la tercera versión de la taxonomía, en 1 500 extracciones que representan unas 706 000 negativas, el **24.7 % [22.6, 26.8]** menciona dos familias o más, el 9.9 % no nombra un problema concreto, el 16.3 % lleva la marca de actualización y el 2.1 % la de seguridad.([EDA, sección 5.2.1](../../analytics/eda/eda_report.md#521-guía-de-aspectos-v2-y-v21-reapertura-para-55); [`aspects_v2_1_metrics.json`](../../analytics/eda/aspects_v2_1_metrics.json), clave `poblacion_filas_neg`). En 300 negativas codificadas a ciegas por el autor, el acuerdo exacto del conjunto de familias fue de **58.3 % [52.7, 64.0]**, y el κ va de **0.55** (falla general) a **0.86** (lentitud), sin contar la familia de último recurso, con κ 0 (figura 3.9).

<!-- figura: fig3_09_familias -->
**Figura 3.9.** Prevalencia de las familias entre las negativas y κ autor–Gemini por familia.

| Familia | Prevalencia [IC 95 %], 1 500 extracciones ponderadas | Prevalencia por texto único, histórico | κ autor–Gemini [IC 95 %], 300 textos |
| :--- | :--- | ---: | :--- |
| Falla general de la app | 29.5 % [27.3, 31.9] | 27.4 % | 0.549 [0.439, 0.655] |
| Acceso y autenticación | 24.4 % [22.3, 26.6] | 28.0 % | 0.701 [0.598, 0.795] |
| Transferencias y pagos | 13.7 % [12.1, 15.5] | 14.4 % | 0.683 [0.544, 0.798] |
| Productos y cuentas | 11.5 % [9.9, 13.1] | 13.0 % | 0.617 [0.471, 0.742] |
| Lentitud general | 10.6 % [9.1, 12.1] | 9.7 % | 0.864 [0.741, 0.951] |
| Usabilidad y recorrido | 8.3 % [6.9, 9.7] | 9.2 % | 0.740 [0.621, 0.843] |
| Atención | 8.1 % [6.7, 9.5] | 9.0 % | 0.679 [0.484, 0.832] |
| Compatibilidad, instalación y actualización | 7.9 % [6.6, 9.3] | 9.0 % | 0.766 [0.638, 0.872] |
| Dinero y cargos | 2.7 % [1.9, 3.5] | 2.9 % | 0.615 [0.241, 0.872] |
| Diseño visual | 1.8 % [1.2, 2.5] | 1.5 % | 0.737 [0.517, 0.893] |
| Sin familia (último recurso) | 0.6 % [0.3, 1.1] | 1.1 % | 0.000 |
| Marca de actualización (`u`) | 16.3 % [14.4, 18.2] | 17.7 % | 0.70 |
| Marca de seguridad (`s`) | 2.1 % [1.4, 2.8] | 2.7 % | 0.56 |

*Cómo leerla:* la prevalencia es la fracción de negativas que menciona la familia (una reseña puede tener varias); la primera columna pondera las filas por su probabilidad de inclusión y la segunda cuenta cada texto único una vez. La guía pedía un κ de al menos 0.60; el de la marca de seguridad no es concluyente (de 6 a 8 casos en 300).
*Fuente:* [`aspects_v2_1_metrics.json`](../../analytics/eda/aspects_v2_1_metrics.json), claves `poblacion_filas_neg` y `validacion_autor.muestra`; [`model_monitor_v0_metrics.json`](../../analytics/scale/model_monitor_v0_metrics.json), clave `familias_gemini_muestra_v21.por_familia`; [`backfill_aspects_v0_metrics.json`](../../analytics/incidents/backfill_aspects_v0_metrics.json), clave `prevalencia_por_texto`.

La taxonomía llegó ahí por resultados negativos: en la primera versión una familia que mezclaba diseño y actualizaciones tenía κ 0.39 y el multi-aspecto se inflaba al 32.1 %; en la segunda, usabilidad no pasó la regla (κ 0.55) ([EDA, sección 5.2.1](../../analytics/eda/eda_report.md#521-guía-de-aspectos-v2-y-v21-reapertura-para-55)). Gemini tampoco es reproducible por reseña: al repetir unas 40 000 negativas con el mismo prompt y modelo, el conjunto exacto de familias coincidió en el 68.4 %, aunque la marca de actualización coincidió en el 96.6 % y las proporciones agregadas no cambiaron ([temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)).

**Los tópicos.** Se buscaron con BERTopic ([Grootendorst, 2022](../05_referencias.md#grootendorst2022)) sobre las 40 382 negativas únicas de la plata: embeddings de MiniLM multilingüe ([Wang et al., 2020](../05_referencias.md#wang2020minilm)), UMAP ([McInnes et al., 2018](../05_referencias.md#mcinnes2018)) y HDBSCAN ([Campello et al., 2013](../05_referencias.md#campello2013)). El piloto, en el Banco Azul y el Banco Morado (unos 17 000 textos), comparó configuraciones de HDBSCAN con tres semillas de UMAP y midió el índice de Rand ajustado (ARI) entre las tres particiones (figura 3.10).

<!-- figura: fig3_10_topicos_semillas -->
**Figura 3.10.** Estabilidad de los tópicos entre tres semillas de UMAP en el piloto, por configuración de HDBSCAN.

| Embeddings | Tamaño mínimo / muestras mínimas | Tópicos | Ruido por semilla | ARI entre semillas | ¿Colapsa? |
| :--- | :--- | ---: | :--- | ---: | :--- |
| MiniLM | 25 / 5 | 117 | 39.8 / 41.3 / 39.4 % | 0.839 | No |
| MiniLM | 25 / 10 | 91 | 39.8 / 43.6 / 42.5 % | 0.431 | No |
| MiniLM | 25 / igual | 73 | 38.2 / 46.4 / 45.9 % | 0.615 | No |
| MiniLM | 50 / 5 | 65 | 35.8 / 43.0 / 36.3 % | 0.400 | No |
| MiniLM | 50 / 10 (elegida en el piloto) | 55 | 36.9 / 43.6 / 35.8 % | 0.713 | No |
| MiniLM | 100 / 5 | 27 | 27.5 / 28.9 / 26.3 % | 0.975 | En el barrido de largo |
| MiniLM | 50 / igual | 5 | 0.0 / 11.4 / 0.0 % | 0.546 | Sí |
| MiniLM | 100 / 10 | 8 | 1.5 / 28.0 / 24.0 % | 0.113 | Sí |
| MiniLM | 100 / igual | 5 | 0.5 / 0.6 / 0.3 % | 0.992 | Sí |
| RoBERTuito base | 9 configuraciones | 2–5 | 0–1.1 % | 0.955–0.999 | Sí, en todas |

*Cómo leerla:* un ARI de 1 dice que las tres semillas dan la misma partición; uno cercano a 0, que la partición cambia con la semilla. Las configuraciones que colapsan en pocos grupos gigantes son estables de forma trivial (RoBERTuito base) o inestables (MiniLM 100 / 10).
*Fuente:* [`topics_pilot_v0_metrics.json`](../../analytics/topics/topics_pilot_v0_metrics.json), clave `grid.results` (`topicos`, `ruido_semillas`, `ari_semillas`).

El resultado es negativo. En las configuraciones de MiniLM que no colapsan, el ARI entre semillas va de **0.40 a 0.975**, y en una que colapsa llega a **0.113**. La más estable (100 / 5) colapsa a 8 y 4 tópicos en dos puntos del barrido de longitud mínima, y RoBERTuito base colapsa siempre, porque no se entrenó para la similitud de oraciones ([tópicos, sección 2.1](../../analytics/topics/topics_report.md#21-embeddings-minilm-sí-robertuito-base-no)). La configuración final, por cláusulas y en los cinco bancos (97 tópicos), no se midió entre semillas; con la misma semilla reproduce el 100 % de las asignaciones, lo que es reproducibilidad, no estabilidad ([temas por día y versiones, sección 2.2](../../analytics/incidents/incidents_report.md#22-tópicos-con-el-modelo-de-55-congelado)).

Lo demás va en la misma dirección. Ninguna unidad de análisis recupera el multi-aspecto (κ de 0.17 como máximo); las cláusulas suben la cobertura del 63 al 76 % ([tópicos, sección 4.1](../../analytics/topics/topics_report.md#41-la-comparación-de-unidades-no-cambia-con-v21)). De 35 tópicos revisados por el autor, 19 fueron útiles (11 para producto y 8 para ingeniería), **ninguno era un tema nuevo** fuera de la taxonomía y cerca de un tercio del peso de los principales era ruido o retórica ([tópicos, sección 4.7](../../analytics/topics/topics_report.md#47-revisión-del-autor-fase-4)). El corte de longitud mínima que se esperaba de cinco o seis palabras resultó de una: las negativas de dos palabras nombran un problema concreto en el 46 % [33, 60] ([tópicos, sección 4.3](../../analytics/topics/topics_report.md#43-topic_too_short-k--1-se-confirma-con-v21-y-los-5-bancos)). De cuatro hipótesis temporales declaradas de antemano, solo se confirmó una: la marca de actualización sube del 13.4 % en los días 0 a 3 tras una versión al 22.5 % en los días 8 a 14, y en los meses de incidente conocidos del Banco Azul llega al 61.1 % [49.6, 71.5], contra el 14.1 % del resto ([tópicos, sección 4.4](../../analytics/topics/topics_report.md#44-h-t4-la-marca-u-sube-tras-cada-versión-y-en-los-incidentes-se-confirma)).

Con esa evidencia, el autor adoptó un diseño híbrido: las familias miden, la marca de actualización alerta y los tópicos quedan como capa de detalle curada, con identificadores congelados entre reajustes ([nota de decisión de tópicos](../../analytics/topics/topics_decision_note.md)).

## 3.2.9 Escala y costo

Esta subsección aporta la evidencia de costo de P4: si el modelo se puede operar a escala sin un gasto que lo vuelva insostenible.

**Inferencia en CPU.** En Cloud Run con una vCPU y 2 GiB, RoBERTuito ajustado procesa **22.6 textos por segundo** en fp32 con los textos ordenados por longitud, y 5.5 sin ordenar; ordenar acelera unas cuatro veces en todos los entornos (figura 3.11). Cloud Run es unas 6.5 veces más lento que el Apple Silicon de la Mac del autor con un hilo. La cuantización int8 conserva la calidad (κ 0.9176 contra 0.9123 en el *dev*; 99.75 % de acuerdo) y acelera en x86, pero en ARM es más lenta. La memoria pico fue de 1.2 a 1.4 GB, así que 1 GiB no alcanza ([escala, sección 1](../../analytics/scale/scale_report.md#1-benchmark-de-inferencia-de-m4-p7-1-p7-2)). A esa velocidad, el histórico tomaría unas 17 horas de CPU y el delta diario de unos 500 textos, unos 25 segundos.

**El histórico en GPU.** El histórico se predijo en la T4 de Kaggle el 2026-10-22: 1 429 675 textos únicos, que cubren las 2 653 238 filas de la tabla de reseñas sanitizadas a esa fecha. Cada semilla tomó de 346 a 357 segundos, **unos 6 minutos de GPU**, más **27 minutos de preparación** (1 630 s de tokenización); los «~9 minutos» del registro de decisión eran la proyección previa. Las clases coincidieron con las de la muestra de PPI en el 99.99 al 100 % de los textos, y el costo fue de $0 ([escala, sección 9](../../analytics/scale/scale_report.md#9-backfill-de-m4-en-kaggle-p7-1-58-2026-10-22); [`backfill_v0_metrics.json`](../../analytics/scale/backfill_v0_metrics.json), claves `log_kaggle` y `semillas`).

<!-- figura: fig3_11_costos -->
**Figura 3.11.** Costos y *benchmarks*. (a) Velocidad de RoBERTuito ajustado en CPU (textos por segundo) y memoria pico. (b) Corridas medidas de familias con Gemini y del histórico de sentimiento en GPU.

(a) *Benchmarks* en CPU, 2 000 textos.

| Entorno | fp32 sin ordenar | fp32 ordenado | int8 sin ordenar | int8 ordenado | Memoria pico (MB) |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Apple Silicon, 1 hilo | 37.8 | 147.6 | 5.5 | 22.2 | 1 219–1 536 |
| Apple Silicon, 4 hilos | 51.0 | 199.4 | 19.3 | 79.7 | 1 492–1 689 |
| Cloud Run, 1 vCPU, 2 GiB | 5.5 | **22.6** | 6.3 | 27.2 | 1 228–1 382 |
| Cloud Run, 2 vCPU, 4 GiB, 2 hilos | 11.2 | 46.0 | 20.9 | 88.4 | 1 237–1 389 |

(b) Corridas medidas.

| Corrida | Textos | Costo o tiempo | Por 1 000 textos |
| :--- | ---: | :--- | ---: |
| Familias, negativas de la plata | 40 382 | $3.64 | ~$0.09 |
| Familias, negativas de la muestra de PPI | 39 635 | $3.60 | $0.091 |
| Familias, histórico completo | 659 416 | **$60.61** | $0.092 |
| Sentimiento, histórico en la T4 (por semilla) | 1 429 675 | 346–357 s de GPU y 1 630 s de preparación | $0 |

*Cómo leerla:* en (a), más es más rápido, y ordenar por longitud es la palanca más grande en todos los entornos. En (b), las familias cuestan lo mismo por texto en las tres corridas.
*Fuente:* [`benchmark_mac.json`](../../analytics/scale/benchmark_mac.json), [`benchmark_cloudrun-1cpu-2gi.json`](../../analytics/scale/benchmark_cloudrun-1cpu-2gi.json) y [`benchmark_cloudrun-2cpu-4gi.json`](../../analytics/scale/benchmark_cloudrun-2cpu-4gi.json), clave `corridas`; [`topics_aspects_scale_v0_metrics.json`](../../analytics/topics/topics_aspects_scale_v0_metrics.json), clave `costo_usd_total`; [`aspects_cost_v0_metrics.json`](../../analytics/scale/aspects_cost_v0_metrics.json), claves `costo_usd` y `costo_por_1000_textos_usd`; [`backfill_aspects_v0_metrics.json`](../../analytics/incidents/backfill_aspects_v0_metrics.json), clave `costo_usd`; [`backfill_v0_metrics.json`](../../analytics/scale/backfill_v0_metrics.json), clave `log_kaggle`.

**Las familias con Gemini.** El costo medido es de **$0.091 por 1 000 textos**. Con esa tarifa se había proyectado un histórico de unas 788 000 negativas por unos $72; lo medido fue de **659 416 textos por $60.61** ([temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)). La plata de sentimiento había costado $3.37 ([plata](../../analytics/labeling/silver_v0_report.md)), y Gemini como clasificador de sentimiento, la alternativa descartada, habría costado unos $72 por el histórico y unos $0.02 al día por el delta ([registro de decisión, sección 1](../../analytics/decision_record.md#1-modelo-de-sentimiento-p8-1-p8-2)).

**Línea base del monitoreo.** Con las series mensuales del histórico, cada mes contra sus 12 previos, los umbrales de deriva quedaron en z robusto ≥ 4 y PSI ≥ 0.25; con ellos, cada serie habría alertado de 0 a 1.4 meses al año por banco ([escala, sección 2](../../analytics/scale/scale_report.md#2-línea-base-histórica-del-monitor-de-deriva-e3-p7-6)). El umbral de reentrenamiento salió de una simulación: con 300 revisiones por trimestre, el percentil 5 del κ de un modelo sin cambios es 0.894, de donde sale el 0.89 ([`model_monitor_v0_metrics.json`](../../analytics/scale/model_monitor_v0_metrics.json), clave `kappa_m4_por_tamano_de_muestra`). Una medición fue negativa: la búsqueda semántica en BigQuery tarda de 4.7 a 8.9 segundos por consulta y solo cabe en la cuota gratuita particionando la tabla por mes ([escala, sección 5.1](../../analytics/scale/scale_report.md#51-filtrar-antes-de-buscar-baja-lo-facturado-2026-10-22)).

## 3.2.10 Temas por día y la señal de incidentes (resultado no alcanzado)

Esta subsección cierra P4 por el lado negativo: por qué la medición no alcanzó para detectar incidentes. Lo que se entrega es una comparación exploratoria de ventanas de la señal, con su límite, y dos vistas descriptivas.

**El antecedente mensual.** La primera prueba usó tres incidentes conocidos del Banco Azul: en julio de 2024, una falla atribuida a una actualización; en octubre y noviembre de 2025, un rediseño de la app. Con z robusto ≥ 3 contra los 12 meses previos, las series de los 97 tópicos detectaron los tres con el 10.8 % de los meses en falsa alarma; las de familias y marca de actualización, los tres con el 22.0 %, y la marca sola, dos de tres con el 4.3 %. Diseño visual y usabilidad avisaron en septiembre de 2025, un mes antes del rediseño, algo que el volumen no hizo ([tópicos, sección 4.6](../../analytics/topics/topics_report.md#46-series-y-señal-por-familia-y-tópicos-contra-familias-a-escala)). Con esos tres incidentes, ponderar la prioridad por los votos de utilidad empeoró el orden (julio de 2024 cayó al lugar 17) ([`priority_v0_metrics.json`](../../analytics/calibration/priority_v0_metrics.json), clave `criterio_a_mes`). Pero tres incidentes de un banco no permiten fijar umbrales.

**La comparación de ventanas.** El autor reunió una lista de 107 incidentes reportados por medios de México; 101 caen en el periodo evaluable: 37 del Banco Azul, 19 del Banco Rojo, 12 del Banco Verde, 16 del Banco Gris y 17 del Banco Morado. La señal es la suma de negativas predichas en una ventana de `w` días contra las ventanas previas del mismo largo, con z robusto; un incidente cuenta si hay una alerta entre su fecha y `w` días después. Para comparar al mismo costo, el umbral de cada banco es el menor z cuyo porcentaje de días marcados no pasa un presupuesto del 5, 10 o 20 % ([temas por día y versiones, sección 1.2](../../analytics/incidents/incidents_report.md#12-método)).

<!-- figura: fig3_12_ventanas -->
**Figura 3.12.** Recall de la señal de incidentes según la ventana, con tres presupuestos de días marcados, sobre 101 incidentes de una lista de medios (entre paréntesis, detectados).

| Ventana | ≤ 5 % de días marcados | ≤ 10 % | ≤ 20 % |
| :--- | ---: | ---: | ---: |
| **1 día** | **40.6 % (41)** | **54.5 % (55)** | **65.3 % (66)** |
| 2 días | 36.6 % (37) | 48.5 % (49) | 57.4 % (58) |
| 3 días | 32.7 % (33) | 42.6 % (43) | 54.5 % (55) |
| 4 días | 29.7 % (30) | 36.6 % (37) | 52.5 % (53) |
| 5 días | 19.8 % (20) | 39.6 % (40) | 49.5 % (50) |
| 7 días | 16.8 % (17) | 30.7 % (31) | 41.6 % (42) |
| 10 días | 14.9 % (15) | 26.7 % (27) | 39.6 % (40) |
| 14 días | 10.9 % (11) | 19.8 % (20) | 33.7 % (34) |
| 21 días | 10.9 % (11) | 19.8 % (20) | 33.7 % (34) |
| 30 días | 6.9 % (7) | 14.9 % (15) | 29.7 % (30) |
| Mes calendario | 6.9 % (7) | 15.8 % (16) | 27.7 % (28) |

*Cómo leerla:* cada columna fija cuántos días puede marcar la señal; en todas, la ventana de un día detecta más incidentes de la lista que las largas. La lista solo mide el recall: una alerta fuera de ella puede ser un incidente que los medios no reportaron.
*Fuente:* [`signal_v0_metrics.json`](../../analytics/incidents/signal_v0_metrics.json), claves `comparacion.<presupuesto>.<ventana>.recall` y `.detectados`.

La ventana de un día capta más incidentes con cualquier presupuesto: el 54.5 % con el 10 % de días marcados, contra el 30.7 % de la semanal y el 15.8 % del mes calendario. Con ese presupuesto, el Banco Azul detecta 25 de 37, el Banco Rojo 13 de 19, el Banco Verde 7 de 12, el Banco Gris 5 de 16 y el Banco Morado 5 de 17 ([`signal_v0_metrics.json`](../../analytics/incidents/signal_v0_metrics.json), clave `comparacion.0.10.1.por_banco`). La ventaja resiste la imprecisión de las fechas: con una tolerancia de siete días la ventana diaria baja de 55.4 a 33.7 % y sigue por encima de las demás. En 60 incidentes con un pico de z ≥ 4 a menos de siete días de la fecha reportada, el pico cae ese día en 34 y al día siguiente en 8 (70 %), antes en 11 y de dos a siete días después en 7 ([temas por día y versiones, sección 1.4](../../analytics/incidents/incidents_report.md#14-sensibilidad-a-la-imprecisión-de-las-fechas); claves `sensibilidad_tolerancia` y `desfase_del_pico`). La ventana larga ve lo que la diaria no: una lentitud de las transferencias del Banco Morado en octubre de 2023 da z −0.3 el día del reporte y 19.9 en el mes ([temas por día y versiones, sección 1.3](../../analytics/incidents/incidents_report.md#13-resultado-la-ventana-de-1-día-capta-más-incidentes)).

**El límite.** La comparación no valida un detector ([temas por día y versiones, secciones 1.1 y 3](../../analytics/incidents/incidents_report.md#3-alcance-acotado-a-lo-descriptivo-decisión-del-autor-2026-10-22)):

* la lista no es exhaustiva (no incluye redes sociales): mide el recall, no la precisión;
* está sesgada hacia las caídas de uno o dos días que llegan a la prensa, y casi no tiene problemas sostenidos, los que favorecen a la ventana larga;
* las fechas son imprecisas: la del medio es la de publicación y la de la reseña, la de su última edición;
* con umbrales elegidos sobre la misma lista, cualquier recall estaría ajustado a la muestra.

El 2026-10-22 el autor sacó la detección de incidentes del alcance; la comparación se conserva como resultado exploratorio ([registro de decisión, sección 3](../../analytics/decision_record.md#3-tópicos-familias-e-incidentes-55-p8-7-p9-1-a-p9-4)).

**Lo que se entrega en su lugar.** Dos vistas descriptivas, sin umbral ni marca de incidente. El top 5 diario de familias y tópicos útiles por banco, con su participación habitual de los 28 días previos: acceso y autenticación ocupa el primer lugar en el 46.9 % de los días, y en una caída del Banco Azul el 2021-09-12 la falla general reunió el 75.2 % de las negativas del día, contra un 23.0 % habitual ([temas por día y versiones, sección 4](../../analytics/incidents/incidents_report.md#4-top-5-diario-de-temas-p9-4); [`daily_topics_v0_metrics.json`](../../analytics/incidents/daily_topics_v0_metrics.json), clave `primer_lugar_familias`). Y la vista por versión de la app (al menos 50 reseñas por versión): la versión del Banco Azul publicada el 2025-10-19, la del rediseño, reúne 13 475 reseñas con un 87.8 % [87.2, 88.3] de negativas y un 74.5 % de quejas atribuidas a la actualización ([temas por día y versiones, sección 5](../../analytics/incidents/incidents_report.md#5-vista-por-versión-de-la-app-p9-2); [`versions_v0_metrics.json`](../../analytics/incidents/versions_v0_metrics.json), clave `por_banco.<banco>.versiones_con_mas_neg`). Las dos vistas coinciden con episodios conocidos, pero coincidir no es detectar.
