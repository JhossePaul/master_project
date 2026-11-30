# 3.2 Resultados

Esta sección presenta lo que se midió. Empieza con el corpus y la elegibilidad, y sigue el orden de las preguntas de investigación de la sección 1.3. Primero se mide cuánto ruido tienen las estrellas y en qué dirección, junto con la calidad de las etiquetas que permiten afirmarlo (3.2.2 y 3.2.3). Después se compara el modelo propio con el LLM y con los métodos robustos al ruido (3.2.4 a 3.2.6), y se estima la brecha entre estrellas y texto por banco (3.2.8). La calibración y la revisión humana (3.2.7) van antes de la brecha porque una de sus estimaciones usa el modelo calibrado. Al final están las familias y los tópicos (3.2.9), la escala y el costo (3.2.10) y los límites de la detección de incidentes (3.2.11). Los resultados negativos se informan con el mismo detalle que los positivos. Las cifras son las del cierre de la experimentación, el 23 de octubre de 2026, sobre el corpus de 2 649 047 reseñas tomado el 16 de octubre, salvo donde se indica otra base; las de la operación se presentan en el capítulo 4.

## 3.2.1 Corpus, exploración y elegibilidad

La sanitización encontró 16 datos personales en 15 filas del corpus ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales); [extracción completa](../../operations/full_backfill.md)). En las 1 000 reseñas aleatorias del oro en las que se buscaron nombres de personas no apareció ninguno, lo que da una cota superior del 0.3 % al 95 % ([informe del oro de la segunda ronda, sección 5](../../analytics/labeling/gold_v1_report.md)).

El promedio de estrellas no es estable en el tiempo. En casi todos los bancos pasó de 1.9–3.5 antes de 2018 a 4.2–4.5 desde 2019. También cambia con la longitud del texto: las reseñas de una palabra promedian 4.75 estrellas; las de 11 a 20, 3.37; las de 21 a 40, 2.53, y las de más de 60, cerca de 1.9. Los elogios son cortos y las quejas, largas. Quitar las reseñas cortas sesga los agregados hacia lo negativo y quitar las largas, hacia lo positivo ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)).

