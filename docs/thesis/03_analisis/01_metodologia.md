# 3.1 Metodología

Esta sección describe qué se hizo para medir el sentimiento del texto separado de las estrellas, y por qué. Cada parámetro es una decisión metodológica del autor, documentada con su criterio y, cuando la alternativa razonable cambiaba las cifras, con un análisis de sensibilidad: no hay un dueño de negocio que los valide ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md)). Aquí solo aparecen cifras descriptivas del corpus, de la elegibilidad y de las muestras; los resultados van en la sección 3.2.

## 3.1.1 Diseño general

No existe una etiqueta verdadera barata. Las estrellas acompañan a cada reseña, pero son la etiqueta que se sospecha ruidosa, y una persona puede etiquetar con cuidado unos cientos o unos miles de textos, no 2.6 millones: el diseño pedía de 1 000 a 2 000 etiquetas humanas, y el oro final tiene 1 730 ([historia de los resultados, sección 1](../../analytics/README.md#1-problema-y-corpus)). Tres decisiones organizan la metodología alrededor de esa escasez.

**La estrategia de oro y plata.** El oro (*gold labels*) son etiquetas humanas, anotadas a ciegas con una guía escrita, y sirve solo para **medir**: el acuerdo de Gemini, el ruido de las estrellas, el desempeño de cada modelo, la calibración y la corrección de las estimaciones poblacionales. Nunca entrena. La plata (*silver labels*) son etiquetas de Gemini Flash, en Vertex AI, sobre una muestra unas cincuenta veces mayor, y sirve para **entrenar** ([historia de los resultados, sección 3](../../analytics/README.md#3-etiquetado-guía-pilotos-oro-y-plata)). Si la misma fuente entrenara y midiera, el modelo se evaluaría contra sí mismo. La plata es barata y por eso puede ser grande; el oro es caro y por eso se diseñó para que cada etiqueta rinda, con muestreo estratificado, particiones fijas y un bloque dirigido a los casos difíciles. El patrón es una destilación ([Hinton et al., 2015](../05_referencias.md#hinton2015)) con un juez independiente: un modelo grande etiqueta, uno pequeño aprende, y el oro dice cuánto se parece cada uno a una persona.

**La estratificación por banco y periodo.** El corpus no es estable en el tiempo —el promedio de estrellas pasó de 1.9–3.5 antes de 2018 a 4.2–4.5 desde 2019 en casi todos los bancos ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales))— y los bancos difieren en volumen por un factor de seis (tabla 1.1). Una muestra aleatoria simple quedaría dominada por los años recientes y los bancos grandes. Por eso todas las muestras se estratificaron por banco × periodo (y, según la muestra, por grupo de estrellas), se registró la probabilidad de inclusión π de cada fila y las cifras poblacionales se ponderan por 1/π. En la plata y en la segunda ronda del oro la asignación es igual por banco, para que el banco pequeño tenga casos suficientes, y proporcional a la raíz cuadrada del estrato dentro de cada banco.

**Una sola evaluación del *test*.** Una parte del oro se reservó antes de entrenar cualquier modelo y se evaluó una sola vez, al final, con una regla de decisión aprobada antes de mirarla (sección 3.1.6). Modelos, variantes, hiperparámetros, temperatura y umbral de revisión se eligieron con la otra parte, el *dev*. Un conjunto que se mira muchas veces deja de ser independiente de las decisiones que se toman con él, y con unas 600 etiquetas no había margen para gastarlo en más de una comparación.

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

Cada reseña trae su texto sanitizado, una versión limpia del texto, las estrellas, los votos de utilidad, la versión de la app, la fecha y un hash con sal del usuario. La respuesta del banco se excluyó desde la ingesta porque no es el foco y a menudo citaba el nombre de usuario ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)). El texto limpio solo define las reglas de longitud; el que leen los modelos, Gemini y el anotador es el sanitizado, con mayúsculas y signos.

La **sanitización** sustituye correos, teléfonos, tarjetas, cuentas CLABE y otras, RFC y CURP por marcadores, con expresiones regulares; solo 15 filas tienen alguno ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)). No detecta nombres de personas. Para medir ese riesgo, la guía de anotación marca si el texto contiene un nombre propio: en 1 000 reseñas aleatorias del oro no apareció ninguno, una cota superior del 0.3 % al 95 % ([informe del oro de la segunda ronda, sección 5](../../analytics/labeling/gold_v1_report.md)). Gemini corre dentro de GCP; entrenar en Kaggle sacó el texto sanitizado de GCP y se aceptó como riesgo en la [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md).

Tres límites se heredan. La **fecha** es la de la última edición, no la de creación, con unas 24 horas de retraso ([Data Card, sección 3](../../governance/data_card.md)). La **versión de la app** es desconocida en el 8.8 % de las filas ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)). Y las reseñas están **autoseleccionadas**: no representan a la clientela ni son una encuesta de satisfacción.

## 3.1.3 Análisis exploratorio

El análisis exploratorio buscaba parámetros para las decisiones siguientes. Cuatro resultados pesaron en el diseño ([EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)).

