# 3.1 Metodología

Esta sección describe cómo se midió el sentimiento del texto por separado de las estrellas: los datos, las etiquetas, los modelos, los estimadores y las reglas de decisión. Las cifras que aparecen aquí describen el corpus y las muestras o fijan un procedimiento; las mediciones están en la sección 3.2. El diseño fue secuencial, así que algunas decisiones dependieron de una medición anterior. En esos casos se explica la decisión y se remite a su evidencia. Cada parámetro se documenta con su criterio y, cuando la alternativa razonable cambiaba las cifras, con un análisis de sensibilidad ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md)). Las ecuaciones (3.1) a (3.19) corresponden a la implementación que se lista en el [apéndice B](../apendices/b_reproducibilidad.md).

## 3.1.1 Diseño general

La principal restricción del diseño es que hay pocas etiquetas humanas (sección 1.2). El diseño pedía de 1 000 a 2 000 etiquetas humanas, y el oro final tiene 1 730 ([historia de los resultados, sección 1](../../analytics/README.md#1-problema-y-corpus)). Tres decisiones organizan la metodología alrededor de esa escasez.

La primera es separar el oro de la plata. El **oro** (*gold labels*) son etiquetas humanas, anotadas a ciegas con una guía escrita, y sirve solo para medir el acuerdo de Gemini, el ruido de las estrellas, el desempeño de cada modelo, la calibración y la corrección de las estimaciones poblacionales; nunca entrena. La **plata** (*silver labels*) son etiquetas de Gemini Flash, en Vertex AI, sobre una muestra casi sesenta veces mayor, y sirve para entrenar ([historia de los resultados, sección 3](../../analytics/README.md#3-etiquetado-guía-pilotos-oro-y-plata)). Si la misma fuente entrenara y midiera, el modelo se evaluaría contra sí mismo. La plata es barata y por eso puede ser grande; el oro es caro y por eso se diseñó para que cada etiqueta rinda, con muestreo estratificado, particiones fijas y un bloque dirigido a los casos difíciles. El diseño combina la destilación (sección 2.4) con una referencia independiente: un modelo grande etiqueta, uno pequeño aprende y el oro dice cuánto coincide cada uno con una persona.

La segunda es estratificar por banco y periodo. El corpus no es estable en el tiempo (sección 3.2.1), y los bancos difieren en volumen por un factor de seis (tabla 1.1), de modo que una muestra aleatoria simple quedaría dominada por los años recientes y los bancos grandes. Por eso las muestras probabilísticas se estratificaron por banco × periodo (y, según la muestra, por grupo de estrellas), se registró la probabilidad de inclusión $\pi_i$ de cada fila y las cifras poblacionales se ponderan por $1/\pi_i$. En la plata y en la segunda ronda del oro la asignación es igual por banco, para que el banco pequeño tenga casos suficientes, y proporcional a la raíz cuadrada del estrato dentro de cada banco. Toda media poblacional del reporte es un estimador de Hájek, que divide entre la suma de los pesos y no entre el tamaño de la población:

$$
\hat{\mu}(y) = \frac{\sum_{i \in S} w_i \, y_i}{\sum_{i \in S} w_i}
\tag{3.1}
$$

Aquí $S$ es la muestra, de $n$ filas; $y_i$ es el valor de la fila $i$ (por ejemplo, 1 si su texto es negativo, `NEG`, y 0 si no), y $w_i = 1/\pi_i$ su peso. La varianza se aproxima por linealización:

$$
\widehat{V}\big(\hat{\mu}(y)\big) = \frac{\sum_{i \in S} w_i^2 \, \big(y_i - \hat{\mu}(y)\big)^2}{\left(\sum_{i \in S} w_i\right)^2}
\tag{3.2}
$$

El efecto de diseño de Kish mide cuánto crece la varianza por la desigualdad de los pesos:

$$
\mathrm{deff} = \frac{n \sum_{i \in S} w_i^2}{\left(\sum_{i \in S} w_i\right)^2}
\tag{3.3}
$$

La muestra informa como una aleatoria simple de $n/\mathrm{deff}$ filas, su tamaño efectivo. El oro reúne dos rondas con diseños distintos, y en él el peso de cada ítem es $1/\pi_i$ multiplicado por la fracción del tamaño efectivo total que aporta su ronda, para que cada una pese según su información.

La tercera es evaluar una sola vez el *test*. Una parte del oro se reservó antes de entrenar cualquier modelo y se evaluó una sola vez, al final, con una regla de decisión aprobada antes de mirarla (sección 3.1.6). Modelos, variantes, hiperparámetros, temperatura y umbral de revisión se eligieron con la otra parte, el *dev*. Un conjunto que se mira muchas veces deja de ser independiente de las decisiones que se toman con él, y con unas 600 etiquetas no había margen para gastarlo en más de una comparación.

**Diagrama 3.1.** Flujo de la experimentación.

```mermaid
flowchart TD
    A["Corpus sanitizado<br/>2 649 047 reseñas, 5 bancos"] --> B["Análisis exploratorio"]
    B --> C["Reglas de elegibilidad por tarea"]
    C --> D["Plata: Gemini etiqueta<br/>99 926 filas estratificadas"]
    C --> E["Oro: anotación humana a ciegas<br/>1 730 ítems"]
    E --> E1["Dev aleatorio y dev dirigido"]
    E --> E2["Test reservado"]
    D --> F["Escalera de modelos<br/>de las estrellas a Gemini"]
    F --> G["Selección en el dev<br/>bootstrap pareado"]
    E1 --> G
    G --> H["Calibración y curva<br/>de cobertura y riesgo"]
    E1 --> H
    H --> I["Evaluación única en el test<br/>regla fijada antes de mirar"]
    E2 --> I
    I --> J["Modelo elegido"]
    J --> K["PPI: gap en estrellas<br/>por banco y periodo"]
    E1 --> K
    J --> L["Familias de aspectos<br/>y tópicos de las negativas"]
    J --> M["Escala, deriva<br/>y umbrales del modelo"]
```

*Cómo leerlo:* el oro entra en la selección, la calibración y el PPI (el *dev*) y en la decisión final (el *test*), nunca en el entrenamiento; la plata solo entrena.

## 3.1.2 Corpus

El corpus es la tabla de reseñas sanitizadas de BigQuery (el TDS) que construyó el sistema del capítulo 4: **2 649 047 reseñas** de las apps de cinco bancos en Google Play, en español y de la tienda de México, publicadas de abril de 2011 a octubre de 2026 ([historia de los resultados, sección 1](../../analytics/README.md#1-problema-y-corpus)). Todo el análisis se hizo sobre una copia fija del 16 de octubre de 2026. Cada banco se recorrió hasta agotar el cursor de la tienda; los conteos difieren de las cifras de la tienda entre −0.7 % y +0.4 %, salvo en el Banco Morado (+19.4 %, cuya cifra pública no es un tope), aunque no hay una prueba independiente de exhaustividad ([Data Card, sección 3](../../governance/data_card.md)).

Cada reseña incluye su texto sanitizado, una versión limpia del texto, las estrellas, los votos de utilidad, la versión de la app, la fecha y un hash con sal del usuario. La respuesta del banco se excluyó desde la ingesta porque no es el foco y a menudo citaba el nombre de usuario ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)). El texto limpio solo define las reglas de longitud; el que leen los modelos, Gemini y el anotador es el sanitizado, con mayúsculas y signos.

La **sanitización** sustituye por marcadores, con expresiones regulares, los correos, teléfonos, tarjetas, cuentas CLABE y de otro tipo, RFC y CURP. No detecta nombres de personas. Para medir ese riesgo, la guía de anotación marca si el texto contiene un nombre propio, y la marca se contó en las 1 000 reseñas del bloque aleatorio de la segunda ronda del oro (sección 3.2.1). Gemini corre dentro de GCP; entrenar en Kaggle sacó el texto sanitizado de GCP y se aceptó como riesgo en la [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md).

Tres límites se heredan. La **fecha** es la de la última edición, no la de creación, con unas 24 horas de retraso ([Data Card, sección 3](../../governance/data_card.md)). La **versión de la app** es desconocida en el 8.8 % de las filas ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)). Y las reseñas están **autoseleccionadas**, así que no representan a la clientela ni equivalen a una encuesta de satisfacción.

## 3.1.3 Análisis exploratorio

El análisis exploratorio se hizo para resolver cinco decisiones del diseño ([EDA](../../analytics/eda/eda_report.md); [patrones temporales](../../analytics/eda/eda_temporal_report.md)). La evidencia de cada una está en la sección 3.2.1.

* **Longitud del texto.** Se comparó el promedio de estrellas por número de palabras para decidir si se mantenía la restricción del análisis preliminar, que solo admitía textos de 2 a 60 palabras. La restricción se abandonó. Las métricas se desglosan por longitud ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 2) y las reseñas de una palabra se tratan con un léxico (sección 3.1.4).
* **Textos repetidos.** Se contaron los textos únicos después de una limpieza (minúsculas, sin URLs, menciones ni letras repetidas). La inferencia corre una vez por texto único y se propaga a sus filas, y el entrenamiento usa un ejemplo por texto, porque los duplicados no agregan información de etiqueta ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 3).
* **Idioma.** Se probó un detector automático y se revisó una muestra de las filas que marcó como inglés o portugués. No se aplicó un filtro de idioma, y el español no estándar pesó en la elección de un encoder preentrenado con tuits.
* **Tiempo.** Se examinó la serie mensual y se contrastaron tres hipótesis planteadas de antemano: ciclos por trimestre, por *sprint* y por quincena. Las muestras no llevan esos estratos.
* **Longitud en tokens.** Se midió el truncamiento con los dos tokenizadores candidatos, y se entrenó con un tope de 128 tokens.

