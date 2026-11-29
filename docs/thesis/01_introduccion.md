# 1. Introducción

## 1.1 Contexto

La banca mexicana se usa cada vez más desde el teléfono, y la tienda de aplicaciones se ha vuelto uno de los pocos lugares donde los clientes dicen, sin que nadie se lo pida, qué les funciona y qué no. Una reseña de Google Play trae dos señales: una calificación de una a cinco estrellas y, muchas veces, un texto libre. La calificación es la que se agrega, se grafica y se reporta; el texto, en cambio, es caro de leer a escala y suele quedarse como anécdota.

Este reporte parte de una observación sencilla: **las estrellas no dicen lo mismo que el texto**. Hay clientes que ponen cinco estrellas y escriben una queja concreta (ejemplo sintético: "todo bien, pero desde la actualización no puedo entrar"), y hay otros que ponen una estrella sin queja alguna. A la primera situación la literatura la llama *Obligatory 5-Star*: una calificación alta que se da por hábito, por cortesía o para que la app deje de pedirla, aunque el texto cuente un problema. Si las estrellas se usan como termómetro de la satisfacción, esas quejas escondidas se pierden, y el promedio de estrellas mide algo distinto de lo que expresan los clientes. Este reporte llama *Label Noise Bias* al sesgo que se introduce al tomar las estrellas como etiqueta del sentimiento del texto.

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

El planteamiento original del proyecto, el *App Store Label Noise & Incident Analyzer*, tenía dos metas: medir el sentimiento del texto separado de las estrellas y, con esa medida, detectar y priorizar incidentes (caídas del servicio, fallas de una versión, cambios de una política) a partir de las reseñas. La primera meta es el núcleo de este reporte. La segunda no se alcanzó, y la sección 1.4 explica por qué.

Medir el sentimiento del texto a escala tiene tres dificultades.

1. **No hay una etiqueta verdadera barata.** Las estrellas son la única etiqueta que viene con cada reseña, y son precisamente la etiqueta que se sospecha ruidosa. Una persona puede leer y etiquetar unos cientos de reseñas con cuidado, pero no 2.6 millones. El diseño pedía de 1 000 a 2 000 etiquetas humanas, y el oro final tiene 1 730.
2. **Un modelo de lenguaje grande etiqueta bien, pero cuesta y no es propio.** Un LLM como Gemini puede etiquetar el corpus completo, pero cada texto nuevo tiene un costo, la dependencia de un servicio externo es permanente y sus etiquetas no traen una probabilidad calibrada que permita decidir qué revisar.
3. **Un modelo no es una estimación.** Aunque un clasificador acierte el 95 % de las veces, la proporción de reseñas negativas que se calcula con sus predicciones está sesgada por sus errores, y no trae un intervalo de confianza honesto. Para comparar bancos o periodos hace falta una estimación con intervalo.

A eso se suma la operación: un indicador que se calcula una vez sirve para un artículo, pero un indicador que una organización consulta cada semana necesita inferencia diaria, monitoreo de la calidad del modelo y de los datos, revisión humana de los casos inciertos y documentación de sus límites.

## 1.3 Preguntas de investigación

El reporte responde cuatro preguntas.

* **P1.** ¿Qué tan ruidosas son las estrellas como etiqueta del sentimiento del texto, y en qué dirección?
* **P2.** ¿Un modelo propio y barato, ajustado con etiquetas de un LLM, iguala al LLM frente a un oro humano? ¿Ayuda el aprendizaje robusto al ruido?
* **P3.** ¿Cómo se estima la brecha entre las estrellas y el texto por banco, con intervalos válidos, con un oro de 1 730 etiquetas humanas?
* **P4.** ¿Qué hace falta para operarlo de forma sostenible (revisión humana calibrada, monitoreo de deriva, ciclo de vida del modelo y gobernanza), y por qué no alcanzó para detectar incidentes?

## 1.4 Aporte

Las estrellas de Google Play son una etiqueta ruidosa del sentimiento que expresa el texto. En las cinco apps bancarias del corpus, el **12.5 %** de las reseñas tiene estrellas distintas de su texto, según un oro humano anotado a ciegas ([informe del oro de la segunda ronda, sección 2](../analytics/labeling/gold_v1_report.md)). El ruido no es simétrico: el texto es más negativo que las estrellas en el 10.5 % de las reseñas y más positivo en el 0.9 % ([registro de decisión, sección 5](../analytics/decision_record.md)).

El trabajo mide ese sentimiento por separado con un modelo propio, **RoBERTuito ajustado con la plata de Gemini**, que empata con Gemini en un *test* de una sola evaluación (κ 0.929 contra 0.943, con una diferencia que no es significativa) sin costo por texto ([informe de la competencia de modelos, sección 15](../analytics/sentiment/sentiment_models_v0_report.md)). Con *prediction-powered inference* (PPI), estima la brecha entre las estrellas y el texto por banco con intervalos válidos: en el corpus, las estrellas quedan **0.21 [0.17, 0.24]** por encima de lo que expresa el texto, con un rango de 0.10 a 0.26 entre bancos ([informe de calibración, sección 3.5](../analytics/calibration/calibration_report.md); los valores por banco están en los [resultados del puntaje continuo](../analytics/calibration/tnss_score_v0_metrics.json)).