**La longitud predice las estrellas.** Las reseñas de una palabra promedian 4.75 estrellas; las de 11 a 20, 3.37; las de 21 a 40, 2.53; las de más de 60, cerca de 1.9. Los elogios son cortos y las quejas, largas. El análisis preliminar del proyecto restringía el texto a entre 2 y 60 palabras; esa restricción se abandonó, porque quitar las cortas sesga los agregados hacia lo negativo y quitar las largas, hacia lo positivo. En su lugar, las métricas se desglosan por longitud ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 2) y las reseñas de una palabra se resolvieron con un léxico (sección 3.1.4).

**Pocos textos concentran el corpus.** Hay 1 383 138 textos únicos (52.2 % de las filas); los 100 más frecuentes cubren el 31.1 % de las filas y la forma más frecuente, un elogio de una palabra, el 6.5 %. De ahí dos decisiones: la inferencia corre una vez por texto único y se propaga a sus filas, lo que ahorra cerca de la mitad del cómputo; y se entrena con un ejemplo por texto, porque los duplicados no agregan información de etiqueta y solo inclinan al modelo hacia los elogios breves ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 3).

**La detección de idioma no sirve aquí.** Un detector marcó 48 176 filas como inglés o portugués; en una muestra revisada, casi todas eran español informal con faltas. Excluirlas habría quitado el registro más coloquial de los clientes, así que no hay filtro de idioma, y el español no estándar pesó en la elección de un encoder preentrenado con tuits.

**Hay picos, no ciclos.** El volumen mensual muestra campañas aparentes de calificación (el Banco Rojo en diciembre de 2018: 21 069 reseñas cortas, 4.39 estrellas) e incidentes aparentes (el Banco Azul en octubre de 2025: 18 493 reseñas, 60.9 % de una estrella). De tres hipótesis temporales del autor —trimestres, *sprints* y quincena—, la quincena sube el volumen de todas las estrellas por igual y no hay ciclo trimestral; las muestras no llevan esos estratos ([patrones temporales](../../analytics/eda/eda_temporal_report.md)).

Además, un tope de 128 tokens trunca menos del 0.1 % de las filas con los dos tokenizadores candidatos, así que se entrenó con ese tope ([EDA, sección 5.1](../../analytics/eda/eda_report.md#51-longitud-en-tokens)).

## 3.1.4 Reglas de elegibilidad

Antes de predecir, cada fila pasa por reglas deterministas que dicen, por tarea, si entra al modelo, si la resuelve el léxico o si se excluye. Se aplican en orden, sin modelos ni azar, y gana la primera que coincide. La fila excluida no se borra: queda como no predicha, con el código de la regla, y se reporta por banco × periodo × motivo, para que un sesgo de exclusión entre bancos sea visible ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md)).

**Tabla 3.1.** Elegibilidad por tarea sobre las 2 649 047 filas del corpus.

| Tarea | Orden | Código | Criterio | Filas | % |
| :--- | :---: | :--- | :--- | ---: | ---: |
| Sentimiento | 1 | `TNSS_EMPTY` | Texto sin palabras | 8 | 0.00 |
| Sentimiento | 2 | `TNSS_NO_TEXT_CONTENT` | Sin letras ni dígitos tras quitar emojis y marcadores | 19 586 | 0.74 |
| Sentimiento | 3 | `TNSS_TIME_OUTLIER` | Banco Morado antes del 2020-01-01 | 174 | 0.01 |
| Sentimiento | 4 | `TNSS_SINGLE_WORD` | Una palabra que el léxico no cubre | 22 164 | 0.84 |
| Sentimiento | — | Elegible por léxico | Una palabra cubierta por el léxico | 443 469 | 16.74 |
| Sentimiento | — | Elegible por modelo | El resto | 2 163 646 | 81.68 |
| Familias y tópicos | 1 | `TOPIC_TNSS_NOT_PREDICTED` | Sin sentimiento | 41 932 | 1.58 |
| Familias y tópicos | 2 | `TOPIC_NOT_NEGATIVE` | Sentimiento predicho distinto de `NEG` | 1 893 282 | 71.47 |
| Familias y tópicos | 3 | `TOPIC_TOO_SHORT` | Negativa de una palabra | 10 381 | 0.39 |
| Familias y tópicos | — | Elegible | Negativa de dos palabras o más | 703 353 | 26.55 |

*Nota:* las palabras son tokens separados por espacios del texto limpio. En familias y tópicos, 99 filas (0.004 %) no tienen predicción en el *backfill*. La regla de idioma se descartó. Por banco, la exclusión del sentimiento va del 1.5 % al 1.9 %.
*Fuente:* [reglas de elegibilidad](../../analytics/eda/eligibility_rules.md); [conteos de elegibilidad](../../analytics/eda/eligibility_v1_counts.json), claves `tnss.por_motivo`, `topicos.por_motivo` y `tnss_por_banco`.