## 3.1.4 Reglas de elegibilidad

Antes de predecir, cada fila pasa por reglas deterministas que dicen, por tarea, si entra al modelo, si la resuelve el léxico o si se excluye. Se aplican en orden, sin modelos ni azar, y gana la primera que coincide. La fila excluida no se borra; queda como no predicha, con el motivo, y se reporta por banco × periodo × motivo, para que un sesgo de exclusión entre bancos sea visible ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md)).

**Tabla 3.1.** Reglas de elegibilidad por tarea, en orden de aplicación.

| Tarea | Orden | Criterio | Tratamiento |
| :--- | :---: | :--- | :--- |
| Sentimiento | 1 | Texto sin palabras | Se excluye |
| Sentimiento | 2 | Sin letras ni dígitos tras quitar emojis y marcadores | Se excluye |
| Sentimiento | 3 | Banco Morado antes del 1 de enero de 2020 | Se excluye |
| Sentimiento | 4 | Una palabra que el léxico no cubre | Se excluye |
| Sentimiento | — | Una palabra cubierta por el léxico | La clasifica el léxico |
| Sentimiento | — | El resto | La clasifica el modelo |
| Familias y tópicos | 1 | Sin sentimiento | Se excluye |
| Familias y tópicos | 2 | Sentimiento predicho distinto de `NEG` | Se excluye |
| Familias y tópicos | 3 | Negativa de una palabra | Se excluye |
| Familias y tópicos | — | Negativa de dos palabras o más | Elegible |

*Nota:* las palabras son tokens separados por espacios del texto limpio. Los conteos de cada regla están en la tabla 3.4.
*Fuente:* [reglas de elegibilidad](../../analytics/eda/eligibility_rules.md).

Estas reglas están vigentes desde el 22 de octubre de 2026. Las muestras de los experimentos (la plata, el oro y la muestra de PPI) se tomaron antes, con una versión previa que no tenía la cuarta regla del sentimiento. Por eso sus marcos de muestreo son algo mayores que la población elegible vigente (sección 3.2.1).

La tercera regla aísla el arranque de la app del Banco Morado, cuando recibía muy pocas reseñas. Se eligió el corte mínimo que aísla ese tramo y se comparó con otro, el primer mes con 100 reseñas o más. Los demás bancos no tienen corte ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md#tarea-tnss)).