Después lo opera: calibra el modelo para que una persona revise solo el 10 % de predicciones menos seguras, monitorea la deriva de los datos y la calidad del modelo cada semana, registra y promueve las versiones del modelo, y documenta sus límites en una Model Card, una Data Card y una matriz de riesgos éticos.

En resumen, el aporte tiene dos partes:

1. **Medición.** Un método para separar el sentimiento del texto de las estrellas con pocas etiquetas humanas: un oro anotado a ciegas que mide a las estrellas, al LLM y a los modelos; una plata del LLM que entrena un modelo propio; la calibración y el PPI, que convierten sus predicciones en estimaciones poblacionales con intervalo. Incluye los resultados negativos con el mismo peso que los positivos: el método de aprendizaje robusto al ruido que motivó el proyecto (Delora, que separa las etiquetas limpias de las ruidosas con dos adaptadores LoRA antes de entrenar) resultó peor que un ajuste simple, y los tópicos automáticos no fueron estables entre semillas.
2. **Operación.** Un sistema que extrae y sanitiza las reseñas cada día, predice las nuevas, mide la deriva, envía los casos inciertos a revisión humana, mide al modelo con una muestra revisada a ciegas y expone todo en un portal con roles, sobre Google Cloud y con un costo marginal casi nulo.

**Lo que no se alcanzó.** La detección automática de incidentes requería una metodología propia (series de tiempo por tema y banco, umbrales de anomalía, una lista de incidentes verdaderos para validarlos y, de preferencia, el cruce con redes sociales) que supera el alcance de este trabajo, y el 22 de octubre de 2026 el autor la pasó a trabajo futuro. Lo que se entrega en su lugar es descriptivo: los temas más mencionados por día y por versión de la app, y una comparación exploratoria de ventanas de la señal contra una lista de incidentes de medios ([informe de temas por día y versiones](../analytics/incidents/incidents_report.md)). La sección 3.2.10 discute el resultado y la sección 3.4, el trabajo que queda.

## 1.5 Alcance, límites y consideraciones éticas

* **Datos.** El corpus son reseñas públicas de Google Play, sanitizadas antes de guardarse: los correos, teléfonos, números de cuenta y otros datos personales se reemplazan por marcadores. La sanitización usa expresiones regulares, que no detectan nombres de personas; en una muestra aleatoria de 1 000 reseñas no se encontró ninguno (cota superior del 95 %: 0.3 %) ([informe del oro de la segunda ronda, sección 5](../analytics/labeling/gold_v1_report.md)). El riesgo residual se declara en la [matriz de riesgos éticos](../governance/ethical_fmea_matrix.md).
* **Lo que publica este reporte.** Solo resultados agregados (proporciones, métricas, intervalos) y ejemplos sintéticos. Ningún texto de reseña ni etiqueta individual aparece en el documento, en sus tablas ni en sus figuras.
* **Comparaciones entre bancos.** Los bancos aparecen con seudónimo. Las diferencias entre ellos describen sus reseñas en el periodo del corpus, no la calidad de sus servicios.
* **Fecha.** El campo de fecha de Google Play es el de la última edición de la reseña, no el de su primera publicación, así que las series temporales pueden mover algunas reseñas hacia adelante.
* **Licencia.** El modelo elegido parte de un modelo de *pysentimiento*, cuya licencia permite la investigación pero no el uso comercial. Cabe en un trabajo académico; un uso comercial necesitaría otro punto de partida ([Model Card](../governance/model_card.md)).
* **Foto versionada.** Las cifras de los capítulos 3 y 4 son las del cierre de la experimentación, el 23 de octubre de 2026, y las de la operación al 28 de noviembre de 2026. La operación diaria sigue después de esas fechas, pero este reporte no cambia con ella.

## 1.6 Estructura del documento

* El **capítulo 2** revisa los antecedentes: la incongruencia entre calificación y texto, el aprendizaje con etiquetas ruidosas, los modelos de lenguaje para el español, los LLM como anotadores, la calibración y la clasificación con rechazo, la inferencia con predicciones, los tópicos y la operación de modelos.
* El **capítulo 3** es el análisis: la metodología (3.1), los resultados positivos y negativos (3.2), su discusión (3.3) y las conclusiones con el trabajo futuro (3.4).
* El **capítulo 4** describe el despliegue: el sistema de extracción y sanitización (4.1) y el de MLOps (la práctica de operar modelos de aprendizaje automático en producción) y AIOps (aquí, las señales automáticas que vigilan al modelo y a los datos y avisan a una persona) que opera el modelo (4.2).
* El **capítulo 5** reúne las referencias, y un glosario fija cada término técnico una vez.