El **corte del Banco Morado** aísla un tramo anómalo: antes de 2020 su app recibía de 1 a 15 reseñas al mes (175 entre 2015 y 2019), y desde 2020 el volumen crece de forma sostenida. Se eligió el corte mínimo que aísla ese tramo; elimina 174 filas y no 175 porque una cae antes en la regla de contenido. Con el corte alternativo, el primer mes con 100 reseñas o más, serían 542 filas, el 0.02 % del corpus. Los demás bancos no tienen corte ([reglas de elegibilidad](../../analytics/eda/eligibility_rules.md#tarea-tnss)).

Las **reseñas de una palabra** fueron la decisión más delicada. Son 465 633 filas elegibles que promedian casi cinco estrellas. Excluirlas bajaría el promedio de estrellas de cada banco entre 0.10 y 0.21, un sesgo del mismo orden que el *gap* que se quería medir, y no evitaría errores, porque los modelos aciertan en ellas cerca del 96 % de las veces. Por eso se construyó un **léxico determinista** a partir de las formas de una palabra de la plata, sin reseñas del oro: cada forma normalizada entra si tiene al menos tres filas de soporte y una pureza de 0.9 o más, y recibe la etiqueta mayoritaria de Gemini. Las 151 formas que resultan cubrían el 95.3 % de esas filas al construir el léxico (con las reglas de la tabla 3.1 resuelven 443 469 de las 465 633, el 95.2 %) y aciertan en 105 de los 106 casos del *dev* aleatorio; excluir solo las que no cubre deja un sesgo de apenas −0.001 a −0.007 estrellas ([EDA, sección 5.3](../../analytics/eda/eda_report.md#53-léxico-determinista-para-reseñas-de-una-palabra)). El léxico tiene dos límites: sus etiquetas son de Gemini, y las formas nuevas quedan sin cubrir hasta que se rehace.

Para **familias y tópicos** se usa el sentimiento predicho, nunca las estrellas. El plan suponía excluir las negativas de cinco o seis palabras o menos, por creer que no dicen nada concreto; la medición lo refutó: nombran un problema concreto el 46 % de las negativas de dos palabras y el 77 % de las de tres a cinco ([tópicos, sección 4.3](../../analytics/topics/topics_report.md#43-topic_too_short-k--1-se-confirma-con-v21-y-los-5-bancos)), y excluirlas no mejoró los tópicos. Solo salen las negativas de una palabra.

Fuera de estos casos extremos **no hay filtro de longitud** en ninguna tarea. Es la consecuencia directa de la sección 3.1.3: si la longitud predice las estrellas, filtrar por longitud es decidir de antemano qué tan positivo saldrá el agregado.

## 3.1.5 Etiquetado

### La guía y la regla de la queja concreta

La guía define qué se etiqueta: **el sentimiento que expresa el texto sobre la experiencia con la app o el banco**, no la calificación ([guía de anotación](../../analytics/labeling/annotation_guideline.md)). Hay tres clases (`NEG`, `NEU`, `POS`) y una marca `NO_EVALUABLE` para el texto ininteligible o ajeno a la app; cada ítem marca además si menciona una falla, si la decisión fue difícil y si contiene el nombre de una persona. Las estrellas no se muestran al anotador: son la etiqueta que se quiere contrastar.

Las reglas se aplican en orden, y la que más pesa es la **regla de la queja concreta**: toda falla o queja concreta hace `NEG` a la reseña, aunque venga con elogios y aunque sea menor u ocasional (ejemplo sintético: «muy buena app, pero a veces no carga el saldo» es `NEG`). Cuentan los errores, los cobros indebidos, la lentitud ocasional, la mala atención, los cambios de diseño que empeoran el uso y las decisiones del banco que no se explican. Las sugerencias sin falla se deciden por el tono general; lo favorable sin queja es `POS`; las descripciones, preguntas y valoraciones intermedias sin queja son `NEU`; el sarcasmo se etiqueta por lo que quiere decir; en la duda, gana lo que leería un responsable de producto.

La regla no es la lectura más natural de una reseña, y este reporte la declara como amenaza a la validez (sección 3.3.7). Se adoptó por el propósito —encontrar las quejas que esconden las calificaciones altas, que una lectura de tono general diluiría— y por evidencia: en los diez textos de la calibración inicial donde dos versiones del *prompt* discrepaban, el anotador eligió la lectura amplia en nueve ([informe del oro de la primera ronda, sección 1.3](../../analytics/labeling/gold_v0_report.md)). La guía tuvo cinco versiones; cada cambio tiene su motivo registrado y cada etiqueta guarda su versión.

### El piloto de Gemini

Un piloto con 500 textos únicos, estratificado por banco × estrellas pero no probabilístico, midió costo y comportamiento antes de etiquetar a escala ([piloto de Gemini](../../analytics/labeling/labeling_pilot_v0.md)). Se eligió Gemini 3.6 Flash con temperatura 0 y razonamiento mínimo, el modelo más reciente que no gasta tokens de razonamiento. El piloto mostró tres cosas. Pedir una salida compacta baja el costo un 58 %; la temperatura 0 no hace a Gemini determinista, porque cerca del 5 % de las etiquetas cambió entre corridas; y la marca de duda de Gemini no sirve como señal de incertidumbre. Con un costo tan bajo, la restricción real pasó a ser el tiempo humano.

### El anclaje y la anotación a ciegas

La primera ronda del oro midió cuánto influye ver la propuesta del modelo. Las 400 reseñas aleatorias (80 por banco) se partieron a la mitad dentro de cada estrato: 201 se anotaron a ciegas y 199 viendo la etiqueta de Gemini. Con la propuesta a la vista, el acuerdo con Gemini subió del 92.5 % al 99.5 % —**siete puntos**— y el tiempo por reseña se redujo a la mitad ([informe del oro de la primera ronda, sección 1.4](../../analytics/labeling/gold_v0_report.md)). Como las mitades salen de los mismos estratos, la diferencia no se explica por los textos: cuando duda, el anotador adopta la propuesta.

Las etiquetas asistidas no sirven, entonces, para evaluar a Gemini ni a un modelo entrenado con su plata: miden al modelo contra sí mismo. **Desde ahí todo el oro se anota a ciegas**, incluido el bloque dirigido, y la regla pasó a la operación: la muestra con la que el portal mide al modelo, y todo caso que pueda volver al oro, se revisa sin ver la predicción (capítulo 4). Las 430 reseñas de la primera ronda se volvieron a anotar a ciegas con la guía vigente, en otro orden y unas 14 horas después ([re-anotación a ciegas](../../analytics/labeling/gold_v0_r2_report.md)). Quedó un residuo de unos dos puntos en los 199 antes asistidos; por eso esos fueron al *dev* y los 201 que nunca vieron una propuesta, al *test*. Sobre esa re-anotación se compararon cuatro versiones del *prompt*; ninguna fue significativamente mejor, y se eligió la tercera por su acuerdo puntual, su estabilidad entre corridas (99.8 %) y su costo.

### La plata

Con la tercera versión del *prompt*, Gemini etiquetó **99 926 filas (70 284 textos únicos)** por **3.37 dólares**, unos 0.048 dólares por cada 1 000 textos ([informe de la plata](../../analytics/labeling/silver_v0_report.md)). La muestra toma 20 000 filas por banco, repartidas en proporción a la raíz cuadrada de cada estrato de banco × periodo × estrellas. Las reseñas desde el 1 de abril de 2026 forman una partición reciente, reservada para medir la deriva. Para que ningún texto pasara de una parte a la otra, se excluyeron las 3 707 filas cuyo texto ya había aparecido antes del corte, de modo que 90 883 quedaron para entrenar y 5 336 en la partición reciente. Del entrenamiento se quitaron, además, todas las reseñas de cualquier cola del oro ([competencia de modelos](../../analytics/sentiment/sentiment_models_v0_report.md)).

### La segunda ronda del oro

El *dev* de la primera ronda no separaba a los buenos modelos: tenía 199 ítems, apenas 7 neutros y un intervalo de κ de ±0.06 ([diseño de la segunda ronda](../../analytics/labeling/gold_v1_design.md)). La segunda ronda agregó dos bloques. El **aleatorio estratificado**, de 1 000 ítems, se extrajo de las 2 625 143 filas elegibles en 57 estratos de banco × periodo × grupo de estrellas (1–2, 3–4 y 5), con un mínimo de dos ítems por estrato. Sobremuestrea las reseñas de 3 y 4 estrellas, donde se concentran el ruido y los neutros (son el 24 % de la muestra y cerca del 15 % de la población), a cambio de un efecto de diseño de Kish de 1.4: por los pesos desiguales, la varianza de una estimación crece como si la muestra fuera 1.4 veces más chica. Una fracción fija de cada estrato va al *dev* (600 ítems) y el resto al *test* (400). Gemini etiquetó este bloque al armar la cola, de modo que su predicción quedó fijada antes de la etiqueta humana. El **dirigido**, de 300 ítems, busca los casos difíciles: los neutros según Gemini o según el clasificador clásico, las reseñas de cinco estrellas con texto negativo según Gemini, las de 3 y 4 estrellas en días pico, los desacuerdos entre Gemini y el clasificador clásico y los textos con el menor margen entre clases. Como su selección depende de los modelos, solo entra al *dev* y nunca a las cifras poblacionales.

El tamaño se eligió entre tres opciones por dos objetivos: al menos 30 neutros en el *dev* y un intervalo de κ de ±0.03 a ±0.04. La opción elegida daba intervalos de ±0.034 en el *dev* y de ±0.037 en el *test* con unas dos horas de anotación; la mayor costaba 25 minutos más para ganar apenas 0.005 de intervalo. La cola mezcló los bloques al azar, sin mostrar a cuál pertenecía cada ítem, y repitió el 5 % del bloque aleatorio (50 ítems) para medir la consistencia del anotador consigo mismo.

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

Un oro de un anotador mide el criterio de una persona. Para saber cuánto comparte otra, una persona independiente anotó 100 ítems del bloque aleatorio (68 del *dev* y 32 del *test*), proporcionales por estrato, a ciegas, con la misma guía y la misma aplicación ([informe del oro de la segunda ronda, sección 7](../../analytics/labeling/gold_v1_report.md)). Su acuerdo es la vara de las comparaciones: una diferencia entre modelos menor que el desacuerdo entre dos personas no es una diferencia que el oro pueda defender (sección 3.2.2).

## 3.1.6 Modelos candidatos y protocolo

### La escalera

Los candidatos se ordenaron en una escalera de costo creciente, y cada peldaño se comparó con el mejor anterior ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md)). La escalera responde dos preguntas: si hace falta ajustar un modelo o basta uno público, y si el ruido de las estrellas se resuelve mejor aprendiendo de ellas con métodos robustos o cambiando la fuente de las etiquetas.

**Tabla 3.3.** Modelos candidatos, de lo barato a lo caro.

| Candidato | Aprende de | Por qué está en la escalera |
| :--- | :--- | :--- |
| Las estrellas como clasificador (1–2 `NEG`, 3 `NEU`, 4–5 `POS`) | Regla fija | Referencia trivial: mide el ruido de la etiqueta que trae cada reseña |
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

*Nota:* los tres modelos entrenados con estrellas sobre TF-IDF usan la representación y los hiperparámetros del entrenado con la plata, así que su diferencia mide la etiqueta, no el modelo. La matriz de la corrección *forward* son 15 números agregados.
*Fuente:* [protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md); [competencia de modelos, secciones 9 a 14](../../analytics/sentiment/sentiment_models_v0_report.md).

El orden también fue de gasto. La primera fase corrió sin costo en un portátil con Apple Silicon y 8 GB; la segunda ajustó encoders en una GPU T4 de Kaggle, porque la memoria del portátil no dejaba margen para varias semillas; Delora, el candidato más caro y menos validado (el artículo solo lo prueba con un modelo generativo de 8 000 millones de parámetros), se acotó en tiempo desde el inicio ([competencia de modelos, sección 11](../../analytics/sentiment/sentiment_models_v0_report.md)). El *test* nunca se subió a Kaggle.

Los encoders ajustados comparten una receta: un ejemplo por texto único, el texto sanitizado como entrada, 128 tokens, dos épocas con tasa de aprendizaje 2e−5, lote de 32 y la mejor época elegida con un 5 % de la plata; cada configuración, con tres semillas. Lo que no tiene un valor obvio se eligió sin mirar el oro: el ε del *label smoothing*, por la validación en la plata; la configuración del detector de Delora, por su F1 contra la plata fuera de muestra. Al implementar Delora se verificaron errores en dos ecuaciones del artículo, que se corrigieron siguiendo el criterio que el propio artículo enuncia ([competencia de modelos, sección 12](../../analytics/sentiment/sentiment_models_v0_report.md)). Dos ablaciones —el texto limpio en lugar del sanitizado y ponderar por filas o por diseño— se adoptarían solo si su diferencia pareada excluía el cero; ninguna lo hizo ([competencia de modelos, sección 2](../../analytics/sentiment/sentiment_models_v0_report.md)).

### Las métricas

Todas las métricas salen del mismo código, en tres clases, sin ponderar y ponderadas por 1/π ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 5). La principal es el **κ de Cohen** ([Cohen, 1960](../05_referencias.md#cohen1960)), el acuerdo con el oro corregido por el azar; se prefirió al macro-F1 porque con 30 neutros en el *dev* aleatorio el F1 de `NEU`, y con él el macro-F1, varía mucho entre muestras. La secundaria que más pesa es el ***recall* de `NEG`**, con su precisión: la clase que importa es la negativa, y un modelo que gane en κ perdiendo quejas no sirve al propósito. Se reportan además el F1 por clase, la exactitud donde las estrellas difieren del oro, el desglose por longitud y por texto visto o no visto, y el ECE. Un límite se declara de antemano: un alumno de la plata no puede medirse por encima del acuerdo de Gemini con el oro, porque aprende a reproducirlo, errores incluidos.

### El *bootstrap* pareado y las reglas de decisión

Los intervalos del 95 % salen de un ***bootstrap* estratificado** por estrato, con 2 000 réplicas ([Efron y Tibshirani, 1993](../05_referencias.md#efron1993)). Las comparaciones son **pareadas**: cada réplica remuestrea los mismos ítems para los dos modelos, de modo que la variabilidad común se cancela. Una diferencia es significativa si su intervalo excluye el cero.

**En el *dev***, un modelo más caro reemplaza a uno más barato solo si su diferencia pareada en κ o macro-F1 excluye el cero, o si iguala y el costo lo permite ([protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), punto 8). Cuando el oro no puede separarlos, gana el más barato.

**En el *test***, la regla para los dos finalistas —RoBERTuito ajustado con la plata y Gemini como clasificador directo— la aprobó el autor el 22 de octubre de 2026, antes de mirarlo ([registro de decisión, sección 1](../../analytics/decision_record.md)):

* **RoBERTuito** si el intervalo de Gemini − RoBERTuito en κ incluye el cero, o si Gemini gana solo en `NEU` sin diferencia significativa en `NEG`;
* **Gemini** solo si la diferencia en κ es significativa **y** RoBERTuito pierde en *recall* o en precisión de `NEG`;
* si no hay un ganador claro, decide el autor con los números.

La regla pone **la carga de la prueba en el modelo caro**, y la asimetría es deliberada: Gemini implica un gasto por el histórico y por cada texto nuevo, la dependencia permanente de un servicio externo y la ausencia de probabilidades calibrables, que son la base de la revisión humana; RoBERTuito implica una licencia no comercial y un modelo que mantener. Para preferir al caro, la razón tenía que ser fuerte: ganar en el acuerdo global y en la clase que importa. El protocolo fijó también que el *test* se predice con las tres semillas y su temperatura, que Gemini usa las etiquetas ya guardadas sin rellenar faltantes y que solo se guardan agregados. Tras esa evaluación, el *test* quedó consumido.

La diferencia de desempeño entre bancos no se planeó con el oro, que al fijar el protocolo tenía unas 40 reseñas por banco en el *dev*; se midió en la partición reciente de la plata contra Gemini, y hereda su sesgo.

## 3.1.7 Calibración y revisión humana

La revisión humana (HITL) se diseñó como **clasificación selectiva**: el modelo acepta las predicciones en las que confía y envía a una persona las demás ([Chow, 1970](../05_referencias.md#chow1970); [Geifman y El-Yaniv, 2017](../05_referencias.md#geifman2017)). Para que la regla sea defendible, la confianza tiene que significar lo que dice.

Los encoders ajustados suelen estar sobreconfiados ([Guo et al., 2017](../05_referencias.md#guo2017)), así que el primer paso fue calibrarlos con ***temperature scaling***: los *logits* se dividen entre una temperatura T, un parámetro por modelo y semilla, ajustado minimizando la pérdida logarítmica ponderada por 1/π en el *dev* aleatorio. T no cambia la clase predicha, así que no altera el κ. Se comparó con *vector scaling*, que agrega un sesgo por clase ([diseño de calibración](../../analytics/calibration/calibration_design.md)). Como ese *dev* ya había servido para elegir modelos, el ECE calibrado se mide fuera de partición, con validación cruzada de cinco particiones, y la T final se ajusta con todo el *dev*. El **ECE** es la diferencia media entre confianza y exactitud en diez intervalos de confianza, ponderada por casos y por diseño ([Naeini et al., 2015](../05_referencias.md#naeini2015)); la transferencia se comprobó en el *dev* dirigido y en la partición reciente de la plata.

La regla de revisión se describe con la curva de cobertura y riesgo. Para cada umbral, la cobertura (*coverage*) es la proporción que se acepta sin revisión y el riesgo, el error ponderado entre lo aceptado. La curva se calculó en el *dev* aleatorio para coberturas del 100 % al 80 %, con *bootstrap* de 1 000 réplicas ([métricas de la clasificación selectiva](../../analytics/calibration/selective_v0_metrics.json)). Tres señales —probabilidad máxima calibrada, entropía y margen entre las dos primeras clases— se compararon por el área bajo esa curva, igual que una semilla contra el ensamble de tres. El volumen de revisión se calculó con el ritmo reciente: 3 493 textos únicos por semana.

El umbral, en cambio, no es una propiedad del modelo sino una decisión sobre cuánto riesgo se acepta a cambio de cuánto trabajo humano. El autor fijó una **cobertura del 90 % por defecto** como parámetro de una política versionada que el equipo de operación puede cambiar, y el portal muestra la curva con el costo de cada opción ([diseño de calibración, sección 3.1](../../analytics/calibration/calibration_design.md)); el error y el volumen resultantes están en la sección 3.2.6. Los casos de baja confianza se revisan con la predicción a la vista, porque su fin es corregir; por el anclaje medido en el etiquetado, la muestra que mide al modelo se revisa a ciegas, y la explicación por oclusión no aparece en ninguna pantalla de revisión, solo en la ficha de cada reseña del portal ([registro de decisión, sección 7](../../analytics/decision_record.md)). Gemini no da probabilidades; su única señal posible era la marca de duda, medida con la misma curva.

## 3.1.8 Estimación poblacional con PPI y definición del *gap*

Contar las predicciones de un modelo hereda sus errores: si confunde más neutros con negativos que al revés, la proporción de `NEG` sale inflada y ningún intervalo lo advierte. Estimar solo con el oro es insesgado pero impreciso: unas 800 etiquetas repartidas en cinco bancos y cuatro periodos dan intervalos demasiado anchos para comparar bancos.

La **inferencia con predicciones** (PPI) combina las dos fuentes ([Angelopoulos et al., 2023](../05_referencias.md#angelopoulos2023ppi)): la media de las predicciones sobre una muestra grande sin etiqueta da la precisión, y la diferencia media entre la etiqueta humana y la predicción en la muestra con oro corrige el sesgo. Un buen modelo da una corrección pequeña y un intervalo estrecho; uno malo, un intervalo ancho, pero la estimación sigue siendo válida. Se usó **PPI++**, que pondera las predicciones con un λ que minimiza la varianza ([Angelopoulos et al., 2026](../05_referencias.md#angelopoulos2026ppiplus)); con λ = 0 vuelve al estimador del oro solo, de modo que el intervalo no queda, salvo por el ruido en λ, más ancho que el del oro.

La estimación se hizo en **19 celdas de banco × periodo** (hasta 2019, 2020–2022, 2023–2024 y 2025–2026; el Banco Morado no tiene reseñas elegibles antes de 2020), con medias ponderadas por 1/π, λ ajustado por celda entre 0 y 1, intervalos normales al 95 % y totales que combinan las celdas por su tamaño ([métricas de PPI con Gemini](../../analytics/calibration/ppi_v0_gemini_metrics.json)). El oro es el *dev* aleatorio (794 evaluables); el dirigido no entra, porque su selección depende de los modelos.

PPI exige un predictor independiente de las dos muestras ([diseño de calibración, sección 4.1](../../analytics/calibration/calibration_design.md)). Con **Gemini**, la muestra sin etiqueta es la propia plata (99 018 filas evaluables). Con **RoBERTuito** no se puede, porque se entrenó con ella y la reproduce mejor que a textos nuevos; se armó una **muestra nueva** con el diseño de la plata y sin reseñas de la plata ni del oro (99 789 filas y 69 534 textos únicos), se reentrenó con tres semillas guardando los pesos y se predijo ([calibración, sección 3.2](../../analytics/calibration/calibration_report.md)). Medir con los dos predictores es además una prueba del método: si funciona, deben dar la misma cifra y diferir solo en el ancho del intervalo. Las series diarias del portal usan proporciones crudas, porque un día no tiene oro para corregir; los indicadores por banco y periodo usan PPI.

**El *gap* en estrellas.** El *Satisfaction Gap* se define como el **promedio de estrellas menos el puntaje del texto**, con **`NEG` = 1, `NEU` = 3 y `POS` = 5**, estimado con PPI y con intervalo por banco y periodo ([registro de decisión, sección 5](../../analytics/decision_record.md)). Un valor positivo dice que las estrellas son más altas de lo que expresa el texto. La escala pone el texto en las unidades de las estrellas —el mínimo, el centro y el máximo— para que el *gap* se lea directamente en estrellas. Se eligió entre alternativas medidas, no solo argumentadas: un puntaje con probabilidades calibradas, el puntaje de la propuesta original (1 + 4·p(`POS`)) y un factor α que mezclaba estrellas y texto ([calibración, sección 3.5](../../analytics/calibration/calibration_report.md)); la comparación está en la sección 3.2.7. La escala de clases tiene un artefacto conocido que se declara: las reseñas concordantes también aportan (una de 4 estrellas con texto positivo cuenta −1). Por eso el *gap* se acompaña de la matriz de 3 × 3 de estrellas contra texto y de las dos direcciones de la discordancia, texto más negativo y texto más positivo que las estrellas; este desglose responde a una objeción del autor, que no quería suponer de antemano la dirección del sesgo. Por reseña, el portal muestra la clase con sus probabilidades, no un puntaje continuo.

## 3.1.9 Familias de aspectos y tópicos

El sentimiento dice cuántas reseñas se quejan, no de qué. Para eso se probaron dos vías sobre las 703 353 negativas elegibles, con un plan que fijó de antemano hipótesis, métricas y reglas de decisión ([diseño de tópicos](../../analytics/topics/topics_design.md)).

**Las familias.** Una taxonomía cerrada de **11 familias** de problema, asignadas por Gemini con una guía validada: acceso y autenticación, falla general, lentitud, transferencias y pagos, dinero y cargos, productos y cuentas, atención, diseño visual, usabilidad, compatibilidad e instalación, y una de último recurso ([guía de aspectos](../../analytics/eda/eda_aspects_guideline.md)). Es multietiqueta, sin extracción de fragmentos, con dos marcas independientes de la familia: una indica que la queja se atribuye a una actualización y otra, que trata de seguridad o privacidad. La guía se rehízo dos veces; la primera versión tenía una familia que mezclaba diseño y actualizaciones con poco acuerdo. La validación usó tres rondas de calibración entre el autor y Gemini y una muestra de 300 textos que el autor codificó a ciegas dos veces, con al menos 12 horas de separación. Para mantener separadas dos familias se exigieron cuatro condiciones, fijadas antes de codificar: que el autor coincidiera consigo mismo con un κ de 0.70 o más, que coincidiera con Gemini con un κ de 0.60 o más, que la confusión entre ellas fuera menor al 20 % de sus desacuerdos y que cada una tuviera una prevalencia de al menos el 2 % ([diseño de tópicos, sección 6.3](../../analytics/topics/topics_design.md)). Las prevalencias se estimaron con 1 500 extracciones de negativas de la plata en proporción a 1/π. Con la guía vigente, el 24.7 % [22.6, 26.8] de las negativas nombra dos familias o más ([EDA, sección 5.2.1](../../analytics/eda/eda_report.md)): es la proporción que un esquema de tópicos debía recuperar.

**Los tópicos.** La segunda vía descubre temas sin taxonomía con **BERTopic** ([Grootendorst, 2022](../05_referencias.md#grootendorst2022)): *embeddings* de oraciones multilingües de la familia MiniLM ([Reimers y Gurevych, 2019](../05_referencias.md#reimers2019); [Wang et al., 2020](../05_referencias.md#wang2020minilm)), reducción a cinco dimensiones con UMAP ([McInnes et al., 2018](../05_referencias.md#mcinnes2018)), agrupamiento por densidad con HDBSCAN ([Campello et al., 2013](../05_referencias.md#campello2013)) y descripción por c-TF-IDF. El ajuste fue global, sobre las 40 382 negativas únicas de la plata ([tópicos, sección 1](../../analytics/topics/topics_report.md)); el encoder de RoBERTuito, probado como alternativa, colapsó en dos a cinco grupos. Se compararon tres unidades —la reseña, la distribución de tópicos por reseña y las **cláusulas**, fragmentos de una sola idea cortados por puntuación y conectores (63 040 segmentos)— por coherencia (NPMI), diversidad, pureza e información mutua contra las familias, cobertura y F1 por familia. La configuración final usa cláusulas con un tamaño mínimo de grupo de 100.

La **estabilidad entre semillas** se midió de forma explícita, porque un tema que aparece o desaparece con la semilla no puede ser la unidad de un indicador: cada configuración del piloto se ajustó con tres semillas de UMAP y las particiones se compararon con el índice de Rand ajustado ([métricas del piloto de tópicos](../../analytics/topics/topics_pilot_v0_metrics.json)). El autor revisó además 35 tópicos (los 20 de más peso y 15 no alineados con ninguna familia) por su utilidad para producto o ingeniería. Los resultados y el diseño híbrido que se derivó de ellos están en la sección 3.2.8.

## 3.1.10 Escala y monitoreo

**Los *benchmarks*.** El modelo elegido se midió en CPU con 2 000 textos de la muestra de PPI: en el portátil con uno, dos y cuatro hilos y en Cloud Run con 1 vCPU y 2 GiB y con 2 vCPU y 4 GiB, en precisión completa y con cuantización a 8 bits, con y sin ordenar los textos por longitud, registrando textos por segundo, memoria pico y tiempo de carga ([escala, sección 1](../../analytics/scale/scale_report.md)). El efecto de la cuantización se midió en el *dev*. El *backfill* corrió en la T4 de Kaggle con las tres semillas, con un control de acuerdo de clase contra las predicciones previas de la muestra de PPI ([escala, sección 9](../../analytics/scale/scale_report.md)). Las cifras están en la sección 3.2.9.

**La línea base de deriva.** El monitor de *drift* vigila entrada y predicciones sin necesitar etiquetas ([Gama et al., 2014](../05_referencias.md#gama2014)). Con todo el corpus se calcularon hacia atrás series mensuales por banco: palabras medias, textos de una palabra y de más de 60, no predecibles, vocabulario fuera del entrenamiento y proporción de `NEG` según Gemini y según el modelo ([escala, sección 2](../../analytics/scale/scale_report.md)). Cada mes se compara con sus **12 meses previos** (con al menos seis evaluables) con un **z robusto**, con mediana y desviación absoluta de la mediana para que los picos pasados no inflen la referencia ([Leys et al., 2013](../05_referencias.md#leys2013)), y la distribución de la longitud con el **PSI** ([Yurdakul, 2018](../05_referencias.md#yurdakul2018)). Un banco × mes es evaluable con al menos 200 filas.

Los umbrales son la configuración del detector, no apetito de riesgo, y se fijaron por la **tasa histórica de falsas alarmas** ([diseño de escala, sección 4](../../analytics/scale/scale_design.md)). La plantilla aprobada es **z ≥ 4** en las series de entrada y de `NEG` y **PSI ≥ 0.25** en la longitud; con ella, cada serie alerta de 0 a 1.4 meses al año por banco ([registro de decisión, sección 9](../../analytics/decision_record.md)). Los umbrales van por banco, en una política separada de la de revisión humana. El periodo de referencia no es una fecha común: las alertas son mucho más frecuentes en los años de arranque de cada app, así que **un banco entra al monitor cuando tiene 12 meses seguidos con al menos 200 filas** —el Banco Azul en abril de 2016, el Verde en septiembre de 2018, el Gris en octubre de 2018, el Rojo en abril de 2019 y el Morado en diciembre de 2021— ([escala, sección 2](../../analytics/scale/scale_report.md)). Una alerta sube temporalmente la revisión humana solo del banco que alertó.

**Los umbrales del modelo.** La deriva de la entrada no dice si el modelo empeoró; para eso hacen falta etiquetas. Se definieron tres señales, calculadas con lo que ya existía ([escala, sección 8](../../analytics/scale/scale_report.md)):

* **κ trimestral humano**, la señal de reentrenamiento: 300 reseñas aleatorias por trimestre, revisadas a ciegas; se reentrena si el κ cae debajo de **0.89**, el percentil 5 del κ de un modelo sin cambios con 300 revisiones, simulado desde el *dev*. Con 100 revisiones, el ruido taparía una caída de 0.05.
* **Tasa de corrección de la cola de revisión**: aviso si en cuatro semanas supera el **28 %**, el límite superior al 99 % de su línea base (24.9 %).
* **Acuerdo con Gemini** en 500 textos nuevos por semana: aviso si queda debajo del **94 %** durante cuatro semanas, por debajo del mínimo mensual observado en la partición reciente (95.3 %).

Las dos últimas avisan; solo el κ humano dispara el reentrenamiento. Para las familias, al cambiar el modelo o el *prompt* de Gemini se repiten las 300 reseñas codificadas por el autor y se acepta el cambio solo con un acuerdo exacto del 53 % o más y sin familias frecuentes por debajo de su intervalo ([registro de decisión, sección 9](../../analytics/decision_record.md)). Así se cierra el círculo que el capítulo 4 lleva a producción: el oro que midió al modelo se renueva con la revisión humana, y esa revisión decide cuándo el modelo debe cambiar.