Las reseñas de una palabra fueron la decisión más delicada, porque excluirlas todas sesga el promedio de estrellas de cada banco (sección 3.2.1). Por eso se construyó un **léxico determinista** a partir de las formas de una palabra de la plata, sin reseñas del oro. Cada forma normalizada entra si tiene al menos tres filas de soporte y una pureza de 0.9 o más, y recibe la etiqueta mayoritaria de Gemini. El léxico se evaluó con su cobertura, con el sesgo que deja excluir solo lo que no cubre y con su acierto contra el *dev* aleatorio ([EDA, sección 5.3](../../analytics/eda/eda_report.md#53-léxico-determinista-para-reseñas-de-una-palabra)). Tiene dos límites, porque sus etiquetas son de Gemini y las formas nuevas quedan sin cubrir hasta que se rehace.

Para familias y tópicos se usa el sentimiento predicho, nunca las estrellas. El plan suponía excluir las negativas de cinco o seis palabras o menos, por creer que no dicen nada concreto. Ese supuesto se contrastó con la proporción de negativas de cada longitud que nombran un problema concreto, y solo se excluyen las de una palabra (sección 3.2.9). Fuera de estos casos extremos no hay filtro de longitud en ninguna tarea, porque la longitud se asocia con las estrellas (sección 3.2.1) y filtrar por ella sería decidir de antemano qué tan positivo saldrá el agregado.

## 3.1.5 Etiquetado

### La guía y la regla de la queja concreta

La guía define qué se etiqueta: **el sentimiento que expresa el texto sobre la experiencia con la app o el banco**, no la calificación ([guía de anotación](../../analytics/labeling/annotation_guideline.md)). Hay tres clases (`NEG`, `NEU`, `POS`) y una marca `NO_EVALUABLE` para el texto ininteligible o ajeno a la app; cada ítem marca además si menciona una falla, si la decisión fue difícil y si contiene el nombre de una persona. Las estrellas no se muestran al anotador, porque son la etiqueta que se quiere contrastar.

Las reglas se aplican en orden, y la que más pesa es la **regla de la queja concreta**. Toda falla o queja concreta hace `NEG` a la reseña, aunque venga con elogios y aunque sea menor u ocasional (ejemplo sintético: "muy buena app, pero a veces no carga el saldo" es `NEG`). Cuentan los errores, los cobros indebidos, la lentitud ocasional, la mala atención, los cambios de diseño que empeoran el uso y las decisiones del banco que no se explican. Las sugerencias sin falla se deciden por el tono general; lo favorable sin queja es `POS`; las descripciones, preguntas y valoraciones intermedias sin queja son `NEU`; el sarcasmo se etiqueta por lo que quiere decir, y en la duda gana lo que leería un responsable de producto.

La regla no es la lectura más natural de una reseña, y este reporte la declara como amenaza a la validez (sección 3.3.7). Se adoptó por el propósito, que es encontrar las quejas que esconden las calificaciones altas y que una lectura de tono general diluiría, y por la lectura que prefirió el anotador en la calibración inicial, en los textos donde dos versiones del *prompt* discrepaban (sección 3.2.3). La guía tuvo cinco versiones; cada cambio tiene su motivo registrado y cada etiqueta guarda su versión.

### El piloto de Gemini

Un piloto con 500 textos únicos, estratificado por banco × estrellas pero no probabilístico, midió costo y comportamiento antes de etiquetar a escala ([piloto de Gemini](../../analytics/labeling/labeling_pilot_v0.md)). Se eligió Gemini 3.6 Flash con temperatura 0 y razonamiento mínimo, el modelo más reciente que no gasta tokens de razonamiento. El piloto midió cuánto ahorra pedir una salida compacta, cuántas etiquetas cambian entre corridas y si la marca de duda de Gemini sirve como señal de incertidumbre (sección 3.2.3).

### El anclaje y la anotación a ciegas

La primera ronda del oro midió cuánto influye ver la propuesta del modelo. Las 400 reseñas aleatorias (80 por banco) se partieron a la mitad dentro de cada estrato; 201 se anotaron a ciegas y 199 viendo la etiqueta de Gemini, de modo que una diferencia de acuerdo entre las mitades no se explica por los textos. El resultado (sección 3.2.3) determinó el resto del etiquetado ([informe del oro de la primera ronda, sección 1.4](../../analytics/labeling/gold_v0_report.md)).

Las etiquetas asistidas no sirven, entonces, para evaluar a Gemini ni a un modelo entrenado con su plata, porque miden al modelo contra sí mismo. **Desde ahí todo el oro se anota a ciegas**, incluido el bloque dirigido, y la regla pasó a la operación. La muestra con la que el portal mide al modelo, y todo caso que pueda volver al oro, se revisa sin ver la predicción (capítulo 4). Las 430 reseñas de la primera ronda se volvieron a anotar a ciegas con la guía vigente, en otro orden y unas 14 horas después ([re-anotación a ciegas](../../analytics/labeling/gold_v0_r2_report.md)). Como el efecto no desaparece del todo al re-anotar (sección 3.2.3), los 199 antes asistidos fueron al *dev* y los 201 que nunca vieron una propuesta, al *test*. Sobre esa re-anotación se compararon cuatro versiones del *prompt*, y se eligió la tercera por su acuerdo puntual, su estabilidad entre corridas y su costo (sección 3.2.3).

### La plata

Con la tercera versión del *prompt*, Gemini etiquetó **99 926 filas (70 284 textos únicos)** ([informe de la plata](../../analytics/labeling/silver_v0_report.md)). La muestra toma 20 000 filas por banco, repartidas en proporción a la raíz cuadrada de cada estrato de banco × periodo × estrellas. Las reseñas desde el 1 de abril de 2026 forman una partición reciente, reservada para medir la deriva. Para que ningún texto pasara de una parte a la otra, se excluyeron las 3 707 filas recientes cuyo texto ya había aparecido antes del corte, de modo que 90 883 quedaron para entrenar y 5 336 en la partición reciente. Del entrenamiento se quitaron, además, todas las reseñas de cualquier cola del oro y las etiquetas no evaluables, y quedaron 90 058 filas con 63 415 textos únicos ([competencia de modelos](../../analytics/sentiment/sentiment_models_v0_report.md)). Los modelos clásicos entrenan con esos 63 415 textos; los encoders reservan 3 128 (el 5 %) para elegir la época y se ajustan con los **60 287** restantes ([informe del oro de la segunda ronda, sección 6](../../analytics/labeling/gold_v1_report.md)).

### La segunda ronda del oro

El *dev* de la primera ronda no separaba a los buenos modelos, porque tenía 199 ítems, apenas 7 neutros y un intervalo de κ de ±0.06 ([diseño de la segunda ronda](../../analytics/labeling/gold_v1_design.md)). La segunda ronda agregó dos bloques. El **aleatorio estratificado**, de 1 000 ítems, se extrajo en 57 estratos de banco × periodo × grupo de estrellas (1–2, 3–4 y 5), con un mínimo de dos ítems por estrato, de un marco de 2 625 143 filas: las elegibles con la versión previa de las reglas (sección 3.1.4), menos las reseñas del oro de la primera ronda y las 3 707 filas recientes de la plata que repetían un texto anterior al corte. Sobremuestrea las reseñas de 3 y 4 estrellas, donde se concentran el ruido y los neutros (son el 24 % de la muestra y cerca del 15 % de la población), a cambio de un efecto de diseño de Kish de 1.4 según la ecuación (3.3). Por los pesos desiguales, los 1 000 ítems informan como una muestra aleatoria simple de unos 700. Una fracción fija de cada estrato va al *dev* (600 ítems) y el resto al *test* (400). Gemini etiquetó este bloque al armar la cola, de modo que su predicción quedó fijada antes de la etiqueta humana. El **dirigido**, de 300 ítems, busca los casos difíciles: los neutros según Gemini o según el clasificador clásico, las reseñas de cinco estrellas con texto negativo según Gemini, las de 3 y 4 estrellas en días pico, los desacuerdos entre Gemini y el clasificador clásico y los textos con el menor margen entre clases. Como su selección depende de los modelos, solo entra al *dev* y nunca a las cifras poblacionales.

El tamaño se eligió entre tres opciones por dos objetivos, al menos 30 neutros en el *dev* y un intervalo de κ de ±0.03 a ±0.04. La opción elegida daba intervalos de ±0.034 en el *dev* y de ±0.037 en el *test* con unas dos horas de anotación; la mayor costaba 25 minutos más para ganar apenas 0.005 de intervalo. La cola mezcló los bloques al azar, sin mostrar a cuál pertenecía cada ítem, y repitió el 5 % del bloque aleatorio (50 ítems) para medir la consistencia del anotador consigo mismo.

**Tabla 3.2.** Particiones del oro.

| Partición | Ítems | Evaluables | Origen | Uso |
| :--- | ---: | ---: | :--- | :--- |
| *Dev* aleatorio | 799 | 794 | 199 de la primera ronda (antes asistidos, re-anotados a ciegas) y 600 de la segunda | Comparar modelos, calibrar, fijar el umbral de revisión, corregir el PPI |
| *Dev* dirigido | 300 | 297 | Segunda ronda | Casos difíciles y neutros; nunca cifras poblacionales |
| *Test* | 601 | 594 | 201 de la primera ronda (siempre a ciegas) y 400 de la segunda | Una sola evaluación, con la regla fijada antes de mirar |
| Calibración | 30 | — | Primera ronda | Ajuste de la guía; no entra a métricas |
| **Total** | **1 730** | | | |

*Nota:* no evaluables son los ítems marcados `NO_EVALUABLE`. El autor anotó todo el oro; un segundo anotador, 100 ítems del bloque aleatorio.
*Fuente:* [historia de los resultados, sección 3](../../analytics/README.md#3-etiquetado-guía-pilotos-oro-y-plata); evaluables del *test* en [competencia de modelos, sección 15](../../analytics/sentiment/sentiment_models_v0_report.md).

### El segundo anotador

Un oro de un anotador mide el criterio de una persona. Para saber cuánto comparte otra, una persona independiente anotó 100 ítems del bloque aleatorio (68 del *dev* y 32 del *test*), proporcionales por estrato, a ciegas, con la misma guía y la misma aplicación ([informe del oro de la segunda ronda, sección 7](../../analytics/labeling/gold_v1_report.md)). Su acuerdo es la vara de las comparaciones, porque una diferencia entre modelos menor que el desacuerdo entre dos personas no es una diferencia que el oro pueda defender (sección 3.2.3).

## 3.1.6 Modelos candidatos y protocolo

### La escalera

Los candidatos se ordenaron en una escalera de costo creciente, y cada peldaño se comparó con el mejor anterior ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md)). La escalera responde dos preguntas: si hace falta ajustar un modelo o basta uno público, y si el ruido de las estrellas se resuelve mejor aprendiendo de ellas con métodos robustos o cambiando la fuente de las etiquetas.

**Tabla 3.3.** Modelos candidatos, de lo barato a lo caro.

| Candidato | Aprende de | Por qué está en la escalera |
| :--- | :--- | :--- |
| Las estrellas como clasificador (1–2 `NEG`, 3 `NEU`, 4–5 `POS`) | Regla fija | Referencia trivial: mide el ruido de la etiqueta que acompaña a cada reseña |
| Léxico de polaridad de TextBlob | Nada (léxico en inglés) | Continuidad con el análisis preliminar |
| RoBERTuito y BETO de *pysentimiento*, sin ajuste ([Pérez et al., 2024](../05_referencias.md#perez2024pysentimiento)) | Tuits de otro dominio | ¿Basta un modelo público? |
| TF-IDF con regresión logística entrenado con la plata | Plata | Referencia barata; los clásicos compiten con pocos datos ([Molla et al., 2026](../05_referencias.md#molla2026)) |
| TF-IDF con regresión logística entrenado con las estrellas | Estrellas | Aprende el ruido: aísla el efecto de la etiqueta |
| Corrección *forward* con matriz de transición ([Patrini et al., 2017](../05_referencias.md#patrini2017)) | Estrellas y una matriz de 3 × 5 estimada con la plata | Corrige la pérdida con P(estrellas \| sentimiento) |
| *Confident learning* ([Northcutt et al., 2021](../05_referencias.md#northcutt2021)) | Estrellas, sin los pares marcados como ruidosos | Filtra lo sospechoso y reentrena |
| RoBERTuito ajustado con la plata ([Pérez et al., 2022](../05_referencias.md#perez2022robertuito)) | Plata | Destilación con un encoder preentrenado con tuits |
| BETO ajustado con la plata ([Cañete et al., 2020](../05_referencias.md#canete2020)) | Plata | El mismo ajuste con un encoder de español general |
| RoBERTuito con la plata y *label smoothing*, ε = 0.1 y 0.2 ([Müller et al., 2019](../05_referencias.md#muller2019)) | Plata suavizada | La robustez al ruido más barata |
| Delora sobre RoBERTuito ([Yuan et al., 2025](../05_referencias.md#yuan2025delora)) | Estrellas, con un detector de muestras limpias de dos LoRA ([Hu et al., 2022](../05_referencias.md#hu2022lora)) | El método robusto al ruido que motivó el proyecto |
| Gemini como clasificador directo | Ninguna (la guía en el *prompt*) | Techo externo: el maestro de la plata, con costo por texto ([Gilardi et al., 2023](../05_referencias.md#gilardi2023)) |

*Nota:* los tres modelos entrenados con estrellas sobre TF-IDF usan la representación y los hiperparámetros del entrenado con la plata, así que su diferencia mide la etiqueta y no el modelo. La matriz de la corrección *forward* son 15 números agregados.
*Fuente:* [protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md); [competencia de modelos, secciones 9 a 14](../../analytics/sentiment/sentiment_models_v0_report.md).

El orden también fue de gasto. La primera fase corrió sin costo en un portátil con Apple Silicon y 8 GB; la segunda ajustó encoders en una GPU T4 de Kaggle, porque la memoria del portátil no dejaba margen para varias semillas. Delora, el candidato más caro y menos validado (el artículo solo lo prueba con un modelo generativo de 8 000 millones de parámetros), se acotó en tiempo desde el inicio ([competencia de modelos, sección 11](../../analytics/sentiment/sentiment_models_v0_report.md)). El *test* nunca se subió a Kaggle.

RoBERTuito parte del *checkpoint* de sentimiento de *pysentimiento*, preentrenado con tuits en español, y se ajustan todos sus pesos. Hereda de él una licencia que solo permite la investigación y el uso no comercial, un límite declarado en la [Model Card](../../governance/model_card.md).

Los encoders ajustados comparten una receta: un ejemplo por texto único, el texto sanitizado como entrada, 128 tokens, dos épocas con tasa de aprendizaje 2e−5, lote de 32 y la mejor época elegida con un 5 % de la plata, y cada configuración con tres semillas. Lo que no tiene un valor obvio se eligió sin mirar el oro. El ε del *label smoothing* salió de la validación en la plata, y la configuración del detector de Delora, de su F1 contra la plata fuera de muestra. Tres variantes, el texto limpio en lugar del sanitizado, la ponderación por filas o por diseño y un sesgo aditivo hacia la clase neutra, elegido con la partición reciente de la plata, se adoptarían solo si su diferencia pareada excluía el cero (sección 3.2.5; [competencia de modelos, sección 2](../../analytics/sentiment/sentiment_models_v0_report.md)).

### La adaptación de Delora

Delora ([Yuan et al., 2025](../05_referencias.md#yuan2025delora)) separa las muestras limpias de las ruidosas con dos adaptadores LoRA ([Hu et al., 2022](../05_referencias.md#hu2022lora)) sobre el mismo modelo y después entrena el clasificador. Aquí la etiqueta ruidosa son las estrellas y la pseudo-etiqueta del detector, la plata. El método se adaptó a RoBERTuito, que tiene unos 110 millones de parámetros, contra los 8 000 millones del modelo del artículo. Se probaron dos variantes del clasificador. Una entrena solo con las reseñas que el detector marcó como limpias; la otra agrega las ruidosas, re-etiquetadas con la plata, con una entropía cruzada invertida (RCE).

Al implementarlo se encontraron errores en dos ecuaciones del artículo, que se corrigieron con el criterio que el propio artículo enuncia ([competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md#errores-del-paper-en-las-eq-5-y-6)):

* En la ecuación 5 del artículo, la probabilidad de muestra limpia se escribe $\sigma(\mathrm{CE}_c - \mathrm{CE}_n)$, que da más probabilidad de limpia cuanto peor ajusta el adaptador limpio, en contra de la ecuación 3 y del texto del artículo. Se implementó $\sigma(\mathrm{CE}_n - \mathrm{CE}_c)$.
* La pérdida del detector, en la ecuación 6 del artículo, arrastra ese signo, aplica una verosimilitud multiclase a una probabilidad escalar y no dice que el segundo término usa la etiqueta volteada; así escrita, es degenerada. Se implementó una entropía cruzada binaria entre los pares observados y los pares con la etiqueta volteada al azar.

### Las métricas

Todas las métricas salen del mismo código, en tres clases, sin ponderar y ponderadas por $1/\pi_i$ ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 5). La principal es el **κ de Cohen** ([Cohen, 1960](../05_referencias.md#cohen1960)), el acuerdo con el oro corregido por el azar. Se prefirió al macro-F1 porque, con 30 neutros en el *dev* aleatorio, el F1 de `NEU`, y con él el macro-F1, varía mucho entre muestras. La secundaria que más pesa es el ***recall* de `NEG`**, con su precisión, porque la clase que importa es la negativa y un modelo que gane en κ perdiendo quejas no sirve al propósito. Se reportan además el F1 por clase, la exactitud donde las estrellas difieren del oro, el desglose por longitud y por texto visto o no visto, y el ECE (sección 3.1.7). Un límite se declara de antemano: un alumno de la plata no puede medirse por encima del acuerdo de Gemini con el oro, porque aprende a reproducirlo, errores incluidos.

### El *bootstrap* pareado y las reglas de decisión

Los intervalos de confianza del 95 % (IC 95 %) salen de un ***bootstrap* estratificado** por estrato, con 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)). Las comparaciones son **pareadas**: cada réplica remuestrea los mismos ítems para los dos modelos, de modo que la variabilidad común se cancela. Una diferencia es significativa si su intervalo excluye el cero.

Las reglas de decisión siguen esa lógica. En el *dev*, un modelo más caro reemplaza a uno más barato solo si su diferencia pareada en κ o macro-F1 excluye el cero, o si iguala y el costo lo permite ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 8); cuando el oro no puede separarlos, gana el más barato. Para el *test*, la regla de los dos finalistas, RoBERTuito ajustado con la plata y Gemini como clasificador directo, la aprobó el autor el 22 de octubre de 2026, antes de mirarlo ([registro de decisión, sección 1](../../analytics/decision_record.md)), y elige así:

* **RoBERTuito** si el intervalo de Gemini − RoBERTuito en κ incluye el cero, o si Gemini gana solo en `NEU` sin diferencia significativa en `NEG`;
* **Gemini** solo si la diferencia en κ es significativa **y** RoBERTuito pierde en *recall* o en precisión de `NEG`;
* si no hay un ganador claro, decide el autor con los números.

La regla pone **la carga de la prueba en el modelo caro**, y la asimetría es deliberada. Gemini implica un gasto por el histórico y por cada texto nuevo, la dependencia permanente de un servicio externo y la ausencia de probabilidades calibrables, que son la base de la revisión humana; RoBERTuito implica una licencia no comercial y un modelo que mantener. Para preferir al caro, la razón tenía que ser fuerte, ganar en el acuerdo global y en la clase que importa. El protocolo fijó también que el *test* se predice con las tres semillas y su temperatura, que Gemini usa las etiquetas ya guardadas sin rellenar faltantes y que solo se guardan agregados. Tras esa evaluación, el *test* quedó consumido.

La diferencia de desempeño entre bancos no se planeó con el oro, que al fijar el protocolo tenía unas 40 reseñas por banco en el *dev*; se midió en la partición reciente de la plata contra Gemini, y hereda su sesgo.

## 3.1.7 Calibración y revisión humana

La revisión humana (HITL) se diseñó como **clasificación selectiva**, en la que el modelo acepta las predicciones en las que confía y envía a una persona las demás ([Chow, 1970](../05_referencias.md#chow1970); [Geifman y El-Yaniv, 2017](../05_referencias.md#geifman2017)). Para que la regla sea defendible, la confianza tiene que significar lo que dice.

Los encoders ajustados suelen estar sobreconfiados ([Guo et al., 2017](../05_referencias.md#guo2017)), así que el primer paso fue calibrarlos con ***temperature scaling***, que divide los *logits* entre una temperatura $T$, un parámetro por modelo y semilla. Como de cada modelo solo se guardaron las probabilidades, el *logit* de la clase $k$ se toma como $v_k = \log p_k$; dividirlo entre $T$ equivale a escalar los *logits* originales, porque el *softmax* no cambia si se suma la misma constante a todas las clases. Las probabilidades calibradas son:

$$
\hat{p}_k(x; T) = \frac{\exp\big(v_k(x)/T\big)}{\sum_{j} \exp\big(v_j(x)/T\big)}
\tag{3.4}
$$

$T$ se ajusta minimizando la pérdida logarítmica ponderada en el *dev* aleatorio:

$$
\hat{T} = \underset{T > 0}{\arg\min} \left( - \frac{\sum_{i \in D} w_i \log \hat{p}_{y_i}(x_i; T)}{\sum_{i \in D} w_i} \right)
\tag{3.5}
$$

En estas ecuaciones, $k$ y $j$ recorren las tres clases, $D$ es el *dev* aleatorio, $y_i$ la clase del oro y $w_i$ el peso de la ecuación (3.1). La calibración se mide con el ECE ([Naeini et al., 2015](../05_referencias.md#naeini2015)):

$$
\mathrm{ECE} = \sum_{b=1}^{10} \frac{W_b}{W} \, \big| \bar{a}_b - \bar{c}_b \big|
\tag{3.6}
$$

La confianza de cada ítem es $c_i = \max_k \hat{p}_k(x_i)$. El intervalo $b$ reúne los ítems con $c_i$ en $\big((b-1)/10,\, b/10\big]$; $W_b$ es la suma de sus pesos y $W$ la de todos, $\bar{a}_b$ es su exactitud ponderada y $\bar{c}_b$ su confianza media ponderada. Con $w_i = 1$ se obtiene el ECE por casos y con $w_i = 1/\pi_i$, el poblacional. $T$ no cambia la clase predicha, así que no altera el κ. Se comparó con una variante restringida del *vector scaling* de Guo et al., que conserva una sola temperatura y le agrega un sesgo por clase, en lugar del factor y el sesgo por clase del original ([diseño de calibración](../../analytics/calibration/calibration_design.md)). Como ese *dev* ya había servido para elegir modelos, el ECE calibrado se mide fuera de partición, con validación cruzada de cinco particiones, y la $T$ final se ajusta con todo el *dev*. La transferencia se comprobó en el *dev* dirigido y en la partición reciente de la plata.

La regla de revisión se describe con la curva de cobertura y riesgo. Sea $c_i$ la confianza de la predicción $\hat{y}_i$ y $e_i = \mathbf{1}[\hat{y}_i \neq y_i]$ su error. Si se aceptan sin revisión las predicciones con confianza de al menos $\tau$, la cobertura (*coverage*) $\phi$ es la proporción ponderada que se acepta:

$$
\phi(\tau) = \frac{\sum_{i} w_i \, \mathbf{1}[c_i \ge \tau]}{\sum_{i} w_i}
\tag{3.7}
$$

El riesgo $R$ es el error ponderado entre lo aceptado:

$$
R(\tau) = \frac{\sum_{i} w_i \, e_i \, \mathbf{1}[c_i \ge \tau]}{\sum_{i} w_i \, \mathbf{1}[c_i \ge \tau]}
\tag{3.8}
$$

El área bajo la curva de cobertura y riesgo (AURC) resume el riesgo en todas las coberturas, de 0 a 1:

$$
\mathrm{AURC} = \int_0^1 R \; d\phi
\tag{3.9}
$$

La AURC se calcula como una suma sobre los ítems ordenados de mayor a menor confianza, y es menor cuanto mejor ordena la señal. Se compararon tres señales de confianza, la probabilidad máxima calibrada, uno menos la entropía normalizada, $1 - H(\hat{p})/\log 3$, y el margen entre las dos primeras clases, y también una semilla contra el ensamble de tres. Los puntos de operación de la curva se compararon en el *dev* aleatorio, con las probabilidades calibradas fuera de partición para no medir el riesgo con la muestra que ajustó $T$, para coberturas del 100 % al 80 % y con *bootstrap* de 1 000 réplicas ([informe de calibración, sección 2](../../analytics/calibration/calibration_report.md)). El volumen de revisión se calculó con el ritmo reciente de 3 493 textos únicos por semana.

El umbral, en cambio, no es una propiedad del modelo sino una decisión sobre cuánto riesgo se acepta a cambio de cuánto trabajo humano. Por eso se guarda como parámetro de una política versionada que el equipo de operación puede cambiar. El autor elige la cobertura objetivo con la curva, el umbral es el mayor $\tau$ cuya cobertura $\phi(\tau)$ la alcanza, y el portal muestra el costo de cada opción ([diseño de calibración, sección 3.1](../../analytics/calibration/calibration_design.md)). El umbral elegido se probó una sola vez con la última semana completa del corpus, del 5 al 11 de octubre de 2026, revisada a ciegas. El valor elegido y los resultados de esa prueba están en la sección 3.2.7.

Los casos de baja confianza se revisan con la predicción a la vista, porque su fin es corregir. Por el anclaje medido en el etiquetado, la muestra que mide al modelo se revisa a ciegas, y la explicación por oclusión no aparece en ninguna pantalla de revisión, solo en la ficha de cada reseña del portal ([registro de decisión, sección 7](../../analytics/decision_record.md)). Gemini no da probabilidades; su única señal posible era la marca de duda, medida con la misma curva.

## 3.1.8 Estimación poblacional con PPI y definición del *gap*

El *gap* y las demás proporciones poblacionales se estimaron con la **inferencia con predicciones** (PPI), descrita en la sección 2.7 ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)). La media de las predicciones sobre una muestra grande sin etiqueta da la precisión. El **rectificador**, la diferencia media entre la etiqueta humana y la predicción en la muestra con oro, corrige el sesgo. Estimar solo con el oro no bastaba, porque unas 800 etiquetas repartidas en cinco bancos y cuatro periodos dan intervalos demasiado anchos para comparar bancos. Se usó **PPI++**, que pondera las predicciones con un $\lambda$ que minimiza la varianza ([Angelopoulos et al., 2026](../05_referencias.md#angelopoulos2026ppiplus)). En cada celda, con el oro $L$ y la muestra sin etiqueta $U$, el estimador es:

$$
\hat{\theta}_\lambda = \lambda \, \hat{\mu}_U(\tilde{f}) + \hat{\mu}_L(y - \lambda f)
\tag{3.10}
$$

En $L$ hay $n$ ítems, cada uno con su etiqueta humana $y_i$, la predicción $f_i$ del modelo y el peso $w_i$ de la ecuación (3.1); en $U$ hay $N_U$ filas, con la predicción $\tilde{f}_j$ y el peso $\tilde{w}_j = 1/\pi_j$. Las medias $\hat{\mu}$ son las de la ecuación (3.1), calculadas en la muestra que indica el subíndice. El primer término aprovecha la muestra grande y el segundo es el rectificador. El valor de $\lambda$ se estima con:

$$
\hat{\lambda} = \operatorname{clip}_{[0,1]} \left( \frac{\operatorname{Cov}_w(y, f)}{\left(1 + n/N_U\right) \operatorname{Var}_w(f)} \right)
\tag{3.11}
$$

$\operatorname{Cov}_w$ y $\operatorname{Var}_w$ son la covarianza y la varianza ponderadas por $w_i$ en el oro. Con $\lambda = 1$ se obtiene el PPI original y con $\lambda = 0$, la media del oro solo; por eso el intervalo no queda, salvo por el ruido en $\hat{\lambda}$, más ancho que el del oro. La varianza suma las de los dos términos, cada una calculada con la ecuación (3.2):

$$
\widehat{V}(\hat{\theta}_\lambda) = \widehat{V}_L(y - \lambda f) + \lambda^2 \, \widehat{V}_U(\tilde{f})
\tag{3.12}
$$

El intervalo del 95 % es:

$$
\mathrm{IC}_{95} = \hat{\theta}_\lambda \pm 1.96 \sqrt{\widehat{V}(\hat{\theta}_\lambda)}
\tag{3.13}
$$

Para estimar un banco o el corpus, las celdas $h$ se combinan según su tamaño poblacional estimado:

$$
\hat{\theta} = \sum_{h} \frac{\hat{N}_h}{\hat{N}} \, \hat{\theta}_h
\tag{3.14}
$$

$$
\widehat{V}(\hat{\theta}) = \sum_{h} \left(\frac{\hat{N}_h}{\hat{N}}\right)^2 \widehat{V}_h
\tag{3.15}
$$

Aquí $\hat{N}_h = \sum_{j \in U_h} \tilde{w}_j$ y $\hat{N} = \sum_h \hat{N}_h$.

La estimación se hizo en **19 celdas de banco × periodo** (hasta 2019, 2020–2022, 2023–2024 y 2025–2026; el Banco Morado no tiene reseñas elegibles antes de 2020), con $\hat{\lambda}$ ajustado por celda ([informe de calibración, sección 3.1](../../analytics/calibration/calibration_report.md)). El oro es el *dev* aleatorio (794 evaluables); el dirigido no entra, porque su selección depende de los modelos.

La muestra sin etiqueta no es todo el corpus, sino una muestra probabilística de unas 100 000 filas que lo representa al ponderarla por $1/\pi_j$; la población objetivo son las filas elegibles del corpus. PPI exige además un predictor independiente de las dos muestras ([diseño de calibración, sección 4.1](../../analytics/calibration/calibration_design.md)). Con **Gemini**, la muestra sin etiqueta es la propia plata, con 99 018 filas evaluables. Con **RoBERTuito** no se puede, porque se entrenó con ella y la reproduce mejor que a textos nuevos. Para él se armó una **muestra nueva** con el diseño de la plata y sin reseñas de la plata ni del oro (99 789 filas y 69 534 textos únicos), se reentrenó con tres semillas guardando los pesos y se predijo ([calibración, sección 3.2](../../analytics/calibration/calibration_report.md)). Medir con los dos predictores es además una prueba del método, porque si funciona deben dar la misma cifra y diferir solo en el ancho del intervalo. Las series diarias del portal usan proporciones crudas, porque un día no tiene oro para corregir, y los indicadores por banco y periodo usan PPI.

Sobre ese estimador se define el *gap* en estrellas. El *Satisfaction Gap* es el **promedio de estrellas menos el puntaje del texto**, con **`NEG` = 1, `NEU` = 3 y `POS` = 5**, estimado con PPI y con intervalo por banco y periodo ([registro de decisión, sección 5](../../analytics/decision_record.md)). Se calcula como:

$$
G = \theta\big[\, r_i - s(\ell_i) \,\big]
\tag{3.16}
$$

Aquí $r_i$ son las estrellas de la reseña (de 1 a 5), $\ell_i$ es la clase de su texto y $s$ el puntaje de esa clase, con $s(\texttt{NEG}) = 1$, $s(\texttt{NEU}) = 3$ y $s(\texttt{POS}) = 5$. Junto a él se estima la brecha neta ordinal, que compara la clase del texto con la de las estrellas:

$$
B = \theta\big[\, o(\ell_i) - o\big(d(r_i)\big) \,\big]
\tag{3.17}
$$

La función $o$ vale −1 para `NEG`, 0 para `NEU` y +1 para `POS`, y $d(r)$ es la clase de las estrellas (`NEG` con 1 o 2, `NEU` con 3 y `POS` con 4 o 5). En las dos ecuaciones, $\theta[\cdot]$ es la media poblacional de la cantidad entre corchetes, estimada con las ecuaciones (3.10) a (3.15); la cantidad se calcula con la etiqueta humana como $y_i$ y con la clase predicha como $f_i$. En la población, $G$ es el promedio de estrellas menos el puntaje medio del texto. En la estimación, cada cantidad ajusta su propio $\hat{\lambda}$, así que el *gap* no coincide exactamente con la resta de sus dos medias estimadas, y las celdas de una matriz no suman exactamente su total. Un $G$ positivo dice que las estrellas son más altas de lo que expresa el texto. $B$ va de −2 a +2 y tiene el signo contrario, porque es negativa cuando el texto es, en promedio, más negativo que las estrellas.

La escala pone el texto en las unidades de las estrellas, con el mínimo, el centro y el máximo, para que el *gap* se lea directamente en estrellas. Se comparó con tres alternativas: un puntaje con probabilidades calibradas, $1\,p(\texttt{NEG}) + 3\,p(\texttt{NEU}) + 5\,p(\texttt{POS})$; el puntaje de la propuesta original, $1 + 4\,p(\texttt{POS})$; y un factor α que mezclaba estrellas y texto ([calibración, sección 3.5](../../analytics/calibration/calibration_report.md)). Los resultados están en la sección 3.2.8. La escala de clases tiene un artefacto conocido que se declara: las reseñas concordantes también aportan (una de 4 estrellas con texto positivo cuenta −1). Por eso el *gap* se acompaña de la matriz de 3 × 3 de estrellas contra texto y de las dos direcciones de la discordancia, texto más negativo y texto más positivo que las estrellas, para no suponer de antemano la dirección del sesgo. Por reseña, el portal muestra la clase con sus probabilidades, no un puntaje continuo.

## 3.1.9 Familias de aspectos y tópicos

El sentimiento dice cuántas reseñas se quejan, no de qué. Para eso se probaron dos vías sobre las 703 353 negativas elegibles, con un plan que fijó de antemano hipótesis, métricas y reglas de decisión ([diseño de tópicos](../../analytics/topics/topics_design.md)).

Como no se encontró una taxonomía de aspectos para apps bancarias en español (sección 2.8), la primera vía usa una propia y cerrada, de **11 familias** de problema, asignadas por Gemini con una guía validada: acceso y autenticación, falla general, lentitud, transferencias y pagos, dinero y cargos, productos y cuentas, atención, diseño visual, usabilidad, compatibilidad e instalación, y una de último recurso ([guía de aspectos](../../analytics/eda/eda_aspects_guideline.md)). Es multietiqueta, sin extracción de fragmentos, con dos marcas independientes de la familia; una indica que la queja se atribuye a una actualización y otra, que trata de seguridad o privacidad. La guía pasó por tres versiones, según los resultados de su validación (sección 3.2.9). La validación usó tres rondas de calibración con Gemini y una muestra de 300 textos que el autor codificó a ciegas dos veces, con al menos 12 horas de separación. Para mantener separadas dos familias se exigieron cuatro condiciones, fijadas antes de codificar: que la codificación humana coincidiera consigo misma con un κ de 0.70 o más, que coincidiera con Gemini con un κ de 0.60 o más, que la confusión entre ellas fuera menor al 20 % de sus desacuerdos y que cada una tuviera una prevalencia de al menos el 2 % ([diseño de tópicos, sección 6.3](../../analytics/topics/topics_design.md)). Las prevalencias se estimaron con 1 500 extracciones de negativas de la plata en proporción a $1/\pi_i$. La proporción de negativas con dos familias o más, medida con esa muestra, es la que un esquema de tópicos debía recuperar.

La segunda vía descubre temas sin taxonomía con **BERTopic** ([Grootendorst, 2022](../05_referencias.md#grootendorst2022)), que encadena *embeddings* de un MiniLM multilingüe ajustado para paráfrasis ([Reimers y Gurevych, 2019](../05_referencias.md#reimers2019); [Wang et al., 2020](../05_referencias.md#wang2020minilm)), reducción a cinco dimensiones con UMAP ([McInnes et al., 2018](../05_referencias.md#mcinnes2018)), agrupamiento por densidad con HDBSCAN ([Campello et al., 2013](../05_referencias.md#campello2013)) y descripción por c-TF-IDF. El ajuste fue global, sobre las 40 382 negativas únicas de la plata ([tópicos, sección 1](../../analytics/topics/topics_report.md)), y el encoder de RoBERTuito se probó como alternativa (sección 3.2.9). Se compararon tres unidades, la reseña, la distribución de tópicos por reseña y las **cláusulas**, fragmentos de una sola idea cortados por puntuación y conectores (63 040 segmentos), por coherencia (NPMI), diversidad, pureza e información mutua contra las familias, cobertura y F1 por familia.

La **estabilidad entre semillas** se midió de forma explícita, porque un tema que aparece o desaparece con la semilla no puede ser la unidad de un indicador. Un piloto con el Banco Azul y el Banco Morado (unos 17 000 textos) comparó configuraciones de HDBSCAN. Cada una se ajustó con tres semillas de UMAP, y el índice de Rand ajustado (ARI) midió cuánto se parecen las tres particiones ([tópicos, sección 2.1](../../analytics/topics/topics_report.md)). Se revisaron además 35 tópicos (los 20 de más peso y 15 no alineados con ninguna familia) por su utilidad para producto o ingeniería, y se contrastaron cuatro hipótesis temporales declaradas de antemano. Los resultados y el diseño híbrido que se derivó de ellos están en la sección 3.2.9.

## 3.1.10 Escala y monitoreo

El modelo elegido se midió en CPU con 2 000 textos de la muestra de PPI, en el portátil con uno, dos y cuatro hilos y en Cloud Run con 1 vCPU y 2 GiB y con 2 vCPU y 4 GiB, en precisión completa y con cuantización a 8 bits, con y sin ordenar los textos por longitud. Se registraron textos por segundo, memoria pico y tiempo de carga ([escala, sección 1](../../analytics/scale/scale_report.md)), y el efecto de la cuantización se midió en el *dev*. El *backfill*, la predicción de todo el histórico, corrió en la T4 de Kaggle con las tres semillas, con un control de acuerdo de clase contra las predicciones previas de la muestra de PPI ([escala, sección 9](../../analytics/scale/scale_report.md)). Las cifras de la sección 3.2.10 salen de esas corridas.

Para el monitoreo se construyó primero una línea base de deriva. El monitor de *drift* vigila entrada y predicciones sin necesitar etiquetas ([Gama et al., 2014](../05_referencias.md#gama2014)). Con todo el corpus se calcularon hacia atrás series mensuales por banco de palabras medias, textos de una palabra y de más de 60, no predecibles, vocabulario fuera del entrenamiento y proporción de `NEG` según Gemini y según el modelo ([escala, sección 2](../../analytics/scale/scale_report.md)). Cada mes $t$ se compara con sus **12 meses previos** con un **z robusto**, que usa la mediana y la desviación absoluta de la mediana (MAD) para que los picos pasados no inflen la referencia ([Leys et al., 2013](../05_referencias.md#leys2013)):

$$
z_t = \frac{u_t - \tilde{m}_t}{\max\left(1.4826 \, \operatorname{MAD}_t,\; 0.01\,|\tilde{m}_t|,\; 10^{-6}\right)}
\tag{3.18}
$$

Aquí $u_t$ es el valor de la serie en el mes $t$, $\tilde{m}_t$ la mediana de los 12 meses previos y $\operatorname{MAD}_t$ la mediana de sus desviaciones absolutas respecto de $\tilde{m}_t$. El factor 1.4826 hace que la MAD estime la desviación estándar si los datos fueran normales, y el piso del denominador evita dividir entre cero en series casi constantes. El z se calcula solo si hay al menos seis meses previos evaluables, y un banco × mes es evaluable con al menos 200 filas.

La distribución de la longitud se compara con el **PSI** ([Yurdakul, 2018](../05_referencias.md#yurdakul2018)):

$$
\mathrm{PSI}_t = \sum_{k=1}^{8} \big(p_{t,k} - q_{t,k}\big) \ln \frac{p_{t,k}}{q_{t,k}}
\tag{3.19}
$$

En el PSI, $p_{t,k}$ es la fracción de las filas del mes en el intervalo de longitud $k$ y $q_{t,k}$ la de los 12 meses previos juntos. Los ocho intervalos son 1, 2, 3–5, 6–10, 11–20, 21–40, 41–60 y más de 60 palabras, y las dos fracciones tienen un piso de $10^{-4}$ para que el logaritmo esté definido.

Los umbrales son la configuración del detector, no apetito de riesgo. Para cada umbral candidato se contó cuántos meses al año habría alertado cada serie en cada banco, y el autor eligió por esa **tasa histórica de falsas alarmas** ([diseño de escala, sección 4](../../analytics/scale/scale_design.md)). Los umbrales van por banco, en una política separada de la de revisión humana. El periodo de referencia tampoco es una fecha común, porque las alertas son mucho más frecuentes en los años de arranque de cada app. **Un banco entra al monitor cuando tiene 12 meses seguidos con al menos 200 filas** ([escala, sección 2](../../analytics/scale/scale_report.md)). Una alerta sube temporalmente la revisión humana solo del banco que alertó.

La deriva de la entrada no dice si el modelo empeoró, y para eso hacen falta etiquetas. Se definieron tres señales, cada una con una regla para fijar su umbral a partir de los datos disponibles al cierre de los experimentos ([escala, sección 8](../../analytics/scale/scale_report.md)):

* **κ trimestral humano**, la señal de reentrenamiento. Se calcula con reseñas aleatorias revisadas a ciegas. Se simularon desde el *dev* muestras de 100 a 500 revisiones por trimestre para elegir el tamaño, y el umbral es el percentil 5 del κ de un modelo sin cambios con el tamaño elegido.
* **Tasa de corrección de la cola de revisión**, en ventanas de cuatro semanas. El aviso se fija en el límite superior al 99 % de su línea base en el *dev*.
* **Acuerdo con Gemini** en 500 textos nuevos por semana. El aviso se fija por debajo del mínimo mensual observado en la partición reciente y debe sostenerse durante cuatro semanas.

Las dos últimas avisan y solo el κ humano dispara el reentrenamiento. Al cambiar el modelo o el *prompt* de Gemini se repiten las 300 reseñas de la validación humana de las familias. El cambio se acepta solo si el acuerdo exacto alcanza un piso, fijado con el intervalo de esa validación, y ninguna familia frecuente queda por debajo del suyo ([registro de decisión, sección 9](../../analytics/decision_record.md)). Los umbrales que resultan de estas reglas están en la sección 3.2.10.

## 3.1.11 Señal de incidentes y vistas descriptivas

La relación entre las quejas y los incidentes se exploró en dos pruebas. La primera usó series mensuales y tres incidentes conocidos del Banco Azul: una falla atribuida a una actualización en julio de 2024 y un rediseño de la app en octubre y noviembre de 2025. Se compararon las series de tópicos, de familias y de la marca de actualización, con un z robusto de 3 o más contra los 12 meses previos ([informe de tópicos, sección 4.6](../../analytics/topics/topics_report.md#46-series-y-señal-por-familia-y-tópicos-contra-familias-a-escala)). Con los mismos incidentes se probó si ponderar la prioridad por los votos de utilidad mejoraba el orden ([informe de calibración, sección 4](../../analytics/calibration/calibration_report.md#4-priorización-q4-decidido)).

La segunda usó una lista de 107 incidentes reportados por medios de México, de los cuales 101 caen en el periodo evaluable, repartidos entre los cinco bancos. La señal es la suma de negativas predichas en una ventana de *w* días comparada, con z robusto, con las ventanas previas del mismo largo. Un incidente cuenta como detectado si hay una alerta entre su fecha y *w* días después. Para comparar ventanas al mismo costo, el umbral de cada banco es el menor z cuyo porcentaje de días marcados no pasa un presupuesto del 5, 10 o 20 %. También se midió la sensibilidad a la imprecisión de las fechas, con una tolerancia de siete días ([informe de temas por día y versiones, sección 1.2](../../analytics/incidents/incidents_report.md#12-método)).

Aparte de esas pruebas se definieron dos vistas descriptivas, sin umbral ni marca de incidente. Una muestra las cinco familias o tópicos útiles más frecuentes por banco y día, con la participación habitual de cada tema en los 28 días previos como referencia. La otra resume las reseñas por versión de la app, con al menos 50 reseñas por versión ([informe de temas por día y versiones, secciones 4 y 5](../../analytics/incidents/incidents_report.md)).
