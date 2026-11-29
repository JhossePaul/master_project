# 3.2 Resultados

Esta sección presenta lo que se midió, en el orden de las preguntas de investigación. Las secciones 3.2.1 y 3.2.2 responden a P1; de la 3.2.3 a la 3.2.5, a P2; la 3.2.7, a P3, y las secciones 3.2.6, 3.2.8, 3.2.9 y 3.2.10 aportan la evidencia de P4. Los resultados negativos se informan con el mismo detalle que los positivos, porque de ellos salieron varias de las decisiones del proyecto; la interpretación queda para la sección 3.3. Las cifras son las del cierre de la experimentación, el 23 de octubre de 2026, sobre el corpus de 2 649 047 reseñas tomado el 16 de octubre; las de la operación se presentan en el capítulo 4.

## 3.2.1 Las estrellas como etiqueta

Esta sección responde a P1: qué tan ruidosas son las estrellas como etiqueta del sentimiento del texto, y en qué dirección.

La medida principal sale del *dev* aleatorio de la segunda ronda del oro: 600 reseñas estratificadas por banco, periodo y estrellas, anotadas a ciegas y ponderadas por el inverso de su probabilidad de inclusión. Si las estrellas se convierten en clase (1–2★ `NEG`, 3★ `NEU`, 4–5★ `POS`), una de cada ocho reseñas evaluables, el **12.5 %** (con un error estándar, EE, de 1.3 puntos), tiene estrellas que no dicen lo mismo que su texto, y el **5.7 % (EE 1.0)** cae en la incongruencia de los extremos. El acuerdo de las estrellas con el oro, un κ de **0.68**, es «sustancial» en la escala de Landis y Koch, pero está lejos del de una etiqueta perfecta ([informe del oro, sección 2](../../analytics/labeling/gold_v1_report.md#2-población-con-dev-aleatorio-n--600)). La cifra, además, es estable: la primera ronda del oro y su re-anotación a ciegas dieron alrededor del 10 %, dentro de poco más de un error estándar combinado de la segunda ([historia de los resultados, «Qué cifra citar»](../../analytics/README.md#qué-cifra-citar)).

El ruido no se reparte por igual: se concentra en los niveles intermedios de la escala (figura 3.1). En el oro, la mayoría de las reseñas de 3★ y casi un tercio de las de 4★ tienen texto negativo, mientras que en las de 5★ eso ocurre pocas veces. La plata de Gemini, con unas 100 000 filas ponderadas, reproduce la misma forma con más precisión: el texto es negativo en casi tres cuartas partes de las reseñas de 3★ y en el **28.5 %** de las de 4★ ([informe de la plata](../../analytics/labeling/silver_v0_report.md#sentimiento-del-texto-por-estrellas-ponderado)). Esto importa porque la 3★ es el único origen posible de la clase neutra cuando se entrena con estrellas, y casi nunca es texto neutro.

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

La **dirección** del ruido se estimó en todo el corpus con *prediction-powered inference* (PPI), que combina las predicciones de un modelo sobre una muestra grande con las 794 etiquetas evaluables del *dev* aleatorio ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)). El ruido es casi todo de un solo signo: con Gemini como predictor, el texto es **más negativo** que las estrellas en el **10.5 % [9.4, 11.5]** de las reseñas y **más positivo** en menos del 1 %, y con RoBERTuito ajustado con la plata de Gemini las cifras son prácticamente las mismas (tabla 3.4). Las reseñas de 4–5★ con texto negativo son el 4.5 % del corpus, mientras que las de 1–2★ con texto positivo son casi inexistentes ([registro de decisión, sección 5](../../analytics/decision_record.md)). Con PPI, la proporción de estrellas distintas del texto queda en torno al 11.6 % con cualquiera de los dos predictores, compatible con el 12.5 % que da el oro solo ([informe de calibración, sección 3](../../analytics/calibration/calibration_report.md#3-estimaciones-poblacionales-con-ppi)). En otras palabras, las estrellas no se equivocan al azar: esconden quejas.

## 3.2.2 Calidad de las etiquetas

Esta sección sostiene la respuesta a P1 y prepara la de P2. El ruido de las estrellas solo se puede afirmar si el oro es confiable, y la comparación con Gemini necesita una referencia de cuánto discrepan dos personas entre sí.

**Gemini contra el oro.** Con la versión vigente del *prompt*, Gemini coincide con el autor en el 95.7 % del *dev* aleatorio de la segunda ronda, con un κ de **0.92** sobre 600 reseñas. Es la mejor estimación disponible, porque ni la guía ni el *prompt* se ajustaron con esos textos. En el *dev* dirigido, el de los casos difíciles, el acuerdo baja a 0.60, y su punto débil es la clase neutra, donde acierta apenas la mitad de los casos ([informe del oro, sección 3](../../analytics/labeling/gold_v1_report.md#3-gemini-prompt_v3-contra-el-oro)).

**Segundo anotador.** Una persona independiente anotó a ciegas 100 ítems del bloque aleatorio con la misma guía. Su acuerdo con el autor fue de κ **0.81** [0.70, 0.91] con cuatro clases y de **0.87** [0.75, 0.96] con tres, en los ítems que ambos juzgaron evaluables. Lo notable es que, en la parte de esos ítems que pertenece al *dev*, Gemini coincidió con cada persona más de lo que ellas coincidieron entre sí, y las estrellas quedaron por debajo de todos. Los desacuerdos se explican sobre todo por la regla de la queja concreta: textos con elogios y una queja puntual, que la guía manda a `NEG` y que una lectura del tono general llevaría a `POS` ([informe del oro, sección 7](../../analytics/labeling/gold_v1_report.md#7-acuerdo-entre-anotadores-gold_v1_a2); [métricas del segundo anotador](../../analytics/labeling/gold_v1_a2_metrics.json)). El techo humano, por lo tanto, ronda un κ de 0.8 a 0.9, y Gemini ya está en él.

**Consistencia y anclaje.** Al re-anotar 50 ítems, el autor repitió su etiqueta en el 96 % de los casos (κ **0.93**) ([métricas del oro](../../analytics/labeling/gold_v1_metrics.json)). En la primera ronda, en cambio, la mitad de las reseñas se anotó viendo la propuesta de Gemini, y eso subió el acuerdo con Gemini en **siete puntos**, del 92.5 % al 99.5 % (el κ pasó de 0.84 a 0.99), a la vez que reducía casi a la mitad el tiempo por reseña. Al re-anotarlas a ciegas, esas reseñas quedaron dos puntos por encima del bloque que siempre fue ciego: el anclaje deja un residuo que no desaparece ([informe de la primera ronda del oro, sección 1.4](../../analytics/labeling/gold_v0_report.md#14-anclaje)). Desde entonces, todo lo que puede volver al oro se anota a ciegas. El anclaje también infló a los modelos: RoBERTuito ajustado daba un κ de 0.95 en las reseñas asistidas y de 0.90 en las nuevas ([informe del oro, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado)).

Dos hallazgos del etiquetado son negativos. La marca de duda que Gemini puede poner aparece en el 3 % de los textos y no separa los casos difíciles, así que no sirve para decidir qué revisar ([informe del piloto de Gemini, sección 3](../../analytics/labeling/labeling_pilot_v0.md#3-comportamiento-de-las-etiquetas)). Y la temperatura 0 no vuelve determinista a Gemini: con la versión compacta del *prompt* cambió cerca del 5 % de las etiquetas entre dos corridas, aunque con la versión vigente la estabilidad sube al 99.8 %. Ninguna versión del *prompt* resultó significativamente mejor que otra con 400 reseñas; la diferencia entre la vigente y la original fue de +0.017 [−0.012, 0.049] de κ ([informe del piloto de Gemini, sección 4](../../analytics/labeling/labeling_pilot_v0.md#4-segundo-piloto-salida-compacta-prompt_v1)).

## 3.2.3 Competencia de modelos

Esta sección responde a la primera parte de P2: si un modelo propio y barato, ajustado con etiquetas de un LLM, iguala al LLM frente al oro.

La escalera de modelos va de las estrellas usadas como clasificador hasta Gemini como clasificador directo. La figura 3.2 la resume en el *dev* aleatorio (794 textos evaluables) y en el dirigido (297), con intervalos de confianza por *bootstrap* estratificado de 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)).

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

*Cómo leerla:* el bloque aleatorio mide cómo reproduce cada modelo al oro en una muestra representativa; el dirigido, los casos difíciles, y no es poblacional. RCE es la entropía cruzada invertida (*reversed cross-entropy*), una pérdida robusta al ruido con la que Delora entrena las reseñas que su detector marcó como ruidosas, re-etiquetadas con la plata. Con tres semillas se da el rango; el IC de una semilla de RoBERTuito ajustado es de unos ±0.025.
*Fuente:* [`sentiment_models_gold_v1_metrics.json`](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json), claves `oro_dev.<modelo>.muestra` y `oro_dev_dirigido.<modelo>.muestra`.

**Los *encoders* sin ajuste no superan a las estrellas.** RoBERTuito y BETO tal como los publica la biblioteca *pysentimiento* ([Pérez et al., 2024](../05_referencias.md#perez2024pysentimiento); [Pérez et al., 2022](../05_referencias.md#perez2022robertuito); [Cañete et al., 2020](../05_referencias.md#canete2020)) quedan claramente por debajo de las estrellas, con diferencias de κ cuyos intervalos excluyen el cero. La causa no es de capacidad, sino de esquema: se entrenaron con tuits cuyo criterio llama neutra a la mezcla de elogio y queja, que la guía de este proyecto marca como `NEG`. TextBlob, un léxico en inglés, no sirve para este corpus ([informe de la competencia de modelos, sección 1](../../analytics/sentiment/sentiment_models_v0_report.md#1-resultados-en-el-oro-dev)).

**Aprender de las estrellas no alcanza a aprender de la plata.** Un TF-IDF entrenado con las estrellas solo aprende a reproducirlas: su ventaja sobre ellas no es significativa. La corrección *forward*, con una matriz de transición estimada con la plata ([Patrini et al., 2017](../05_referencias.md#patrini2017)), sube el κ a 0.831, pero nunca predice `NEU` y queda por debajo del mismo TF-IDF entrenado directamente con la plata. *Confident learning* ([Northcutt et al., 2021](../05_referencias.md#northcutt2021)) empeora el resultado, y de lo que marcó como ruido solo la mitad lo era según la plata ([informe de la competencia de modelos, sección 9](../../analytics/sentiment/sentiment_models_v0_report.md)). Corregir el ruido de las estrellas, en suma, rinde menos que cambiar de etiqueta.

**El modelo clásico compite.** El TF-IDF con regresión logística entrenado con la plata llega a un κ de 0.869, casi dos décimas por encima de las estrellas, con un modelo de 6.8 MB. Por eso funciona como línea de referencia exigente: un modelo más caro solo lo reemplaza si su diferencia pareada excluye el cero.

**RoBERTuito ajustado gana al clásico y queda cerca de Gemini.** Ajustado con 60 287 textos de la plata, RoBERTuito alcanza un κ medio de 0.917 y supera al clásico en las tres semillas, con diferencias de unas cinco centésimas que excluyen el cero. BETO ajustado empata en el bloque aleatorio, pero queda por debajo en el dirigido y su señal de incertidumbre es peor (sección 3.2.6). Gemini llega a 0.933, y su ventaja sobre una corrida de RoBERTuito, de **+0.021 [−0.000, 0.043]**, queda en el borde sin excluir el cero; en el bloque dirigido, incluso, se invierte. La diferencia entre los dos está en la clase neutra, donde Gemini acierta de cinco a siete casos más de los 30 del *dev*, mientras que en `NEG`, la clase que importa para encontrar quejas, los dos tienen un *recall* de 0.96 ([informe del oro, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado); [métricas de los modelos en el oro](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json)). En las 123 reseñas donde las estrellas difieren del oro, que son justamente las que el sistema debe rescatar, el orden se mantiene: el clásico acierta el 78 %, RoBERTuito alrededor del 82 % y Gemini el 85 %.

## 3.2.4 Resultados negativos de los modelos

Esta sección responde a la segunda parte de P2: si el aprendizaje robusto al ruido ayuda. La respuesta es que no.

**Delora.** El método que motivó el proyecto ([Yuan et al., 2025](../05_referencias.md#yuan2025delora)) separa las muestras limpias de las ruidosas con dos adaptadores LoRA ([Hu et al., 2022](../05_referencias.md#hu2022lora)) sobre el mismo modelo, y después entrena el clasificador con las limpias. Aquí la etiqueta ruidosa son las estrellas y la pseudo-etiqueta del detector, la plata. El método se adaptó a RoBERTuito, que tiene unos 110 millones de parámetros, contra los 8 000 millones del artículo. El detector, elegido contra la plata sin mirar el oro, alcanzó una precisión de 0.79 a 0.87 contra el oro *dev* según la semilla, pero marcó como ruidosas menos estrellas de las que la plata contradice: alrededor del 18 %, frente al 23.6 % ([informe de la competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md#búsqueda-del-detector-de-delora)).

El clasificador resultante fue peor que el ajuste simple en las tres semillas, por unas cinco centésimas de κ, y apenas empató con el modelo clásico. Perdió sobre todo donde el problema es más difícil: en la clase neutra, en los casos del bloque dirigido y en calibración; además costó unas diez veces más, cerca de una hora por semilla en la GPU T4 de Kaggle contra unos seis minutos ([informe de la competencia de modelos, sección 13](../../analytics/sentiment/sentiment_models_v0_report.md)). El mecanismo se entiende con la figura 3.1: la segunda etapa entrena con las estrellas, y la clase neutra solo puede salir de las 3★, que casi nunca son texto neutro. Por la regla del protocolo, Delora se descartó.

Al implementarlo se verificaron dos errores en el artículo ([informe de la competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md#errores-del-paper-en-las-eq-5-y-6)):

* **Ecuación 5.** La probabilidad de muestra limpia se escribe σ(CE_c − CE_n), que da más probabilidad de limpia cuanto peor ajusta el adaptador limpio, en contra de la ecuación 3 y del propio texto. Se implementó σ(CE_n − CE_c); con ese signo el detector alcanza una precisión de 0.93 contra la plata, y con el del artículo quedaría bajo el azar.
* **Ecuación 6.** La pérdida del detector arrastra ese signo, aplica una verosimilitud multiclase a una probabilidad escalar y no dice que el segundo término usa la etiqueta volteada; así escrita, es degenerada. Se implementó una entropía cruzada binaria entre los pares observados y los pares con la etiqueta volteada al azar.

***Label smoothing.*** Suavizar las etiquetas de la plata ([Szegedy et al., 2016](../05_referencias.md#szegedy2016); [Müller et al., 2019](../05_referencias.md#muller2019)) con ε de 0.1 y 0.2 empató en clasificación, pero **calibró peor**, porque volvió al modelo subconfiado: el ECE en la muestra, sin ponderar, pasó de 0.035 a 0.052 y 0.103 ([informe de la competencia de modelos, sección 14](../../analytics/sentiment/sentiment_models_v0_report.md)). Como son las probabilidades las que deciden qué revisa una persona, el resultado es una pérdida neta.

**Otros intentos.** Ni un sesgo aditivo hacia la clase neutra, elegido con la plata reciente, ni la limpieza del texto mejoraron el resultado en el oro. Ponderar cada texto por el número de filas que representa quedó en el borde de la significancia en el bloque aleatorio y por debajo en el dirigido ([informe de la competencia de modelos, sección 2](../../analytics/sentiment/sentiment_models_v0_report.md#2-limpieza-del-texto-y-ponderación-ablaciones)). Ninguno se adoptó.

## 3.2.5 La evaluación única en el *test*

Esta sección cierra P2 con la única evaluación del *test*, la partición reservada desde el principio.

La regla de decisión se fijó el 22 de octubre de 2026, antes de mirar el *test*: Gemini se elegiría solo si su ventaja en κ era significativa y, además, RoBERTuito perdía en `NEG`. La carga de la prueba quedaba así en el modelo que cobra por cada texto nuevo ([registro de decisión, sección 1](../../analytics/decision_record.md)).

El *test* tiene 594 textos evaluables, de los cuales solo 22 son neutros. RoBERTuito ajustado obtuvo un κ de **0.929** (media de tres semillas) y Gemini de **0.943**. La diferencia es de una a dos centésimas según la semilla, y **todos los intervalos de confianza contienen el cero**, tanto en la muestra como ponderados. En `NEG` no hay diferencia ni en *recall* ni en precisión; la pequeña ventaja de Gemini está otra vez en la clase neutra, que con 22 ítems se mide con mucha incertidumbre ([informe de la competencia de modelos, sección 15](../../analytics/sentiment/sentiment_models_v0_report.md)). Como las predicciones individuales del *test* no se guardaron, no hay matriz de confusión para esa partición: la figura 3.3 muestra la del *dev* aleatorio y, al lado, las métricas por clase del *test*.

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
*Fuente:* [`sentiment_models_gold_v1_metrics.json`](../../analytics/sentiment/sentiment_models_gold_v1_metrics.json), clave `oro_dev_confusion`; [`sentiment_models_test_metrics.json`](../../analytics/sentiment/sentiment_models_test_metrics.json), claves `modelos.<modelo>.muestra` y la diferencia que usa la regla de decisión.

El *test* confirmó lo que había mostrado el *dev*, sin señales de optimismo: los dos modelos subieron un poco y la diferencia media entre ellos bajó de +0.021 a +0.014. RoBERTuito pierde 5 de las 212 quejas del *test* con dos de sus semillas ([registro de decisión, sección 11](../../analytics/decision_record.md#11-límites-y-riesgos-para-la-model-card-y-la-fmea)). Por la regla aprobada, el modelo elegido es **RoBERTuito ajustado con la plata de Gemini**. En producción se usa la primera semilla, que es también la que se monitorea, y el *test* quedó consumido.

## 3.2.6 Calibración y revisión humana

Esta sección aporta la primera evidencia de P4: si el modelo da probabilidades que permitan decidir qué revisa una persona, y cuánto mejora el resultado con esa revisión.

**Calibración.** Sin calibrar, RoBERTuito ajustado está sobreconfiado: su confianza media en el *dev* es de 0.995, cuando su exactitud es de 0.971. Con *temperature scaling* ([Guo et al., 2017](../05_referencias.md#guo2017)), ajustando una temperatura por semilla con validación cruzada dentro del *dev*, la temperatura queda entre 1.68 y 1.75 y el ECE poblacional ([Naeini et al., 2015](../05_referencias.md#naeini2015)) baja aproximadamente a la mitad, de **0.023–0.026 a 0.009–0.013**. En la semilla desplegada la mejora se repite en el *test* y en la plata reciente, aunque es chica: su intervalo roza el cero. En los casos difíciles el ECE sigue alto, y el *vector scaling* no mejoró a la temperatura ([informe de calibración, sección 1](../../analytics/calibration/calibration_report.md#1-calibración-decidido); [métricas de calibración](../../analytics/calibration/calibration_v0_metrics.json)). La calibración, entonces, no cambia las clases, pero hace que la confianza signifique lo que dice en la mayoría de los casos.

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
*Fuente:* [métricas de calibración](../../analytics/calibration/calibration_v0_metrics.json), tablas de fiabilidad de la semilla desplegada sin calibrar y con temperatura, fuera de partición.

**Cobertura y riesgo.** La señal que decide la revisión es la probabilidad máxima calibrada: se aceptan las predicciones más seguras y las demás van a una persona, como en la clasificación con rechazo ([Chow, 1970](../05_referencias.md#chow1970); [Geifman y El-Yaniv, 2017](../05_referencias.md#geifman2017)). Un ensamble de las tres semillas no mejora esta señal en la práctica, y la de BETO ajustado es claramente peor, con el doble de área bajo la curva de riesgo.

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

*Cómo leerla:* bajar la cobertura manda más textos a revisión y baja el error de lo aceptado. En el bloque aleatorio la curva se aplana después del 90 %; en el dirigido apenas baja. Las revisiones por semana son (1 − cobertura) × 3 493 textos únicos por semana, el volumen de agosto a octubre de 2026.
*Fuente:* [métricas de la clasificación selectiva](../../analytics/calibration/selective_v0_metrics.json), curvas por cobertura de la semilla desplegada en el *dev* aleatorio y en el dirigido, y volumen semanal.

Con una cobertura del 90 %, el error entre lo aceptado baja de 2.86 % a **0.42 % [0.03, 1.06]**, casi nueve de cada diez errores caen en la revisión y la carga es de unos **350 textos por semana**. Revisar más casi no ayuda, porque una parte de los errores, entre el 11 y el 14 %, se comete con mucha confianza y ningún umbral la alcanza. Con esa evidencia, el autor fijó el 90 % como valor por defecto de un parámetro configurable ([informe de calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido)).

**Los casos difíciles.** En el *dev* dirigido, el error entre lo aceptado ronda el **23 % sin revisión** y apenas baja a un **17–18 % revisando el 20 % menos seguro**: en esos textos la confianza calibrada vale menos ([métricas de la clasificación selectiva](../../analytics/calibration/selective_v0_metrics.json)). La marca de duda de Gemini tampoco ofrece una alternativa, porque no apareció en ninguna de las 199 reseñas donde se buscó.

**Una semana real.** El umbral se probó una sola vez con la última semana completa del corpus, del 5 al 11 de octubre de 2026, que el autor revisó a ciegas. Con el mismo umbral, la cola fue de 387 textos y la cobertura real quedó en el **86.4 %**, por debajo del 90 % previsto. Descontando los textos que no eran evaluables, la revisión corrigió el **18.3 % [14.6, 22.6]** de la cola, menos que el 24.9 % que anticipaba el *dev* y fuera de su intervalo. Las correcciones se concentran en un error concreto: predicciones `POS` que en realidad eran quejas, que fueron un tercio de esas predicciones, frente a una de cada cinco de las `NEU` y muy pocas de las `NEG`. Es decir, la revisión rescata precisamente las quejas escondidas que motivan el proyecto. La cola tomó unos 80 minutos de trabajo activo, más que los 40 a 60 estimados ([informe de temas por día y versiones, sección 6](../../analytics/incidents/incidents_report.md); [métricas de la validación de la cola](../../analytics/incidents/hitl_validation_v0_metrics.json)).

## 3.2.7 El *Satisfaction Gap* por banco

Esta sección responde a P3: cómo estimar la brecha entre estrellas y texto por banco, con intervalos válidos, con un oro de 1 730 etiquetas humanas.

**Las estimaciones no dependen del predictor.** PPI se corrió con dos predictores: Gemini sobre la plata (99 018 filas) y RoBERTuito calibrado sobre una muestra nueva (99 789 filas). La muestra nueva fue necesaria porque PPI exige que la muestra sin etiqueta sea independiente del entrenamiento del predictor, y la plata no lo es para RoBERTuito. Se usó PPI++, que ajusta por celda el peso de las predicciones y nunca deja el intervalo más ancho que el del oro solo ([Angelopoulos et al., 2026](../05_referencias.md#angelopoulos2026ppiplus)), en 19 celdas de banco y periodo. Los dos predictores dan cifras compatibles entre sí y con el oro solo (tabla 3.4), lo que indica que la estimación descansa en las etiquetas humanas y no en las particularidades de un modelo.

**Tabla 3.4.** Estimaciones en el corpus con PPI y dos predictores, frente al oro solo.

| Medida | PPI con Gemini | PPI con RoBERTuito ajustado | Oro solo |
| :--- | :--- | :--- | :--- |
| Texto `NEG` | 27.4 % [26.6, 28.2] | 26.3 % [25.4, 27.2] | 27.0 % [23.7, 30.2] |
| Estrellas distintas del texto | 11.6 % [10.5, 12.6] | 11.7 % [10.6, 12.8] | 12.1 % [9.7, 14.5] |
| Incongruencia en los extremos | 4.7 % [4.1, 5.4] | 4.8 % [4.2, 5.5] | 5.2 % [3.6, 6.9] |
| Texto más negativo que las estrellas | 10.5 % [9.4, 11.5] | 10.5 % [9.4, 11.7] | 11.0 % [8.7, 13.4] |
| Texto más positivo que las estrellas | 0.9 % [0.7, 1.1] | 0.8 % [0.5, 1.1] | 1.0 % [0.4, 1.7] |
| Brecha neta ordinal (de −2 a +2) | −0.142 [−0.158, −0.126] | −0.138 [−0.154, −0.122] | −0.150 [−0.187, −0.112] |

*Fuente:* [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) y [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json), claves `objetivos.<medida>.corpus`; el oro solo es el del archivo de Gemini.

**El ancho de los intervalos.** La ganancia de PPI está en la precisión. En el corpus, según la medida, sus intervalos son **de 2.0 a 4.1 veces más estrechos** que los del oro solo, y por banco, en el texto `NEG` y en las estrellas distintas del texto, **de 1.5 a 5.7 veces** (figura 3.6). Con las mismas etiquetas humanas, eso equivale a haber anotado varias veces más reseñas. PPI ayuda menos en 2023–2024 y en las medidas raras, donde el oro casi no tiene casos con los que corregir al predictor ([informe de calibración, sección 3.1](../../analytics/calibration/calibration_report.md#31-con-gemini-opción-a-hecho)).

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
*Fuente:* [métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json) y [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json), claves `objetivos.neg` y `objetivos.estrellas_difiere`, en `corpus` y `por_banco.<banco>` (`ppi.ancho`, `solo_oro.ancho`).

**El *gap* en estrellas.** El indicador es el promedio de estrellas menos el puntaje del texto (`NEG` = 1, `NEU` = 3, `POS` = 5), estimado con PPI y RoBERTuito calibrado. En el corpus, las estrellas quedan **+0.21 [0.17, 0.24]** por encima de lo que expresa el texto: un poco más de dos décimas de estrella de satisfacción que el texto no respalda. Con el oro solo la estimación puntual es casi la misma, pero con un intervalo 2.2 veces más ancho ([informe de calibración, sección 3.5](../../analytics/calibration/calibration_report.md)).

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

*Cómo leerla:* un *gap* positivo dice que las estrellas son más altas de lo que expresa el texto. Con el oro solo, los intervalos del Banco Verde y del Banco Morado cruzarían el cero. La brecha neta ordinal mide lo mismo en clases, sin el artefacto de la escala de 1 a 5.
*Fuente:* [`tnss_score_v0_metrics.json`](../../analytics/calibration/tnss_score_v0_metrics.json), claves `estimaciones.estrellas`, `estimaciones.score_clase` y `estimaciones.gap_clase` (`ppi` y `solo_oro`); [métricas de PPI con RoBERTuito](../../analytics/calibration/ppi_v0_m4_metrics.json), clave `objetivos.brecha_neta.por_banco`.

Por banco, el *gap* va de **+0.10** en el Banco Verde a **+0.26** en el Banco Azul, y el Banco Verde queda por debajo del Azul, el Rojo y el Gris, con intervalos que no se tocan; el suyo solo se traslapa con el del Banco Morado, y los de los otros cuatro se traslapan entre sí. La propuesta original del proyecto suponía un *gap* de alrededor de +0.8 para el Banco Azul y de +0.2 para el Banco Morado; lo medido es +0.26 y +0.21, así que **la hipótesis inicial no se confirma**: las estrellas esconden quejas en todos los bancos, pero en una medida parecida y mucho menor de la que se esperaba para el banco con peor calificación ([informe de calibración, sección 3.5](../../analytics/calibration/calibration_report.md)). La brecha neta ordinal confirma que el Banco Verde es el de menor brecha; entre los otros cuatro el orden cambia respecto del *gap*, pero sus intervalos también se traslapan.

**Las definiciones descartadas.** Antes de fijar el indicador se probaron otras tres formas de calcularlo, y cada una se descartó por una razón distinta ([informe de calibración, sección 3.5](../../analytics/calibration/calibration_report.md); [métricas del puntaje del texto](../../analytics/calibration/tnss_score_v0_metrics.json)):

* **Con las probabilidades** (1·p(`NEG`) + 3·p(`NEU`) + 5·p(`POS`)), el agregado es el mismo (*gap* de +0.209 [0.180, 0.238]), pero por reseña es peor: el error absoluto medio contra el oro sube de 0.075 con la clase a 0.107. Con esta variante el Banco Azul daría +0.27, una cifra que no es la del indicador.
* **Con 1 + 4·p(`POS`)**, la propuesta original, lo neutro cuenta como queja y el *gap* sube a **+0.28** [0.23, 0.32].
* **Con el factor α** de la propuesta original, el *gap* solo se escala por (1 − α), y α no se puede estimar sin una calificación verdadera de 1 a 5.

La escala de clases tiene, además, un artefacto conocido. Del *gap* puntual del predictor sin corregir con el oro (+0.19), las reseñas discordantes aportan +0.23 y las concordantes restan 0.04, porque cada reseña de 4★ con texto positivo, el 6.6 % del corpus, cuenta como una estrella de diferencia aunque estrellas y texto digan lo mismo. La brecha neta ordinal no tiene ese artefacto, y por eso se publica al lado del *gap*.

## 3.2.8 Familias y tópicos

Esta sección aporta evidencia a P4: qué capa de temas necesita la medición para operar y para cualquier intento de detectar incidentes. Las familias y los tópicos se calculan sobre las reseñas negativas de dos palabras o más, que son algo más de una de cada cuatro filas del corpus (figura 3.8).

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

**Las familias.** Gemini asigna a cada reseña negativa una o varias de 11 familias de aspectos, más dos marcas independientes: una que dice que la queja se atribuye a una actualización de la app y otra para los problemas de seguridad o privacidad. Con la tercera versión de la taxonomía, en 1 500 extracciones que representan unas 706 000 negativas, una de cada cuatro reseñas menciona dos familias o más, una de cada diez no nombra ningún problema concreto, el 16.3 % lleva la marca de actualización y el 2.1 % la de seguridad ([informe del análisis exploratorio, sección 5.2.1](../../analytics/eda/eda_report.md)). Para validar la codificación, el autor codificó a ciegas 300 negativas: el conjunto completo de familias coincidió con el de Gemini en el **58.3 % [52.7, 64.0]** de los casos, y el acuerdo por familia va de un κ de **0.55** en la falla general a **0.86** en la lentitud (figura 3.9). La coincidencia exacta es exigente porque basta una familia de más o de menos para fallar. Por familia, todas las que tienen casos suficientes alcanzan el κ de 0.60 que pedía la guía salvo la falla general (0.55), que es además la más frecuente: sus prevalencias se miden con más error que las de las demás.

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
| Otro problema (último recurso) | 0.6 % [0.3, 1.1] | 1.1 % | 0.000 |
| Marca de actualización (`u`) | 16.3 % [14.4, 18.2] | 17.7 % | 0.70 |
| Marca de seguridad (`s`) | 2.1 % [1.4, 2.8] | 2.7 % | 0.56 |

*Cómo leerla:* la prevalencia es la fracción de negativas que menciona la familia (una reseña puede tener varias); la primera columna pondera las filas por su probabilidad de inclusión y la segunda cuenta cada texto único una vez. La guía pedía un κ de al menos 0.60; el de la marca de seguridad no es concluyente (de 6 a 8 casos en 300).
*Fuente:* [`aspects_v2_1_metrics.json`](../../analytics/eda/aspects_v2_1_metrics.json), claves `poblacion_filas_neg` y `validacion_autor.muestra`; [`model_monitor_v0_metrics.json`](../../analytics/scale/model_monitor_v0_metrics.json), clave `familias_gemini_muestra_v21.por_familia`; [`backfill_aspects_v0_metrics.json`](../../analytics/incidents/backfill_aspects_v0_metrics.json), clave `prevalencia_por_texto`.

La taxonomía llegó a su forma final a través de resultados negativos. En la primera versión, una familia que mezclaba diseño y actualizaciones no alcanzaba un acuerdo aceptable y la proporción de reseñas con varias familias se inflaba; en la segunda, la familia de usabilidad no pasó la regla de validación ([informe del análisis exploratorio, sección 5.2.1](../../analytics/eda/eda_report.md)). Gemini, además, no es reproducible reseña por reseña: al repetir unas 40 000 negativas con el mismo *prompt* y el mismo modelo, el conjunto exacto de familias coincidió en dos de cada tres casos. La marca de actualización, en cambio, coincidió en casi todos, y las proporciones agregadas no cambiaron ([informe de temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)). Las familias sirven, por lo tanto, para medir proporciones, no para afirmar algo sobre una reseña aislada.

**Los tópicos.** Se buscaron con BERTopic ([Grootendorst, 2022](../05_referencias.md#grootendorst2022)) sobre las 40 382 negativas únicas de la plata, con *embeddings* de MiniLM multilingüe ([Wang et al., 2020](../05_referencias.md#wang2020minilm)), UMAP ([McInnes et al., 2018](../05_referencias.md#mcinnes2018)) y HDBSCAN ([Campello et al., 2013](../05_referencias.md#campello2013)). El piloto, en el Banco Azul y el Banco Morado (unos 17 000 textos), comparó configuraciones de HDBSCAN con tres semillas de UMAP y midió con el índice de Rand ajustado (ARI) cuánto se parecen las tres particiones (figura 3.10).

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

El resultado es negativo: los tópicos dependen de la semilla. Entre las configuraciones de MiniLM que no colapsan, el ARI va de **0.40 a 0.975**, y las pocas que parecen estables lo son porque agrupan casi todo en unos cuantos tópicos. La más estable de las que no colapsan termina colapsando en algunos puntos del barrido de longitud mínima, y RoBERTuito base colapsa siempre, porque no se entrenó para la similitud de oraciones ([informe de tópicos, sección 2.1](../../analytics/topics/topics_report.md#21-embeddings-minilm-sí-robertuito-base-no)). La configuración final, por cláusulas y en los cinco bancos (97 tópicos), no se midió entre semillas; con la misma semilla reproduce todas sus asignaciones, pero eso es reproducibilidad, no estabilidad ([informe de temas por día y versiones, sección 2.2](../../analytics/incidents/incidents_report.md)).

Los demás resultados van en la misma dirección. Ninguna unidad de análisis permite recuperar las reseñas con varios aspectos a partir de los tópicos, aunque trabajar por cláusulas sube la cobertura del 63 al 76 % ([informe de tópicos, sección 4.1](../../analytics/topics/topics_report.md#41-la-comparación-de-unidades-no-cambia-con-v21)). De 35 tópicos revisados por el autor, 19 resultaron útiles para producto o para ingeniería, pero **ninguno era un tema nuevo** fuera de la taxonomía de familias, y cerca de un tercio del peso de los principales era ruido o retórica ([informe de tópicos, sección 4.7](../../analytics/topics/topics_report.md#47-revisión-del-autor-fase-4)). El corte de longitud mínima, que se esperaba de cinco o seis palabras, resultó de una sola: casi la mitad de las negativas de dos palabras ya nombra un problema concreto ([informe de tópicos, sección 4.3](../../analytics/topics/topics_report.md#43-topic_too_short-k--1-se-confirma-con-v21-y-los-5-bancos)). De cuatro hipótesis temporales declaradas de antemano, solo se confirmó una, la de la marca de actualización: sube del 13.4 % en los primeros días tras una versión al 22.5 % en la segunda semana, y en los meses de incidente conocidos del Banco Azul llega al 61.1 % [49.6, 71.5], contra el 14.1 % del resto ([informe de tópicos, sección 4.4](../../analytics/topics/topics_report.md#44-h-t4-la-marca-u-sube-tras-cada-versión-y-en-los-incidentes-se-confirma)).

Con esa evidencia, el autor adoptó un diseño híbrido: las familias miden, la marca de actualización alerta y los tópicos quedan como capa de detalle curada, con identificadores congelados entre reajustes ([nota de decisión de tópicos](../../analytics/topics/topics_decision_note.md)).

## 3.2.9 Escala y costo

Esta sección aporta la evidencia de costo de P4: si el modelo se puede operar a escala sin un gasto que lo vuelva insostenible.

**Inferencia en CPU.** En Cloud Run, con una vCPU y 2 GiB de memoria, RoBERTuito ajustado procesa **22.6 textos por segundo** cuando los textos se ordenan por longitud antes de agruparlos en lotes, y unas cuatro veces menos sin ordenar; la misma ganancia aparece en todos los entornos (figura 3.11), así que ordenar es la decisión de ingeniería que más rinde. Cloud Run resultó unas 6.5 veces más lento que el Apple Silicon de la computadora del autor con un hilo. La cuantización int8 conserva la calidad (el acuerdo con el modelo original es del 99.75 %) y acelera en x86, pero en ARM es más lenta. La memoria pico fue de 1.2 a 1.4 GB, de modo que 1 GiB no alcanza ([informe de escala, sección 1](../../analytics/scale/scale_report.md)). A esa velocidad, predecir todo el histórico tomaría unas 17 horas de CPU, y el *delta* diario, de unos 500 textos, unos 25 segundos: el costo recurrente es despreciable.

**El histórico en GPU.** El histórico se predijo en la T4 de Kaggle el 22 de octubre de 2026: 1 429 675 textos únicos, que cubren las 2 653 238 filas de la tabla de reseñas sanitizadas a esa fecha. Cada semilla tomó **unos 6 minutos de GPU**, más **27 minutos de preparación** dedicados sobre todo a la tokenización. Las clases coincidieron prácticamente en todos los textos con las de la muestra de PPI, y el costo fue nulo ([informe de escala, sección 9](../../analytics/scale/scale_report.md)).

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

**Las familias con Gemini.** A diferencia del sentimiento, las familias sí tienen un costo por texto, de unos **$0.091 por cada 1 000 textos**, y se mantuvo igual en las tres corridas. Con esa tarifa se había proyectado un histórico de unas 788 000 negativas por unos $72; lo medido fue de **659 416 textos por $60.61** ([informe de temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)). Como referencia, la plata de sentimiento había costado $3.37 ([informe de la plata](../../analytics/labeling/silver_v0_report.md)), y usar Gemini como clasificador de sentimiento, la alternativa descartada, habría costado unos $72 por el histórico y unos dos centavos de dólar al día por el *delta* ([registro de decisión, sección 1](../../analytics/decision_record.md)).

**Línea base del monitoreo.** Con las series mensuales del histórico, comparando cada mes con sus 12 previos, los umbrales de deriva quedaron en un z robusto de 4 o más y un PSI de 0.25 o más. Con ellos, cada serie habría alertado, por banco, entre ningún mes y poco más de uno al año, una frecuencia que una persona puede atender ([informe de escala, sección 2](../../analytics/scale/scale_report.md)). El umbral de reentrenamiento salió de una simulación: con 300 revisiones por trimestre, un modelo que no ha cambiado tiene un κ por debajo de 0.894 solo en el 5 % de los trimestres, de donde sale el umbral de 0.89 ([métricas del monitor del modelo](../../analytics/scale/model_monitor_v0_metrics.json)). Una medición fue negativa: la búsqueda semántica en BigQuery tarda de 4.7 a 8.9 segundos por consulta y solo cabe en la cuota gratuita si la tabla se particiona por mes ([informe de escala, sección 5.1](../../analytics/scale/scale_report.md#51-filtrar-antes-de-buscar-baja-lo-facturado-2026-10-22)).

## 3.2.10 Temas por día y la señal de incidentes (resultado no alcanzado)

Esta sección cierra P4 por el lado negativo: explica por qué la medición no alcanzó para detectar incidentes. Lo que se entrega es una comparación exploratoria de ventanas de la señal, con su límite, y dos vistas descriptivas.

**El antecedente mensual.** La primera prueba usó tres incidentes conocidos del Banco Azul: una falla atribuida a una actualización en julio de 2024 y un rediseño de la app en octubre y noviembre de 2025. Con un z robusto de 3 o más contra los 12 meses previos, las series de tópicos detectaron los tres incidentes con alrededor de un mes de cada diez en falsa alarma; las de familias y marca de actualización también los detectaron, pero con el doble de falsas alarmas, y la marca sola detectó dos de tres con muy pocas. Las familias de diseño visual y de usabilidad avisaron en septiembre de 2025, un mes antes del rediseño, algo que el volumen de reseñas no hizo ([informe de tópicos, sección 4.6](../../analytics/topics/topics_report.md#46-series-y-señal-por-familia-y-tópicos-contra-familias-a-escala)). Con esos mismos incidentes, ponderar la prioridad por los votos de utilidad de las reseñas empeoró el orden, al punto de que julio de 2024 cayó al lugar 17 ([métricas de priorización](../../analytics/calibration/priority_v0_metrics.json)). Aun así, tres incidentes de un solo banco no permiten fijar umbrales.

**La comparación de ventanas.** Para tener más casos, el autor reunió una lista de 107 incidentes reportados por medios de México, de los cuales 101 caen en el periodo evaluable, repartidos entre los cinco bancos. La señal es la suma de negativas predichas en una ventana de *w* días comparada, con z robusto, con las ventanas previas del mismo largo; un incidente cuenta como detectado si hay una alerta entre su fecha y *w* días después. Para comparar ventanas al mismo costo, el umbral de cada banco es el menor z cuyo porcentaje de días marcados no pasa un presupuesto del 5, 10 o 20 % ([informe de temas por día y versiones, sección 1.2](../../analytics/incidents/incidents_report.md#12-método)).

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

La ventana de un día capta más incidentes con cualquier presupuesto: con el 10 % de días marcados detecta algo más de la mitad, contra menos de un tercio de la ventana semanal y una sexta parte del mes calendario. Los incidentes de la lista son, en su mayoría, caídas breves, y una ventana larga diluye un pico de un día entre muchos días normales. El *recall* varía mucho por banco: es alto en el Banco Azul y el Banco Rojo y bajo en el Banco Gris y el Banco Morado ([métricas de la señal](../../analytics/incidents/signal_v0_metrics.json)). La ventaja de la ventana diaria resiste la imprecisión de las fechas: con una tolerancia de siete días sigue por encima de las demás, y en la mayoría de los incidentes con un pico claro cerca de la fecha reportada, el pico cae ese mismo día o el siguiente ([informe de temas por día y versiones, sección 1.4](../../analytics/incidents/incidents_report.md#14-sensibilidad-a-la-imprecisión-de-las-fechas)). La ventana larga, sin embargo, ve lo que la diaria no: una lentitud de las transferencias del Banco Morado en octubre de 2023 no se nota el día del reporte, pero es un pico muy claro en el mes ([informe de temas por día y versiones, sección 1.3](../../analytics/incidents/incidents_report.md#13-resultado-la-ventana-de-1-día-capta-más-incidentes)).

**El límite.** La comparación no valida un detector, por cuatro razones ([informe de temas por día y versiones, secciones 1.1 y 3](../../analytics/incidents/incidents_report.md#3-alcance-acotado-a-lo-descriptivo-decisión-del-autor-2026-10-22)):

* la lista no es exhaustiva (no incluye redes sociales), así que mide el *recall*, no la precisión;
* está sesgada hacia las caídas de uno o dos días que llegan a la prensa, y casi no tiene problemas sostenidos, que son los que favorecen a la ventana larga;
* las fechas son imprecisas: la del medio es la de publicación, y la de la reseña, la de su última edición;
* con umbrales elegidos sobre la misma lista, cualquier *recall* estaría ajustado a la muestra.

Por esas razones, el 22 de octubre de 2026 el autor sacó la detección de incidentes del alcance del proyecto, y la comparación se conserva como resultado exploratorio ([registro de decisión, sección 3](../../analytics/decision_record.md)).

**Lo que se entrega en su lugar.** En lugar de un detector se entregan dos vistas descriptivas, sin umbral ni marca de incidente. La primera es el top 5 diario de familias y tópicos útiles por banco, con la participación habitual de cada tema en los 28 días previos como referencia. Acceso y autenticación ocupa el primer lugar en casi la mitad de los días, y en una caída del Banco Azul el 12 de septiembre de 2021 la falla general reunió tres cuartas partes de las negativas del día, cuando su participación habitual era de menos de una cuarta parte ([informe de temas por día y versiones, sección 4](../../analytics/incidents/incidents_report.md)). La segunda es la vista por versión de la app, con al menos 50 reseñas por versión: la versión del rediseño del Banco Azul, publicada el 19 de octubre de 2025, reúne 13 475 reseñas, casi nueve de cada diez negativas, y en tres cuartas partes de las quejas el problema se atribuye a la actualización ([informe de temas por día y versiones, sección 5](../../analytics/incidents/incidents_report.md)). Las dos vistas coinciden con episodios conocidos, pero coincidir no es detectar.