Pocos textos concentran el corpus. Tras la limpieza hay 1 383 138 textos únicos, el 52.2 % de las filas. Los 100 más frecuentes cubren el 31.1 % de las filas, y la forma más frecuente, un elogio de una palabra, el 6.5 %. Inferir una vez por texto único ahorra cerca de la mitad del cómputo. El detector de idioma marcó 48 176 filas como inglés o portugués, pero en la muestra revisada casi todas eran español informal con faltas; excluirlas habría quitado el registro más coloquial. El tope de 128 tokens trunca menos del 0.1 % de las filas con los dos tokenizadores ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales); [sección 5.1](../../analytics/eda/eda_report.md#51-longitud-en-tokens)).

La serie mensual tiene picos, pero no ciclos. Hay campañas aparentes de calificación (el Banco Rojo en diciembre de 2018, con 21 069 reseñas cortas y 4.39 estrellas) e incidentes aparentes (el Banco Azul en octubre de 2025, con 18 493 reseñas y el 60.9 % de una estrella). La quincena sube el volumen de todas las estrellas por igual y no hay ciclo trimestral ([patrones temporales](../../analytics/eda/eda_temporal_report.md)).

Con las reglas de la tabla 3.1, 2 607 115 filas son elegibles para el sentimiento y 703 353 para familias y tópicos (tabla 3.4). La versión previa de las reglas, con la que se tomaron las muestras, admitía 2 629 279 filas para el sentimiento. La diferencia son las 22 164 reseñas de una palabra que el léxico no cubre.

**Tabla 3.4.** Filas por regla de elegibilidad, sobre las 2 649 047 del corpus.

| Tarea | Resultado | Filas | % |
| :--- | :--- | ---: | ---: |
| Sentimiento | Excluida: texto sin palabras | 8 | 0.00 |
| Sentimiento | Excluida: sin letras ni dígitos | 19 586 | 0.74 |
| Sentimiento | Excluida: Banco Morado antes de 2020 | 174 | 0.01 |
| Sentimiento | Excluida: una palabra que el léxico no cubre | 22 164 | 0.84 |
| Sentimiento | Elegible por léxico | 443 469 | 16.74 |
| Sentimiento | Elegible por modelo | 2 163 646 | 81.68 |
| Familias y tópicos | Excluida: sin sentimiento | 41 932 | 1.58 |
| Familias y tópicos | Excluida: sentimiento distinto de `NEG` | 1 893 282 | 71.47 |
| Familias y tópicos | Excluida: negativa de una palabra | 10 381 | 0.39 |
| Familias y tópicos | Elegible | 703 353 | 26.55 |

*Nota:* en familias y tópicos, 99 filas (0.004 %) no tienen predicción en el *backfill*. Por banco, la exclusión del sentimiento va del 1.5 % al 1.9 % (sección 3.2.9).
*Fuente:* [reglas de elegibilidad](../../analytics/eda/eligibility_rules.md); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

Antes de 2020, la app del Banco Morado recibía de 1 a 15 reseñas al mes (175 entre 2015 y 2019), y desde entonces el volumen crece de forma sostenida. El corte elimina 174 filas y no 175 porque una cae antes en la regla de contenido. El corte alternativo habría eliminado 542, el 0.02 % del corpus ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md#tarea-tnss)).

Las 465 633 reseñas de una palabra que superan las tres primeras reglas promedian casi cinco estrellas. Excluirlas todas bajaría el promedio de cada banco entre 0.10 y 0.21 estrellas, un sesgo del mismo orden que el *gap* que se quería medir, y no evitaría errores, porque los modelos aciertan en ellas cerca del 96 % de las veces. El léxico resultante tiene 151 formas. Al construirlo cubría el 95.3 % de esas filas, y con las reglas vigentes clasifica 443 469, el 95.2 %. Excluir solo las que no cubre deja un sesgo de −0.001 a −0.007 estrellas ([EDA, sección 5.3](../../analytics/eda/eda_report.md#53-léxico-determinista-para-reseñas-de-una-palabra)).

## 3.2.2 Las estrellas como etiqueta

La medida principal sale del *dev* aleatorio de la segunda ronda del oro, 600 reseñas estratificadas por banco, periodo y estrellas, anotadas a ciegas y ponderadas por el inverso de su probabilidad de inclusión. Si las estrellas se convierten en clase (1–2★ `NEG`, 3★ `NEU`, 4–5★ `POS`), una de cada ocho reseñas evaluables, el 12.5 % (con un error estándar, EE, de 1.3 puntos), tiene estrellas que no dicen lo mismo que su texto, y el 5.7 % (EE 1.0) cae en la incongruencia de los extremos. El acuerdo de las estrellas con el oro, un κ de 0.68, es "sustancial" en la escala de [Landis y Koch (1977)](../05_referencias.md#landis1977), pero está lejos del de una etiqueta perfecta ([informe del oro, sección 2](../../analytics/labeling/gold_v1_report.md#2-población-con-dev-aleatorio-n--600)). La cifra es, además, estable. La primera ronda del oro y su re-anotación a ciegas dieron alrededor del 10 %, dentro de poco más de un error estándar combinado de la segunda ([historia de los resultados del análisis](../../analytics/README.md#qué-cifra-citar)).

El ruido no se reparte por igual y se concentra en los niveles intermedios de la escala (figura 3.1). En el oro, la mayoría de las reseñas de 3★ y casi un tercio de las de 4★ tienen texto negativo, mientras que en las de 5★ eso ocurre pocas veces. La plata de Gemini, con unas 100 000 filas ponderadas, reproduce la misma forma con más precisión, con texto negativo en casi tres cuartas partes de las reseñas de 3★ y en el 28.5 % de las de 4★ ([informe de la plata, sección 1](../../analytics/labeling/silver_v0_report.md#sentimiento-del-texto-por-estrellas-ponderado)). Esto importa porque la 3★ es el único origen posible de la clase neutra cuando se entrena con estrellas, y casi nunca es texto neutro.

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
*Fuente:* [informe del oro, sección 2](../../analytics/labeling/gold_v1_report.md#2-población-con-dev-aleatorio-n--600) e [informe de la plata, sección 1](../../analytics/labeling/silver_v0_report.md#sentimiento-del-texto-por-estrellas-ponderado); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

La dirección del ruido en el corpus se estimó con PPI (sección 3.1.8). El ruido es casi todo de un solo signo. Con Gemini como predictor, el texto es más negativo que las estrellas en el 10.5 % [9.4, 11.5] de las reseñas y más positivo en menos del 1 %, y con RoBERTuito ajustado con la plata de Gemini las cifras son prácticamente las mismas (tabla 3.5). Las reseñas de 4–5★ con texto negativo son el 4.5 % del corpus, mientras que las de 1–2★ con texto positivo son casi inexistentes ([registro de decisión, sección 5](../../analytics/decision_record.md)). Con PPI, la proporción de estrellas distintas del texto queda en torno al 11.6 % con cualquiera de los dos predictores, compatible con el 12.1 % [9.7, 14.5] que da el oro solo con las mismas 794 etiquetas; el 12.5 % citado antes corresponde a las 600 de la segunda ronda ([informe de calibración, sección 3](../../analytics/calibration/calibration_report.md#3-estimaciones-poblacionales-con-ppi)). Las estrellas, en suma, no se equivocan al azar, sino que esconden quejas. En la taxonomía de [Abaiyan et al. (2026)](../05_referencias.md#abaiyan2026), todo este desacuerdo cae bajo el *Label Noise Bias*, y el caso del texto negativo con 4–5★ es el *Polite Inflator*. El *Obligatory 5-Star*, que en esa taxonomía es el texto neutro con 4–5★, es poco frecuente en este corpus, porque el texto neutro es raro en cualquier nivel de estrellas (figura 3.1).

## 3.2.3 Calidad de las etiquetas

El ruido de las estrellas solo se puede afirmar si el oro es confiable, y la comparación con Gemini necesita una referencia de cuánto discrepan dos personas entre sí.

Con la versión vigente del *prompt*, Gemini coincide con el autor en el 95.7 % del *dev* aleatorio de la segunda ronda, con un κ de 0.92 sobre 600 reseñas. Es la mejor estimación disponible, porque ni la guía ni el *prompt* se ajustaron con esos textos. En el *dev* dirigido, el de los casos difíciles, el acuerdo baja a 0.60, y su punto débil es la clase neutra, donde acierta apenas la mitad de los casos ([informe del oro, sección 3](../../analytics/labeling/gold_v1_report.md#3-gemini-prompt_v3-contra-el-oro)).

En los 100 ítems que anotó la segunda persona, su acuerdo con el autor fue de κ 0.81 [0.70, 0.91] con cuatro clases y de 0.87 [0.75, 0.96] con tres, en los ítems que ambos juzgaron evaluables. En la parte de esos ítems que pertenece al *dev*, Gemini coincidió con cada persona más de lo que ellas coincidieron entre sí, y las estrellas quedaron por debajo de todos. Los desacuerdos se explican sobre todo por la regla de la queja concreta, en textos con elogios y una queja puntual que la guía manda a `NEG` y que una lectura del tono general llevaría a `POS` ([informe del oro, sección 7](../../analytics/labeling/gold_v1_report.md#7-acuerdo-entre-anotadores-gold_v1_a2)). El techo humano, por lo tanto, ronda un κ de 0.8 a 0.9, y Gemini ya está en él.

La consistencia del propio oro también se midió. Al re-anotar 50 ítems, el autor repitió su etiqueta en el 96 % de los casos, con un κ de 0.93 ([informe del oro, sección 1](../../analytics/labeling/gold_v1_report.md#1-calidad-del-etiquetado)). En la calibración inicial, el anotador eligió la lectura amplia de la queja en nueve de los diez textos donde dos versiones del *prompt* discrepaban ([informe de la primera ronda del oro, sección 1.3](../../analytics/labeling/gold_v0_report.md)).

Ver la propuesta de Gemini en la primera ronda subió el acuerdo con Gemini en siete puntos, del 92.5 % al 99.5 % (el κ pasó de 0.84 a 0.99), a la vez que reducía casi a la mitad el tiempo por reseña. Al re-anotarlas a ciegas, esas reseñas quedaron dos puntos por encima del bloque que siempre fue ciego, de modo que el anclaje deja un residuo que no desaparece ([informe de la primera ronda del oro, sección 1.4](../../analytics/labeling/gold_v0_report.md#14-anclaje)). El anclaje también infló a los modelos, porque RoBERTuito ajustado daba un κ de 0.95 en las reseñas asistidas y de 0.90 en las nuevas ([informe del oro, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado)).

En el piloto, pedir una salida compacta bajó el costo un 58 % ([informe del piloto de Gemini](../../analytics/labeling/labeling_pilot_v0.md)). Con un costo tan bajo, la restricción principal pasó a ser el tiempo humano.

Dos hallazgos del etiquetado son negativos. La marca de duda que Gemini puede poner aparece en el 3 % de los textos y no separa los casos difíciles, así que no sirve para decidir qué revisar ([informe del piloto de Gemini, sección 3](../../analytics/labeling/labeling_pilot_v0.md#3-comportamiento-de-las-etiquetas)). Y la temperatura 0 no vuelve determinista a Gemini. Con la versión compacta del *prompt* cambió cerca del 5 % de las etiquetas entre dos corridas, aunque con la versión vigente la estabilidad sube al 99.8 %. Ninguna versión del *prompt* resultó significativamente mejor que otra con 400 reseñas; la diferencia entre la vigente y la original fue de +0.017 [−0.012, 0.049] de κ ([informe del piloto de Gemini, sección 4](../../analytics/labeling/labeling_pilot_v0.md#4-segundo-piloto-salida-compacta-prompt_v1)).

## 3.2.4 Competencia de modelos

El modelo propio ajustado con la plata se acerca a Gemini en el *dev*, con una diferencia que queda en el borde de la significancia. La comparación decisiva, en el *test*, está en la sección 3.2.6.

La figura 3.2 resume los modelos de la tabla 3.3 en el *dev* aleatorio (794 textos evaluables) y en el dirigido (297).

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

*Cómo leerla:* el bloque aleatorio mide cómo reproduce cada modelo al oro en una muestra representativa; el dirigido, los casos difíciles, y no es poblacional. Las variantes de Delora y la RCE se describen en la sección 3.1.6. Con tres semillas se da el rango; el IC de una semilla de RoBERTuito ajustado es de unos ±0.025.
*Fuente:* [informe de la competencia de modelos, sección 1](../../analytics/sentiment/sentiment_models_v0_report.md#1-resultados-en-el-oro-dev) e [informe del oro, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

RoBERTuito y BETO, tal como los publica la biblioteca *pysentimiento* ([Pérez et al., 2024](../05_referencias.md#perez2024pysentimiento); [Pérez et al., 2022](../05_referencias.md#perez2022robertuito); [Cañete et al., 2020](../05_referencias.md#canete2020)), quedan por debajo de las estrellas en el *dev* aleatorio cuando se usan sin ajuste, aunque las superan en el dirigido, con diferencias de κ cuyos intervalos excluyen el cero. La causa está en el esquema de etiquetas y no en la capacidad de los modelos, que se entrenaron con tuits cuyo criterio llama neutra a la mezcla de elogio y queja que la guía de este proyecto marca como `NEG`. TextBlob, un léxico en inglés, no sirve para este corpus ([informe de la competencia de modelos, sección 1](../../analytics/sentiment/sentiment_models_v0_report.md#1-resultados-en-el-oro-dev)).

Un TF-IDF entrenado con las estrellas solo aprende a reproducirlas, y su ventaja sobre ellas no es significativa. La corrección *forward*, con una matriz de transición estimada con la plata ([Patrini et al., 2017](../05_referencias.md#patrini2017)), sube el κ a 0.831, pero nunca predice `NEU` y queda por debajo del mismo TF-IDF entrenado directamente con la plata. *Confident learning* ([Northcutt et al., 2021](../05_referencias.md#northcutt2021)) empeora el resultado, y de lo que marcó como ruido solo la mitad lo era según la plata ([informe de la competencia de modelos, sección 9](../../analytics/sentiment/sentiment_models_v0_report.md)). Corregir el ruido de las estrellas, en suma, rinde menos que cambiar de etiqueta.

El TF-IDF con regresión logística entrenado con la plata llega a un κ de 0.869, casi dos décimas por encima de las estrellas, con un modelo de 6.8 MB. Es la referencia que los modelos más caros tenían que superar.

RoBERTuito, ajustado con 60 287 textos de la plata (sección 3.1.5), alcanza un κ medio de 0.917 y supera al clásico en las tres semillas, con diferencias de unas cinco centésimas que excluyen el cero. BETO ajustado empata en el bloque aleatorio, pero queda por debajo en el dirigido y su señal de incertidumbre es peor (sección 3.2.7). Gemini llega a 0.933, y su ventaja sobre una corrida de RoBERTuito, de +0.021 [−0.000, 0.043], queda en el borde sin excluir el cero; en el bloque dirigido, incluso, se invierte. La diferencia entre los dos está en la clase neutra, donde Gemini acierta de cinco a siete casos más de los 30 del *dev*, mientras que en `NEG`, la clase que importa para encontrar quejas, los dos tienen un *recall* de 0.96 ([informe del oro, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado)). En las 123 reseñas donde las estrellas difieren del oro, que son justamente las que el sistema debe rescatar, el orden se mantiene, con el 78 % de aciertos del clásico, alrededor del 82 % de RoBERTuito y el 85 % de Gemini.

## 3.2.5 Resultados negativos de los modelos

El aprendizaje robusto al ruido no mejoró al ajuste simple con la plata, y otras variantes tampoco.

El detector de Delora, elegido contra la plata sin mirar el oro, alcanzó una precisión de 0.79 a 0.87 contra el oro *dev* según la semilla, pero marcó como ruidosas menos estrellas de las que la plata contradice, alrededor del 18 % frente al 23.6 %. Con el signo corregido (sección 3.1.6), su precisión contra la plata es de 0.93; con el del artículo quedaría bajo el azar ([informe de la competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md#búsqueda-del-detector-de-delora)).

El clasificador resultante fue peor que el ajuste simple en las tres semillas, por unas cinco centésimas de κ, y apenas empató con el modelo clásico. Perdió sobre todo donde el problema es más difícil, en la clase neutra, en los casos del bloque dirigido y en calibración, y además costó unas diez veces más, cerca de una hora por semilla en la GPU T4 de Kaggle contra unos seis minutos ([informe de la competencia de modelos, sección 13](../../analytics/sentiment/sentiment_models_v0_report.md)). El mecanismo se entiende con la figura 3.1. La segunda etapa entrena con las estrellas, y la clase neutra solo puede salir de las 3★, que casi nunca son texto neutro. Por la regla del protocolo, Delora se descartó.

Suavizar las etiquetas de la plata con *label smoothing* ([Szegedy et al., 2016](../05_referencias.md#szegedy2016); [Müller et al., 2019](../05_referencias.md#muller2019)), con ε de 0.1 y 0.2, empató en clasificación, pero calibró peor porque volvió al modelo subconfiado. El ECE en la muestra, sin ponderar, pasó de 0.035 a 0.052 y 0.103 ([informe de la competencia de modelos, sección 14](../../analytics/sentiment/sentiment_models_v0_report.md)). Como son las probabilidades las que deciden qué revisa una persona, el resultado es una pérdida neta.

Tampoco ayudaron otros intentos. Ni un sesgo aditivo hacia la clase neutra, elegido con la plata reciente, ni la limpieza del texto mejoraron el resultado en el oro. Ponderar cada texto por el número de filas que representa quedó en el borde de la significancia en el bloque aleatorio y por debajo en el dirigido ([informe de la competencia de modelos, sección 2](../../analytics/sentiment/sentiment_models_v0_report.md#2-limpieza-del-texto-y-ponderación-ablaciones)). Ninguno se adoptó.

## 3.2.6 La evaluación única en el *test*

Los dos finalistas se compararon una sola vez en el *test*, con la regla de la sección 3.1.6. El *test* tiene 594 textos evaluables, de los cuales solo 22 son neutros. RoBERTuito ajustado obtuvo un κ de 0.929 (media de tres semillas) y Gemini de 0.943. La diferencia es de una a dos centésimas según la semilla, y todos los intervalos de confianza contienen el cero, tanto en la muestra como ponderados. En `NEG` no hay diferencia ni en *recall* ni en precisión; la pequeña ventaja de Gemini está otra vez en la clase neutra, que con 22 ítems se mide con mucha incertidumbre ([informe de la competencia de modelos, sección 15](../../analytics/sentiment/sentiment_models_v0_report.md)). Como las predicciones individuales del *test* no se guardaron, esa partición no tiene matriz de confusión, y la figura 3.3 muestra la del *dev* aleatorio junto a las métricas por clase del *test*.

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
*Fuente:* [informe del oro, sección 6](../../analytics/labeling/gold_v1_report.md#6-comparación-de-modelos-con-dev-ampliado) e [informe de la competencia de modelos, sección 15](../../analytics/sentiment/sentiment_models_v0_report.md); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

El *test* confirmó lo que había mostrado el *dev*, sin señales de optimismo. Los dos modelos subieron un poco y la diferencia media entre ellos bajó de +0.021 a +0.014. RoBERTuito pierde 5 de las 212 quejas del *test* con dos de sus semillas ([registro de decisión, sección 11](../../analytics/decision_record.md#11-límites-y-riesgos-para-la-model-card-y-la-fmea)). Por la regla aprobada, el modelo elegido es RoBERTuito ajustado con la plata de Gemini. En producción se usa la primera semilla, que es también la que se monitorea, y el *test* quedó consumido.

## 3.2.7 Calibración y revisión humana

La temperatura reduce la sobreconfianza del modelo, y sus probabilidades sirven para decidir qué revisa una persona, con un límite en los casos difíciles.

Sin calibrar, RoBERTuito ajustado está sobreconfiado, con una confianza media en el *dev* de 0.995 y una exactitud de 0.971. Con *temperature scaling*, la temperatura queda entre 1.68 y 1.75 y el ECE poblacional baja aproximadamente a la mitad, de 0.023–0.026 a 0.009–0.013. En la semilla desplegada la mejora se repite en el *test* y en la plata reciente, aunque es pequeña y su intervalo roza el cero. En los casos difíciles el ECE sigue alto, y el *vector scaling* no mejoró a la temperatura ([informe de calibración, sección 1](../../analytics/calibration/calibration_report.md#1-calibración-decidido)). La calibración no cambia las clases, pero hace que la confianza signifique lo que dice en la mayoría de los casos.

<!-- figura: fig3_04_confiabilidad -->
**Figura 3.4.** Confiabilidad de RoBERTuito ajustado (semilla desplegada) en el *dev* aleatorio, antes y después de la temperatura, con predicciones fuera de partición y ponderada por población.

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
*Fuente:* [informe de calibración, sección 1](../../analytics/calibration/calibration_report.md#1-calibración-decidido); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

La revisión se decide con la probabilidad máxima calibrada. Un ensamble de las tres semillas no mejora esta señal en la práctica, y la de BETO ajustado es claramente peor, con el doble de área bajo la curva de riesgo.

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
*Fuente:* [informe de calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

Con una cobertura del 90 %, el error entre lo aceptado baja de 2.86 % a 0.42 % [0.03, 1.06], casi nueve de cada diez errores caen en la revisión y la carga es de unos 350 textos por semana. Revisar más casi no ayuda, porque una parte de los errores, entre el 11 y el 14 %, se comete con mucha confianza y ningún umbral la alcanza. Con esa evidencia, el autor fijó el 90 % como valor por defecto de un parámetro configurable ([informe de calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido)).

Los casos difíciles se comportan de otro modo. En el *dev* dirigido, el error entre lo aceptado ronda el 23 % sin revisión y apenas baja a un 17–18 % revisando el 20 % menos seguro, porque en esos textos la confianza calibrada vale menos ([informe de calibración, sección 2](../../analytics/calibration/calibration_report.md#2-umbral-hitl-de-sentimiento-decidido)). La marca de duda de Gemini tampoco ofrece una alternativa, porque no apareció en ninguna de las 199 reseñas de la primera ronda del oro donde se buscó.

En la prueba con la semana del 5 al 11 de octubre, la cola fue de 387 textos y la cobertura real quedó en el 86.4 %, por debajo del 90 % previsto. Descontando los textos que no eran evaluables, la revisión corrigió el 18.3 % [14.6, 22.6] de la cola, menos que el 24.9 % que anticipaba el *dev* y fuera de su intervalo. Las correcciones se concentran en las predicciones `POS` que en realidad eran quejas, un tercio de esas predicciones, frente a una de cada cinco de las `NEU` y muy pocas de las `NEG`. En esa semana, la revisión rescató quejas como las que motivan el proyecto. La cola tomó unos 80 minutos de trabajo activo, más que los 40 a 60 estimados ([informe de temas por día y versiones, sección 6](../../analytics/incidents/incidents_report.md)).

## 3.2.8 El *Satisfaction Gap* por banco

Los intervalos de PPI son más estrechos que los del oro solo, y el *gap* es positivo en los cinco bancos.

Los dos predictores dan cifras compatibles entre sí y con el oro solo (tabla 3.5), lo que indica que la estimación descansa en las etiquetas humanas y no en las particularidades de un modelo.

**Tabla 3.5.** Estimaciones para el corpus con PPI y dos predictores, frente al oro solo.

| Medida | PPI con Gemini | PPI con RoBERTuito ajustado | Oro solo |
| :--- | :--- | :--- | :--- |
| Texto `NEG` | 27.4 % [26.6, 28.2] | 26.3 % [25.4, 27.2] | 27.0 % [23.7, 30.2] |
| Estrellas distintas del texto | 11.6 % [10.5, 12.6] | 11.7 % [10.6, 12.8] | 12.1 % [9.7, 14.5] |
| Incongruencia en los extremos | 4.7 % [4.1, 5.4] | 4.8 % [4.2, 5.5] | 5.2 % [3.6, 6.9] |
| Texto más negativo que las estrellas | 10.5 % [9.4, 11.5] | 10.5 % [9.4, 11.7] | 11.0 % [8.7, 13.4] |
| Texto más positivo que las estrellas | 0.9 % [0.7, 1.1] | 0.8 % [0.5, 1.1] | 1.0 % [0.4, 1.7] |
| Brecha neta ordinal (de −2 a +2) | −0.142 [−0.158, −0.126] | −0.138 [−0.154, −0.122] | −0.150 [−0.187, −0.112] |

*Cómo leerla:* el oro solo usa las 794 etiquetas evaluables del *dev* aleatorio de las dos rondas, ponderadas por 1/π; por eso su proporción de estrellas distintas del texto (12.1 %) no coincide con el 12.5 % de la segunda ronda sola.
*Fuente:* [informe de calibración, secciones 3.1 y 3.2](../../analytics/calibration/calibration_report.md#3-estimaciones-poblacionales-con-ppi); el oro solo es el que se calculó junto con Gemini; artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

La ganancia de PPI está en la precisión. Para el corpus, según la medida, sus intervalos son de 2.0 a 4.1 veces más estrechos que los del oro solo, y por banco, en el texto `NEG` y en las estrellas distintas del texto, de 1.5 a 5.7 veces (figura 3.6). Con las mismas etiquetas humanas, eso equivale a haber anotado varias veces más reseñas. PPI ayuda menos en 2023–2024 y en las medidas raras, donde el oro casi no tiene casos con los que corregir al predictor ([informe de calibración, sección 3.1](../../analytics/calibration/calibration_report.md#31-con-gemini-opción-a-hecho)).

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

*Cómo leerla:* un ancho menor es una estimación más precisa con las mismas 794 etiquetas humanas. Cada razón usa el ancho del oro solo calculado junto con su predictor; los dos anchos difieren en la tercera decimal.
*Fuente:* [informe de calibración, secciones 3.1 y 3.2](../../analytics/calibration/calibration_report.md#3-estimaciones-poblacionales-con-ppi); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

El *gap* de la ecuación (3.16) se estimó con PPI y RoBERTuito calibrado. En el corpus, las estrellas quedan +0.21 [0.17, 0.24] por encima de lo que expresa el texto, es decir, un poco más de dos décimas de estrella de satisfacción que el texto no respalda. Con el oro solo la estimación puntual es casi la misma, pero con un intervalo 2.2 veces más ancho ([informe de calibración, sección 3.5](../../analytics/calibration/calibration_report.md)).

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

*Cómo leerla:* un *gap* positivo dice que las estrellas son más altas de lo que expresa el texto. Las tres primeras medidas se estiman por separado, y por eso el *gap* no es exactamente la resta de las otras dos (sección 3.1.8). Con el oro solo, los intervalos del Banco Verde y del Banco Morado cruzarían el cero. La brecha neta ordinal mide lo mismo en clases, sin el artefacto de la escala de 1 a 5.
*Fuente:* [informe de calibración, secciones 3.3 y 3.5](../../analytics/calibration/calibration_report.md); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

Por banco, el *gap* va de +0.10 en el Banco Verde a +0.26 en el Banco Azul, y el Banco Verde queda por debajo del Azul, el Rojo y el Gris, con intervalos que no se tocan; el suyo solo se traslapa con el del Banco Morado, y los de los otros cuatro se traslapan entre sí. La propuesta original del proyecto suponía un *gap* de alrededor de +0.8 para el Banco Azul y de +0.2 para el Banco Morado. Lo medido es +0.26 y +0.21, así que la hipótesis inicial no se confirma. Las estrellas esconden quejas en todos los bancos, pero en una medida parecida y mucho menor de la que se esperaba para el banco con peor calificación ([informe de calibración, sección 3.5](../../analytics/calibration/calibration_report.md)). La brecha neta ordinal confirma que el Banco Verde es el de menor brecha; entre los otros cuatro el orden cambia respecto del *gap*, pero sus intervalos también se traslapan.

Las tres formas alternativas de calcular el indicador se descartaron, cada una por una razón distinta ([informe de calibración, sección 3.5](../../analytics/calibration/calibration_report.md)):

* Con las probabilidades, $1\,p(\texttt{NEG}) + 3\,p(\texttt{NEU}) + 5\,p(\texttt{POS})$, el agregado es el mismo (*gap* de +0.209 [0.180, 0.238]), pero por reseña es peor, porque el error absoluto medio contra el oro sube de 0.075 con la clase a 0.107. Con esta variante el Banco Azul daría +0.27 en lugar de +0.26.
* Con $1 + 4\,p(\texttt{POS})$, la propuesta original, lo neutro cuenta como queja y el *gap* sube a +0.28 [0.23, 0.32].
* Con el factor α de la propuesta original, el *gap* solo se escala por (1 − α), y α no se puede estimar sin una calificación verdadera de 1 a 5.

La escala de clases tiene, además, un artefacto conocido. Del *gap* puntual del predictor sin corregir con el oro (+0.19), las reseñas discordantes aportan +0.23 y las concordantes restan 0.04, porque cada reseña de 4★ con texto positivo, el 6.6 % del corpus, cuenta como una estrella de diferencia aunque estrellas y texto digan lo mismo. La brecha neta ordinal no tiene ese artefacto, y por eso se publica al lado del *gap*.

## 3.2.9 Familias y tópicos

Las familias permiten medir proporciones de problemas, mientras que los tópicos automáticos cambian con la semilla. Las dos capas se calculan sobre las reseñas negativas de dos palabras o más, que son algo más de una de cada cuatro filas del corpus (figura 3.8).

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
*Fuente:* [reglas de elegibilidad](../../analytics/eda/eligibility_rules.md); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

Con la tercera versión de la taxonomía, en 1 500 extracciones ponderadas que representan unas 706 000 negativas estimadas (el conteo exacto con las reglas vigentes es de 703 353, figura 3.8), el 24.7 % [22.6, 26.8] menciona dos familias o más, una de cada diez no nombra ningún problema concreto, el 16.3 % lleva la marca de actualización y el 2.1 % la de seguridad ([informe del análisis exploratorio, sección 5.2.1](../../analytics/eda/eda_report.md)). En las 300 negativas que el autor codificó a ciegas, el conjunto completo de familias coincidió con el de Gemini en el 58.3 % [52.7, 64.0] de los casos, y el acuerdo por familia va de un κ de 0.55 en la falla general a 0.86 en la lentitud (figura 3.9). La coincidencia exacta es exigente porque basta una familia de más o de menos para fallar. Por familia, todas las que tienen casos suficientes alcanzan el κ de 0.60 que pedía la guía salvo la falla general (0.55), que es además la más frecuente, de modo que su prevalencia se mide con más error que la de las demás.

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
| Marca de actualización | 16.3 % [14.4, 18.2] | 17.7 % | 0.70 |
| Marca de seguridad | 2.1 % [1.4, 2.8] | 2.7 % | 0.56 |

*Cómo leerla:* la prevalencia es la fracción de negativas que menciona la familia (una reseña puede tener varias); la primera columna pondera las filas por su probabilidad de inclusión y la segunda cuenta cada texto único una vez. La guía pedía un κ de al menos 0.60; el de la marca de seguridad no es concluyente (de 6 a 8 casos en 300).
*Fuente:* [informe del análisis exploratorio, sección 5.2.1](../../analytics/eda/eda_report.md), [informe de escala, sección 8.3](../../analytics/scale/scale_report.md) e [informe de temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

La taxonomía llegó a su forma final a través de resultados negativos. En la primera versión, una familia que mezclaba diseño y actualizaciones no alcanzaba un acuerdo aceptable y la proporción de reseñas con varias familias se inflaba; en la segunda, la familia de usabilidad no pasó la regla de validación ([informe del análisis exploratorio, sección 5.2.1](../../analytics/eda/eda_report.md)). Gemini, además, no es reproducible reseña por reseña. Al repetir unas 40 000 negativas con el mismo *prompt* y el mismo modelo, el conjunto exacto de familias coincidió en dos de cada tres casos, mientras que la marca de actualización coincidió en casi todos y las proporciones agregadas no cambiaron ([informe de temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)). Las familias sirven, por lo tanto, para medir proporciones, y no permiten afirmar nada sobre una reseña aislada.

La figura 3.10 compara la estabilidad de las configuraciones del piloto de tópicos (sección 3.1.9).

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
*Fuente:* [informe de tópicos, sección 2.1](../../analytics/topics/topics_report.md#21-embeddings-minilm-sí-robertuito-base-no); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

Los tópicos dependen de la semilla. Entre las configuraciones de MiniLM que no colapsan, el ARI va de 0.40 a 0.975, y las pocas que parecen estables lo son porque agrupan casi todo en unos cuantos tópicos. La más estable de las que no colapsan termina colapsando en algunos puntos del barrido de longitud mínima, y RoBERTuito base colapsa siempre, porque no se entrenó para la similitud de oraciones ([informe de tópicos, sección 2.1](../../analytics/topics/topics_report.md#21-embeddings-minilm-sí-robertuito-base-no)). La configuración final, por cláusulas, con un tamaño mínimo de grupo de 100 y en los cinco bancos (97 tópicos), no se midió entre semillas. Con la misma semilla reproduce todas sus asignaciones, lo que demuestra reproducibilidad y deja sin medir la estabilidad ([informe de temas por día y versiones, sección 2.2](../../analytics/incidents/incidents_report.md)).

Los demás resultados van en la misma dirección. Ninguna unidad de análisis permite recuperar las reseñas con varios aspectos a partir de los tópicos, aunque trabajar por cláusulas sube la cobertura del 63 al 76 % ([informe de tópicos, sección 4.1](../../analytics/topics/topics_report.md#41-la-comparación-de-unidades-no-cambia-con-v21)). De 35 tópicos revisados a mano, 19 resultaron útiles para producto o para ingeniería, pero ninguno era un tema nuevo fuera de la taxonomía de familias, y cerca de un tercio del peso de los principales era ruido o retórica ([informe de tópicos, sección 4.7](../../analytics/topics/topics_report.md#47-revisión-del-autor-fase-4)). El corte de longitud mínima, que se esperaba de cinco o seis palabras, resultó de una sola, porque casi la mitad de las negativas de dos palabras ya nombra un problema concreto ([informe de tópicos, sección 4.3](../../analytics/topics/topics_report.md#43-topic_too_short-k--1-se-confirma-con-v21-y-los-5-bancos)). De cuatro hipótesis temporales declaradas de antemano, solo se confirmó la de la marca de actualización. La marca sube del 13.4 % en los primeros días tras una versión al 22.5 % en la segunda semana, y en los meses de incidente conocidos del Banco Azul llega al 61.1 % [49.6, 71.5], contra el 14.1 % del resto ([informe de tópicos, sección 4.4](../../analytics/topics/topics_report.md#44-h-t4-la-marca-u-sube-tras-cada-versión-y-en-los-incidentes-se-confirma)).

Con esa evidencia, el autor adoptó un diseño híbrido en el que las familias miden, la marca de actualización alerta y los tópicos quedan como capa de detalle curada, con identificadores congelados entre reajustes ([nota de decisión de tópicos](../../analytics/topics/topics_decision_note.md)).

## 3.2.10 Escala y costo

El sentimiento se puede operar con un costo recurrente despreciable; las familias sí tienen un costo por texto, porque las asigna Gemini.

En Cloud Run, con una vCPU y 2 GiB de memoria, RoBERTuito ajustado procesa 22.6 textos por segundo cuando los textos se ordenan por longitud antes de agruparlos en lotes, y unas cuatro veces menos sin ordenar. La misma ganancia aparece en todos los entornos (figura 3.11), así que ordenar es la decisión de ingeniería que más rinde. Cloud Run resultó unas 6.5 veces más lento que una computadora con Apple Silicon y un solo hilo. La cuantización int8 conserva la calidad, con un acuerdo del 99.75 % con el modelo original, y acelera en x86, pero en ARM es más lenta. La memoria pico fue de 1.2 a 1.4 GB, de modo que 1 GiB no alcanza ([informe de escala, sección 1](../../analytics/scale/scale_report.md)). A esa velocidad, predecir todo el histórico tomaría unas 17 horas de CPU, y el *delta* diario, de unos 500 textos, unos 25 segundos, un costo recurrente despreciable.

El histórico se predijo en la GPU T4 de Kaggle el 22 de octubre de 2026, sobre las 2 653 238 filas de la tabla de reseñas sanitizadas, con reseñas hasta el 20 de octubre. Esas filas se agruparon en 1 429 675 textos únicos. Son más que los 1 383 138 de la sección 3.2.1 porque aquí se agrupa por el texto sanitizado, sin la limpieza que usa el análisis exploratorio (minúsculas, sin URLs ni letras repetidas). Cada semilla tomó unos 6 minutos de GPU, más 27 minutos de preparación dedicados sobre todo a la tokenización. Las clases coincidieron prácticamente en todos los textos con las de la muestra de PPI, y el costo fue nulo ([informe de escala, sección 9](../../analytics/scale/scale_report.md)).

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
| Familias, negativas de la plata | 40 382 | 3.64 USD | ~0.09 USD |
| Familias, negativas de la muestra de PPI | 39 635 | 3.60 USD | 0.091 USD |
| Familias, histórico completo | 659 416 | **60.61 USD** | 0.092 USD |
| Sentimiento, histórico en la T4 (por semilla) | 1 429 675 | 346–357 s de GPU y 1 630 s de preparación | 0 USD |

*Cómo leerla:* en (a), más es más rápido, y ordenar por longitud es la palanca más grande en todos los entornos. En (b), las familias cuestan lo mismo por texto en las tres corridas.
*Fuente:* [informe de escala, secciones 1, 3 y 9](../../analytics/scale/scale_report.md), [informe de tópicos, sección 4.5](../../analytics/topics/topics_report.md#45-vía-b-a-escala-las-40-382-negativas-de-la-plata-codificadas) e [informe de temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

Las familias cuestan unos 0.091 USD por cada 1 000 textos, una tarifa que se mantuvo en las tres corridas. Con esa tarifa se había proyectado un histórico de unas 788 000 negativas por unos 72 USD, y la corrida real etiquetó 659 416 textos por 60.61 USD ([informe de temas por día y versiones, sección 2.1](../../analytics/incidents/incidents_report.md#21-familias-con-gemini)). Como referencia, la plata de sentimiento costó 3.37 USD, unos 0.048 USD por cada 1 000 textos ([informe de la plata](../../analytics/labeling/silver_v0_report.md)), y usar Gemini como clasificador de sentimiento, la alternativa descartada, habría costado también unos 72 USD por el histórico y unos 0.02 USD al día por el *delta* ([registro de decisión, sección 1](../../analytics/decision_record.md)).

Las series mensuales del histórico fijaron la línea base del monitoreo. El autor aprobó como plantilla **z ≥ 4** en las series de entrada y de `NEG` y **PSI ≥ 0.25** en la longitud. Con esos umbrales, cada serie habría alertado de 0 a 1.4 meses al año por banco, una frecuencia que una persona puede atender ([informe de escala, sección 2](../../analytics/scale/scale_report.md); [registro de decisión, sección 9](../../analytics/decision_record.md)). El Banco Azul cumple el requisito de entrada al monitor en abril de 2016, el Verde en septiembre de 2018, el Gris en octubre de 2018, el Rojo en abril de 2019 y el Morado en diciembre de 2021.

Para la calidad del modelo resultaron cuatro umbrales ([informe de escala, sección 8](../../analytics/scale/scale_report.md); [registro de decisión, sección 9](../../analytics/decision_record.md)):

* **κ trimestral humano.** Con 100 revisiones por trimestre, el ruido taparía una caída de 0.05, y por eso se eligieron 300. Con ese tamaño, un modelo que no ha cambiado tiene un κ por debajo de 0.894 solo en el 5 % de los trimestres, de donde sale el umbral de **0.89**.
* **Tasa de corrección de la cola.** La línea base es de 24.9 % y su límite superior al 99 % en cuatro semanas, de 27.9 %. El aviso quedó en el **28 %**.
* **Acuerdo con Gemini.** El mínimo mensual de la partición reciente fue de 95.3 %, y el aviso quedó en el **94 %**.
* **Familias de Gemini.** El límite inferior del acuerdo exacto con el autor fue de 52.7 %, y el piso quedó en el **53 %**.

Una medición fue negativa, la de la búsqueda semántica en BigQuery, que tarda de 4.7 a 8.9 segundos por consulta y solo cabe en la cuota gratuita si la tabla se particiona por mes ([informe de escala, sección 5.1](../../analytics/scale/scale_report.md#51-filtrar-antes-de-buscar-baja-lo-facturado-2026-10-22)).

## 3.2.11 Temas por día y la señal de incidentes (resultado no alcanzado)

La medición no alcanzó para detectar incidentes. Lo que se entrega es una comparación exploratoria de ventanas de la señal, con su límite, y dos vistas descriptivas (método en la sección 3.1.11).

En la prueba con series mensuales, las de tópicos detectaron los tres incidentes conocidos del Banco Azul con alrededor de un mes de cada diez en falsa alarma. Las de familias y marca de actualización también los detectaron, pero con el doble de falsas alarmas, y la marca sola detectó dos de tres con muy pocas. Las familias de diseño visual y de usabilidad avisaron en septiembre de 2025, un mes antes del rediseño, algo que el volumen de reseñas no hizo ([informe de tópicos, sección 4.6](../../analytics/topics/topics_report.md#46-series-y-señal-por-familia-y-tópicos-contra-familias-a-escala)). Con esos mismos incidentes, ponderar la prioridad por los votos de utilidad de las reseñas empeoró el orden, al punto de que julio de 2024 cayó al lugar 17 ([informe de calibración, sección 4](../../analytics/calibration/calibration_report.md#4-priorización-q4-decidido)). Aun así, tres incidentes de un solo banco no permiten fijar umbrales.

La figura 3.12 compara las ventanas con los 101 incidentes evaluables de la lista de medios.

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
*Fuente:* [informe de temas por día y versiones, sección 1.3](../../analytics/incidents/incidents_report.md#13-resultado-la-ventana-de-1-día-capta-más-incidentes); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

La ventana de un día capta más incidentes con cualquier presupuesto. Con el 10 % de días marcados detecta algo más de la mitad, contra menos de un tercio de la ventana semanal y una sexta parte del mes calendario. Los incidentes de la lista son, en su mayoría, caídas breves, y una ventana larga diluye un pico de un día entre muchos días normales. El *recall* varía mucho por banco, alto en el Banco Azul y el Banco Rojo y bajo en el Banco Gris y el Banco Morado (artefactos en el [apéndice B](../apendices/b_reproducibilidad.md)). La ventaja de la ventana diaria resiste la imprecisión de las fechas. Con una tolerancia de siete días sigue por encima de las demás, y en la mayoría de los incidentes con un pico claro cerca de la fecha reportada, el pico cae ese mismo día o el siguiente ([informe de temas por día y versiones, sección 1.4](../../analytics/incidents/incidents_report.md#14-sensibilidad-a-la-imprecisión-de-las-fechas)). La ventana larga, sin embargo, ve lo que la diaria no: una lentitud de las transferencias del Banco Morado en octubre de 2023 no se nota el día del reporte, pero es un pico muy claro en el mes ([informe de temas por día y versiones, sección 1.3](../../analytics/incidents/incidents_report.md#13-resultado-la-ventana-de-1-día-capta-más-incidentes)).

La comparación no valida un detector, por cuatro razones ([informe de temas por día y versiones, secciones 1.1 y 3](../../analytics/incidents/incidents_report.md#3-alcance-acotado-a-lo-descriptivo-decisión-del-autor-2026-10-22)):

* la lista no es exhaustiva (no incluye redes sociales), así que solo mide el *recall*;
* está sesgada hacia las caídas de uno o dos días que llegan a la prensa, y casi no tiene problemas sostenidos, que son los que favorecen a la ventana larga;
* las fechas son imprecisas, porque la del medio es la de publicación y la de la reseña, la de su última edición;
* con umbrales elegidos sobre la misma lista, cualquier *recall* estaría ajustado a la muestra.

Por esas razones, el 22 de octubre de 2026 el autor sacó la detección de incidentes del alcance del proyecto, y la comparación se conserva como resultado exploratorio ([registro de decisión, sección 3](../../analytics/decision_record.md)).

En la vista de temas por día, acceso y autenticación ocupa el primer lugar en casi la mitad de los días, y en una caída del Banco Azul el 12 de septiembre de 2021 la falla general reunió tres cuartas partes de las negativas del día, cuando su participación habitual era de menos de una cuarta parte ([informe de temas por día y versiones, sección 4](../../analytics/incidents/incidents_report.md)). En la vista por versión, la del rediseño del Banco Azul, publicada el 19 de octubre de 2025, reúne 13 475 reseñas, casi nueve de cada diez negativas, y en tres cuartas partes de las quejas el problema se atribuye a la actualización ([informe de temas por día y versiones, sección 5](../../analytics/incidents/incidents_report.md)). Las dos vistas coinciden con episodios conocidos, pero coincidir no es detectar.
