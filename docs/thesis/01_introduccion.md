# 1. Introducción

## 1.1 Contexto

La banca mexicana se usa cada vez más desde el teléfono, y la tienda de aplicaciones se ha vuelto uno de los pocos lugares donde los clientes dicen, sin que nadie se lo pida, qué les funciona y qué no. Una reseña de Google Play contiene dos señales: una calificación de una a cinco estrellas y, muchas veces, un texto libre. La calificación es la que se agrega, se grafica y se reporta, porque es numérica y acompaña a cada reseña; el texto, en cambio, es caro de leer a escala y suele quedarse como anécdota.

Para un banco, esa asimetría tiene consecuencias prácticas. La app es el canal por el que pasan la consulta de saldos, las transferencias, los pagos y buena parte de la relación con el cliente, y una falla en ella se siente de inmediato: un acceso que no funciona después de una actualización, una transferencia que no llega, un cargo que no se reconoce. Las reseñas son públicas, las leen los clientes potenciales antes de instalar la app y pueden llegar poco después de la falla, antes que una encuesta de satisfacción. Las áreas de producto, de experiencia del cliente y de operación las consultan por esas razones. Si lo que se consulta es el promedio de estrellas, la lectura depende de que las estrellas digan lo mismo que el texto.

Este reporte parte de una observación sencilla: **las estrellas no dicen lo mismo que el texto**. Hay clientes que ponen cinco estrellas y escriben una queja concreta (ejemplo sintético: "todo bien, pero desde la actualización no puedo entrar"), y hay otros que ponen una estrella sin queja alguna. La literatura reciente documenta esta incongruencia entre la calificación y el sentimiento del texto en apps de Android, en turismo y en banca móvil de otro país (capítulo 2). [Abaiyan et al. (2026)](05_referencias.md#abaiyan2026) la clasifican en seis patrones según la combinación de estrellas y texto, y este reporte adopta sus nombres tal cual. El ***Polite Inflator*** es la reseña de texto negativo con cuatro o cinco estrellas: la queja que se envuelve en una calificación amable. El ***Obligatory 5-Star*** es la reseña de texto neutro con cuatro o cinco estrellas, la calificación alta que el texto no respalda ni contradice. En las reseñas bancarias, donde el texto rara vez es neutro, el caso que importa es el primero, junto con las reseñas de tres estrellas cuyo texto se queja.

Cuando las estrellas se usan como termómetro de la satisfacción, esas quejas escondidas se pierden, y el promedio mide algo distinto de lo que expresan los clientes. Este reporte llama ***Label Noise Bias*** al sesgo que se introduce al tomar las estrellas como etiqueta del sentimiento del texto. El nombre combina dos ideas. La primera es el ruido de etiquetas (*label noise*): la etiqueta observada, aquí la calificación, no siempre coincide con la verdadera, aquí el sentimiento que el texto expresa. La segunda es el sesgo: si ese ruido va sobre todo en una dirección, deja de compensarse al promediar y desplaza cualquier indicador que se construya con él. Un ruido simétrico solo resta precisión; un ruido dirigido cambia la conclusión. El ***Satisfaction Gap*** es la medida de ese desplazamiento: la brecha entre el promedio de estrellas y el sentimiento del texto expresado en la misma escala, por banco y por periodo (su definición operativa está en la sección 3.1.8).

El problema también interesa a la ciencia de datos más allá de la banca, porque es un caso concreto de una situación frecuente: una etiqueta abundante y barata, que viene con los datos, se usa como verdad aunque mide otra cosa. Las estrellas, los clics, los códigos de cierre de un ticket o las categorías que asigna un sistema heredado comparten esa forma. El caso reúne, además, cuatro preguntas que la literatura trata por separado: cómo aprender cuando las etiquetas son ruidosas ([Northcutt et al., 2021](05_referencias.md#northcutt2021); [Yuan et al., 2025](05_referencias.md#yuan2025delora)); si un modelo de lenguaje grande puede sustituir a la anotación humana y con qué sesgos ([Gilardi et al., 2023](05_referencias.md#gilardi2023)); cómo convertir las predicciones de un modelo en una estimación poblacional con un intervalo de confianza válido ([Angelopoulos et al., 2023](05_referencias.md#angelopoulos2023ppi)); y qué necesita un modelo para seguir midiendo bien cuando los datos cambian ([Sculley et al., 2015](05_referencias.md#sculley2015)). Responderlas sobre un mismo corpus, con las mismas etiquetas humanas, permite ver cómo se condicionan entre sí.

El trabajo se hizo sobre las reseñas de las apps de cinco bancos que operan en México. Para no comparar instituciones por su nombre, cada banco se identifica con un seudónimo fijo que conserva el color de su marca (tabla 1.1).

**Tabla 1.1.** Seudónimos de los bancos del corpus.

| Seudónimo | Color | Reseñas en el corpus |
| :--- | :--- | ---: |
| Banco Azul | Azul | 787 875 |
| Banco Rojo | Rojo | 623 594 |
| Banco Verde | Verde | 590 981 |
| Banco Gris | Gris | 518 393 |
| Banco Morado | Morado | 128 204 |
| **Total** | | **2 649 047** |

*Fuente:* [historia de los resultados, sección 1](../analytics/README.md#1-problema-y-corpus). Las reseñas van de abril de 2011 a octubre de 2026.

<!-- patrocinio -->
**Declaración de patrocinio.** La maestría de la que forma parte este reporte la patrocinó BBVA México, que recibe los beneficios del trabajo. BBVA es uno de los cinco bancos del corpus, y por esa relación se le puede reconocer bajo su seudónimo; se aceptó así. El patrocinador no intervino en las decisiones metodológicas, que tomó el autor y se documentan con su criterio en los informes técnicos del proyecto, ni tuvo acceso a datos distintos de los públicos que se describen en el capítulo 4.
<!-- /patrocinio -->

## 1.2 Planteamiento del problema

El planteamiento original del proyecto, el *App Store Label Noise & Incident Analyzer*, tenía dos metas: medir el sentimiento del texto separado de las estrellas y, con esa medida, detectar y priorizar incidentes (caídas del servicio, fallas de una versión, cambios de una política) a partir de las reseñas. La primera meta es el núcleo de este reporte. La segunda se acotó durante el trabajo a una descripción de los temas por día y por versión, por las razones que da la sección 1.7.

La propuesta inicial preveía resolver la primera meta con un modelo de sentimiento preentrenado como punto de partida y un método de aprendizaje robusto al ruido, Delora, que separa las etiquetas limpias de las ruidosas con dos adaptadores LoRA antes de entrenar ([Yuan et al., 2025](05_referencias.md#yuan2025delora)). La idea era aprender el sentimiento del texto usando las propias estrellas como etiqueta y dejar que el método descartara las que no corresponden. Antes del primer experimento, el planteamiento se revisó para que ningún modelo, método o indicador se diera por definitivo hasta medirlo en el corpus, y para que la calidad y el costo de cada opción se compararan con el mismo protocolo. Esa revisión hizo explícitas tres dificultades que siguen organizando el trabajo.

La primera es que no hay una etiqueta verdadera barata. Las estrellas son la única etiqueta que acompaña a cada reseña, y son precisamente la que se sospecha ruidosa. Una persona puede leer y etiquetar con cuidado unos cientos o unos miles de reseñas, pero no 2.6 millones: el diseño pedía de 1 000 a 2 000 etiquetas humanas, y el oro final, el conjunto de referencia anotado a ciegas por el autor con una guía escrita, tiene 1 730. Con tan pocas etiquetas, cada una tiene que servir para varias cosas a la vez: medir a las estrellas, a los modelos y a las estimaciones.

La segunda es que un modelo de lenguaje grande etiqueta bien, pero cuesta y no es propio. Un LLM como Gemini puede etiquetar el corpus completo, pero cada texto nuevo tiene un costo, la dependencia de un servicio externo es permanente y sus etiquetas no vienen con una probabilidad calibrada que permita decidir qué revisar. Sus errores, además, no son los de una persona, y nada garantiza de antemano que se parezcan a los del oro.

La tercera es que un modelo no es una estimación. Aunque un clasificador acierte casi siempre, la proporción de reseñas negativas que se calcula con sus predicciones hereda el sesgo de sus errores y no incluye un intervalo de confianza que lo refleje. Comparar bancos o periodos con esas proporciones mezcla las diferencias reales con las del modelo. Para decir que un banco tiene más quejas escondidas que otro hace falta una estimación con intervalo, y para que ese intervalo sea válido hace falta un diseño de muestreo con probabilidades de inclusión conocidas.

A esas tres dificultades se suma la operación. Un indicador que se calcula una vez sirve para un artículo, pero uno que una organización consulta cada semana necesita inferencia diaria, monitoreo de la calidad del modelo y de los datos, revisión humana de los casos inciertos, un registro de las versiones del modelo y documentación de sus límites. Sin esas piezas, el indicador se degrada en silencio cuando cambian las apps, el lenguaje de las reseñas o el propio modelo.

## 1.3 Preguntas de investigación

El reporte responde cuatro preguntas.

* **P1.** ¿Qué tan ruidosas son las estrellas como etiqueta del sentimiento del texto, y en qué dirección?
* **P2.** ¿Un modelo propio y barato, ajustado con etiquetas de un LLM, iguala al LLM frente a un oro humano? ¿Ayuda el aprendizaje robusto al ruido?
* **P3.** ¿Cómo se estima la brecha entre las estrellas y el texto por banco, con intervalos válidos, con un oro de 1 730 etiquetas humanas?
* **P4.** ¿Qué hace falta para operarlo de forma sostenible (revisión humana calibrada, monitoreo de deriva, ciclo de vida del modelo y gobernanza), y por qué no alcanzó para detectar incidentes?

P1 dimensiona el problema: si las estrellas fueran una etiqueta fiel, el resto del trabajo sobraría. P2 y P3 corresponden a las dos mitades de la medición, la clasificación de cada reseña y la estimación del agregado. P4 corresponde a la operación y a la meta original que no se alcanzó.

## 1.4 Objetivos

El **objetivo general** es medir el sentimiento del texto de las reseñas de apps bancarias mexicanas por separado de las estrellas, estimar con intervalos válidos la brecha entre ambos por banco y periodo, y operar esa medición de forma sostenible.

Los **objetivos específicos** son cinco:

1. cuantificar el ruido de las estrellas, en magnitud y en dirección, frente a un oro humano anotado a ciegas;
2. comparar modelos de sentimiento de costo creciente, desde las propias estrellas hasta el LLM, con un mismo protocolo y un *test* de una sola evaluación;
3. estimar el *Satisfaction Gap* por banco con *prediction-powered inference* (PPI) e intervalos válidos;
4. desplegar la medición con revisión humana, monitoreo de deriva, registro de modelos y documentación de gobernanza;
5. explorar las familias de problemas y los tópicos de las reseñas negativas, y su relación con los incidentes.

Los tres primeros responden a P1, P2 y P3; el cuarto y el quinto, a P4. El quinto es lo que queda de la segunda meta del planteamiento original, y se formula como exploración porque la detección de incidentes no se pudo validar (sección 1.7).

## 1.5 Hipótesis

Las hipótesis se fijaron antes de los experimentos de este reporte. H1 y H3 vienen del planteamiento original; H2 y H4 se agregaron en la revisión del 15 de octubre de 2026. Se presentan todas, incluidas las que el trabajo no confirmó, porque fijarlas antes de mirar los datos es lo que permite contrastarlas.

* **H1. Las estrellas sobreestiman el sentimiento del texto.** El *Satisfaction Gap*, definido como el promedio de estrellas menos el puntaje del texto, es positivo en los cinco bancos. Es la premisa del planteamiento original, la que le da nombre: si existe el *Label Noise Bias* tal como se describió en la sección 1.1, el ruido de las estrellas va sobre todo hacia arriba, con más quejas escondidas en calificaciones altas o intermedias que elogios escondidos en calificaciones bajas. La propuesta original esperaba, además, diferencias grandes entre los bancos.
* **H2. Un modelo propio ajustado con etiquetas de un LLM no es significativamente peor que el LLM frente al oro.** Se formuló al revisar el planteamiento, antes del primer experimento, el 15 de octubre de 2026, cuando se incorporó la estrategia de oro y plata: el LLM etiqueta una muestra grande, la plata, y un modelo propio aprende de ella. La propuesta inicial no contemplaba un LLM. La hipótesis se contrasta con la regla de decisión que se fijó antes de evaluar el *test* (sección 3.1.6).
* **H3. El aprendizaje robusto al ruido mejora a un ajuste simple.** Es la hipótesis metodológica del planteamiento original, que ponía a Delora en el centro de la solución. En su forma inicial, el método aprendería a partir de las estrellas; con la revisión del 15 de octubre, se comparó con el mismo protocolo que los demás candidatos y con la condición de superar claramente a los métodos baratos para adoptarse.
* **H4. PPI da intervalos más estrechos que el oro solo, con cobertura válida.** Tampoco estaba en la propuesta inicial: PPI se incorporó en la misma revisión del 15 de octubre, como el método para pasar de las predicciones a cifras poblacionales con el bloque aleatorio del oro. La validez de la cobertura es una propiedad del método bajo sus supuestos ([Angelopoulos et al., 2023](05_referencias.md#angelopoulos2023ppi)), que el diseño tiene que respetar: probabilidades de inclusión conocidas y un predictor independiente de las muestras con las que se estima. La ganancia de precisión, en cambio, depende de qué tan bueno sea el predictor, y es lo que la hipótesis pone a prueba.

H1 se contrasta en las secciones 3.2.2 y 3.2.8; H2, en la 3.2.6; H3, en la 3.2.5; y H4, en la 3.2.8. La discusión (sección 3.3) interpreta el resultado de cada una, y las conclusiones (sección 3.4) dicen cuáles se confirmaron.

## 1.6 Aporte

El aporte tiene dos partes, que corresponden a las dos mitades del objetivo general.

La primera es un **método de medición** para separar el sentimiento del texto de las estrellas con pocas etiquetas humanas. Un oro anotado a ciegas mide a las estrellas, al LLM y a los modelos con la misma vara. Una plata del LLM entrena un modelo propio, que se puede ejecutar sin costo por texto y cuyas probabilidades se pueden calibrar. La calibración permite decidir qué predicciones revisa una persona, y PPI convierte las predicciones en estimaciones poblacionales con intervalo. El método incluye los resultados negativos con el mismo peso que los positivos: la comparación de modelos fue completa, con los mismos criterios para el método que motivó el proyecto que para los demás, y los tópicos automáticos se sometieron a una prueba de estabilidad entre semillas.

La segunda es un **sistema de operación** que sostiene esa medición: extrae y sanitiza las reseñas cada día, predice las nuevas, mide la deriva de los datos y de las predicciones, envía los casos inciertos a revisión humana, mide al modelo con una muestra revisada a ciegas, registra y promueve las versiones del modelo y expone todo en un portal con roles, sobre Google Cloud. La documentación de sus límites (una Model Card, una Data Card y una matriz de riesgos éticos) forma parte del sistema.

Las cifras de cada parte se presentan en el capítulo 3, y el sistema, en el capítulo 4. Lo que el trabajo no alcanzó se declara en la sección siguiente.

## 1.7 Alcance, límites y consideraciones éticas

El alcance se acotó en un punto respecto del planteamiento original. La detección automática de incidentes requería una metodología propia: series de tiempo por tema y banco, umbrales de anomalía, una lista de incidentes verdaderos con sus fechas para validarlos y, de preferencia, el cruce con redes sociales. Eso superaba el alcance de este trabajo, y el 22 de octubre de 2026 el autor la pasó a trabajo futuro. En su lugar se entrega una descripción: los temas más mencionados por día y por versión de la app, y una comparación exploratoria de ventanas de la señal contra una lista de incidentes reportados por medios ([informe de temas por día y versiones](../analytics/incidents/incidents_report.md)). La sección 3.2.11 presenta el resultado y la sección 3.4, el trabajo que queda.

El corpus son reseñas públicas de Google Play, sanitizadas antes de guardarse: los correos, teléfonos, números de cuenta y otros datos personales se reemplazan por marcadores. La sanitización usa expresiones regulares, que no detectan nombres de personas. Por eso se buscaron nombres al anotar el bloque aleatorio del oro, y en sus 1 000 reseñas no apareció ninguno ([informe del oro de la segunda ronda, sección 5](../analytics/labeling/gold_v1_report.md)), y el riesgo residual se declara en la [matriz de riesgos éticos](../governance/ethical_fmea_matrix.md). Para el etiquetado con Gemini el texto no sale de Google Cloud, porque Gemini se usa a través de Vertex AI en el mismo proyecto. Solo el entrenamiento y las predicciones del histórico en GPU sacaron temporalmente el texto sanitizado a un *dataset* privado de Kaggle, como riesgo declarado y aceptado (secciones 3.1.2 y 4.2.2).

El reporte publica solo resultados agregados (proporciones, métricas e intervalos) y ejemplos sintéticos, marcados como tales. Ningún texto de reseña ni etiqueta individual aparece en el documento, en sus tablas ni en sus figuras. Los bancos aparecen con seudónimo, y las diferencias entre ellos describen sus reseñas en el periodo del corpus, no la calidad de sus servicios. Una brecha mayor en un banco puede deberse a quién escribe reseñas en su app, a cómo y cuándo la app pide la calificación o a la mezcla de versiones en el periodo, y no solo a lo que viven sus clientes.

Hay tres límites de los datos y del modelo que conviene tener presentes desde el inicio. El campo de fecha de Google Play es el de la última edición de la reseña, no el de su primera publicación, así que las series temporales pueden mover algunas reseñas hacia adelante. El sentimiento del texto que mide el trabajo es el que define la guía de anotación, que manda a la clase negativa toda reseña con una queja concreta aunque el tono sea amable; es una decisión de diseño, coherente con el propósito de encontrar las quejas que esconden las estrellas, y se discute como amenaza a la validez en la sección 3.3.7. El modelo elegido parte de un modelo de *pysentimiento*, cuya licencia permite la investigación pero no el uso comercial; cabe en un trabajo académico, pero un uso comercial necesitaría otro punto de partida ([Model Card](../governance/model_card.md)).

Las cifras del capítulo 3 son las del cierre de la experimentación, el 23 de octubre de 2026, y las del capítulo 4, las de la operación al 28 de noviembre de 2026. La operación diaria continúa después de esas fechas, pero este reporte describe el estado a esos cortes; la única excepción es una actualización del 30 de noviembre, señalada en el capítulo 4, con el primer κ trimestral.

## 1.8 Estructura del reporte

El **capítulo 2** revisa los antecedentes: la incongruencia entre calificación y texto, el aprendizaje con etiquetas ruidosas, los modelos de lenguaje para el español, los LLM como anotadores, la calibración y la clasificación con rechazo, la inferencia con predicciones, los tópicos y la operación de modelos. Cierra con el hueco que cubre el trabajo.

El **capítulo 3** es el análisis. La metodología (sección 3.1) describe el corpus, las reglas de elegibilidad, el etiquetado, los modelos candidatos, la calibración, la estimación con PPI y el análisis de temas. Los resultados (sección 3.2) presentan lo que se midió, positivo y negativo, y contrastan las hipótesis. La discusión (sección 3.3) los compara con la literatura y declara las amenazas a la validez, y las conclusiones (sección 3.4) responden las preguntas de investigación y proponen el trabajo futuro.

El **capítulo 4** describe el despliegue: el sistema de extracción y sanitización (sección 4.1) y el de MLOps y AIOps (sección 4.2). MLOps es la práctica de operar modelos de aprendizaje automático en producción; AIOps, en el sentido acotado de este reporte, son las señales automáticas que vigilan al modelo y a los datos y avisan a una persona.

El **capítulo 5** reúne las referencias. Dos apéndices completan el reporte: el [apéndice A](apendices/a_lecciones_operacion.md) reúne las lecciones de la operación, los incidentes de la puesta en marcha y lo que cambiaron en el diseño, y el [apéndice B](apendices/b_reproducibilidad.md) enlaza los artefactos (métricas, código y configuración) que respaldan cada cifra. Un [glosario](glosario.md) fija cada término técnico una vez.
