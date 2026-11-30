# Glosario

Cada término se define una vez. Los términos técnicos que no tienen traducción establecida se dejan en inglés y en cursiva.

| Término | Definición |
| :--- | :--- |
| **AIOps** | Aquí, en un sentido acotado: las señales automáticas que vigilan la calidad del modelo y de los datos y avisan a una persona. |
| **Anclaje** | Efecto por el que una persona que ve una etiqueta propuesta tiende a aceptarla. Aquí, ver la propuesta de Gemini subió el acuerdo en 7 puntos; por eso el oro se anota a ciegas y la muestra que mide al modelo en operación se revisa a ciegas. |
| **AURC** (*area under the risk-coverage curve*) | Área bajo la curva de cobertura y riesgo: el error medio entre lo aceptado a lo largo de todas las coberturas. Menor es mejor. |
| ***Backfill*** | Predicción de todo el histórico de reseñas de una sola vez, al desplegar o al promover un modelo nuevo. Se distingue del *delta*. |
| **Banco Azul, Verde, Rojo, Morado y Gris** | Seudónimos fijos de los cinco bancos del corpus. Cada uno conserva el color de su marca. |
| ***Bootstrap*** | Remuestreo con reemplazo para estimar la variabilidad de una métrica. Aquí se usa estratificado y pareado (los dos modelos sobre las mismas réplicas) para comparar modelos. |
| **Brecha neta ordinal** | Promedio, entre reseñas, de la diferencia entre la clase del texto y la de las estrellas en una escala de −2 a +2. Es negativa cuando el texto es, en promedio, más negativo que las estrellas. |
| **CAS** (*compare-and-swap*) | Escritura condicional que solo se aplica si el estado no cambió desde que se leyó. Evita que dos ejecuciones pisen el mismo estado. |
| **Clase del texto** | El sentimiento que expresa el texto de una reseña: `NEG` (negativo), `NEU` (neutro) o `POS` (positivo). `NO_EVALUABLE` marca el texto que no se puede juzgar. |
| **Clasificación selectiva** | Clasificación con opción de abstenerse: el modelo solo decide cuando su confianza supera un umbral, y lo demás va a una persona. |
| **Cláusula** | Fragmento de una reseña que expresa una sola idea. Es la unidad de los tópicos. |
| **Cloud Run Job** | Tarea de GCP que corre un contenedor hasta terminar, sin servir peticiones. La sanitización, el *delta* y la carga histórica de reseñas son Jobs; la ingesta diaria es un servicio de Cloud Run. |
| ***Cockpit*** | El tablero de agregados del portal: vistas diaria, de evolución, de tópicos, del *gap* en estrellas y por versión de la app. |
| ***Confident learning*** | Familia de métodos que estima qué etiquetas observadas son erróneas a partir de las probabilidades de un modelo. |
| **Corrección *forward* y *backward*** | Corrección de la pérdida con una matriz de transición entre la etiqueta verdadera y la observada: hacia adelante, se multiplican las probabilidades del modelo por la matriz; hacia atrás, se corrige la pérdida con su inversa. |
| ***Coverage*** (cobertura) | Fracción de las predicciones que se aceptan sin revisión humana. Con una cobertura del 90 %, la persona revisa el 10 % menos seguro. |
| **c-TF-IDF** | Variante de TF-IDF de BERTopic que trata cada tópico como un documento, para obtener las palabras que mejor lo distinguen. |
| **Cuantización int8** | Representar los pesos del modelo con enteros de 8 bits en lugar de números de 32 bits, para inferir más rápido en CPU. |
| **Curva de cobertura y riesgo** | El error entre las predicciones aceptadas (riesgo) para cada cobertura posible. Sirve para fijar el umbral de la revisión humana. |
| ***Dead-letter queue*** | Cola donde terminan los mensajes que fallaron varias veces, para revisarlos sin bloquear a los demás. |
| **Delora** | Método de aprendizaje con etiquetas ruidosas que separa las muestras limpias de las ruidosas con dos adaptadores LoRA y después entrena con las limpias. Motivó el proyecto y se descartó. |
| ***Delta*** | La predicción diaria de las reseñas nuevas. |
| **Destilación** | Entrenar un modelo pequeño (el alumno) con las salidas de uno más grande (el maestro). Aquí, RoBERTuito aprende de las etiquetas de Gemini. |
| ***Dev*** **aleatorio y** ***dev*** **dirigido** | Las dos particiones de desarrollo del oro: la aleatoria, que representa al corpus y sirve para comparar modelos y fijar umbrales, y la dirigida, que sobrerrepresenta casos difíciles y nunca se usa para cifras poblacionales. |
| ***Drift*** (deriva) | Cambio en la distribución de los datos de entrada o de las predicciones respecto de un periodo de referencia. |
| **ECE** (*expected calibration error*) | Diferencia media, ponderada por el número de casos, entre la confianza del modelo y su exactitud, en grupos de predicciones con una confianza parecida. Un modelo calibrado tiene un ECE cercano a 0. |
| **Efecto de diseño de Kish** | Cuánto crece la varianza de una estimación por usar pesos desiguales en la muestra, respecto de una muestra aleatoria simple del mismo tamaño. |
| **Elegibilidad** | Reglas deterministas que dicen, por tarea, si una reseña entra al modelo, se resuelve con el léxico o se excluye, siempre con un código de motivo. |
| ***Fail-closed*** | Comportamiento que, ante un error, niega en lugar de permitir (por ejemplo, un permiso que no se puede comprobar). |
| **Familia de aspectos** | Una de las 11 categorías de problema con las que se codifican las reseñas negativas (por ejemplo, acceso, transferencias o atención). Las asigna Gemini con una guía validada. |
| ***Free tier*** | La cuota gratuita de los servicios de GCP, dentro de la cual se diseñó el sistema. |
| **HITL** (*human in the loop*) | Revisión humana dentro del flujo: la persona revisa las predicciones menos seguras y sus decisiones vuelven al sistema. |
| **IAP** (*Identity-Aware Proxy*) | Servicio de GCP que exige identidad y rol antes de dejar pasar a una aplicación. |
| **IC** | Intervalo de confianza. En este reporte es del 95 %, salvo donde se indica otro nivel. |
| **Incongruencia en los extremos** | Una reseña de 1 o 2 estrellas cuyo texto es positivo, o una de 4 o 5 estrellas cuyo texto es negativo. |
| **Índice de Rand ajustado** (ARI) | Acuerdo entre dos particiones de los mismos elementos, corregido por el azar. Vale 1 si son idénticas y cerca de 0 si coinciden como al azar. Aquí mide la estabilidad de los tópicos entre semillas. |
| **κ de Cohen** | Acuerdo entre dos clasificaciones, corregido por el acuerdo esperado al azar. Vale 1 con acuerdo perfecto y 0 con acuerdo de azar. |
| ***Label Noise Bias*** | El sesgo que se introduce al tomar las estrellas como etiqueta del sentimiento del texto. Es el término paraguas del reporte; sus casos se nombran con la taxonomía de Abaiyan et al. (*Polite Inflator*, *Obligatory 5-Star*). |
| ***Label smoothing*** | Técnica de entrenamiento que reparte una pequeña parte de la probabilidad de la etiqueta entre las demás clases. |
| ***Lease*** | Reserva temporal de un trabajo por una sola ejecución; vence si la ejecución muere, para que otra pueda retomarlo. |
| ***Ledger*** **de recibos** | Registro de cada lote procesado, que permite saber qué se cargó y repetir sin duplicar. |
| **Léxico determinista** | Lista de 151 formas de una sola palabra, con su clase, que resuelve las reseñas de una palabra sin modelo. |
| **LLM** (*large language model*) | Modelo de lenguaje grande. Aquí, Gemini Flash en Vertex AI. |
| **LoRA** (*low-rank adaptation*) | Ajuste de un modelo preentrenado que aprende solo matrices de rango bajo sobre los pesos congelados. |
| **Marcas de actualización y de seguridad** | Marcas independientes de las familias: la primera dice que la queja se refiere a una actualización de la app y la segunda, a la seguridad o la privacidad. |
| **MLOps** | La práctica de operar modelos de aprendizaje automático en producción: inferencia, monitoreo, ciclo de vida y documentación. |
| **Modo ciego** | Revisión humana en la que no se muestra la predicción del modelo ni su explicación, para no anclar al revisor. |
| **NPMI** | Información mutua puntual normalizada entre las palabras de un tópico: una medida de su coherencia. |
| ***Obligatory 5-Star*** | En la taxonomía de Abaiyan et al., reseña con 4 o 5 estrellas y texto neutro. En este corpus es poco frecuente, porque el texto neutro es cerca del 3 % de las reseñas. |
| **Oclusión** | Explicación de una predicción que quita cada palabra del texto y mide cuánto cambia la probabilidad de la clase. |
| **Oro** (*gold labels*) | Etiquetas humanas, anotadas a ciegas con una guía, que se usan para medir. Nunca se usan para entrenar. |
| **Plata** (*silver labels*) | Etiquetas de Gemini sobre una muestra grande del corpus, que se usan para entrenar. |
| ***Polite Inflator*** | En la taxonomía de Abaiyan et al., reseña con estrellas altas y texto negativo: la queja va acompañada de una calificación generosa. Es uno de los casos de la dirección dominante del ruido en este corpus, en la que el texto es más negativo que las estrellas. |
| **PPI** (*prediction-powered inference*) | Inferencia que combina muchas predicciones de un modelo con pocas etiquetas humanas, y corrige el sesgo del modelo con la diferencia medida en las etiquetas humanas. Da intervalos de confianza válidos. PPI++ ajusta con los datos un peso λ sobre las predicciones, para no perder precisión cuando el modelo es malo (sección 3.1.8). |
| **Presupuesto de días marcados** | En la señal de incidentes, la fracción máxima de días en que se permite alertar; fija el umbral de cada banco. |
| **Probabilidad de inclusión** (π) | La probabilidad que tenía una reseña de entrar a la muestra. Las estimaciones poblacionales ponderan cada reseña por 1/π. |
| **PSI** (*population stability index*) | Medida de cuánto cambió una distribución discretizada entre dos periodos. |
| ***Quality gates*** | Comprobaciones automáticas que debe pasar el código antes de integrarse (estilo, tipos, seguridad y pruebas). |
| **RCE** (*reversed cross-entropy*) | Entropía cruzada invertida: una pérdida robusta al ruido. Delora la usa para las reseñas que su detector marca como ruidosas, re-etiquetadas con la plata. |
| **Rectificador** | En PPI, el término que corrige el sesgo del modelo con la diferencia entre la etiqueta humana y la predicción en el oro. |
| ***Replay*** | Volver a procesar datos ya guardados (por ejemplo, desde GCS) sin volver a extraerlos de la fuente. |
| ***Representation erasure*** | Explicar una predicción borrando partes de la entrada y midiendo cuánto cambia la salida. La oclusión es un caso. |
| ***Re-scoring*** | Volver a predecir todo el histórico con un modelo nuevo antes de promoverlo. |
| **RoBERTuito** | Modelo RoBERTa preentrenado con tuits en español. El modelo elegido es "RoBERTuito ajustado con la plata de Gemini". |
| ***Rollback*** (regreso) | Volver a la versión anterior del modelo moviendo el alias del registro. |
| **Sanitización** | La sustitución de datos personales del texto (correos, teléfonos, cuentas…) por marcadores, antes de guardar la reseña. |
| ***Satisfaction Gap*** | Aquí, el *gap* en estrellas: el promedio de estrellas menos el puntaje del texto (`NEG` = 1, `NEU` = 3, `POS` = 5), estimado con PPI por banco y periodo. Un valor positivo dice que las estrellas son más altas de lo que expresa el texto. |
| **TDS** (*trusted data source*) | La tabla de BigQuery con las reseñas sanitizadas, que es la fuente de todo el análisis. |
| ***Temperature scaling*** | Calibración que divide los *logits* del modelo entre una temperatura T aprendida en datos de validación. No cambia la clase predicha. |
| ***Test*** **de una sola evaluación** | La partición del oro que se reservó y se evaluó una sola vez, con la regla de decisión fijada antes de mirarla. |
| **TF-IDF** | Representación de un texto que da más peso a las palabras frecuentes en él y poco comunes en el resto de los textos. |
| **Tópico** | Grupo de cláusulas parecidas que encuentra BERTopic. Es la capa de detalle, curada, debajo de las familias. |
| ***Vector scaling*** | En Guo et al., calibración que aprende un factor de escala y un sesgo por clase sobre los *logits* ($w_k z_k + b_k$). Aquí se usó una variante restringida, con una sola temperatura más un sesgo por clase; a diferencia del *temperature scaling*, puede cambiar la clase predicha. |
| ***Voice of the customer*** | La opinión de los clientes en sus propias palabras, como fuente de información para la organización. |
| **Workload Identity Federation** | Mecanismo que permite a la CI autenticarse en GCP sin llaves de larga duración. |
| **z robusto** | Puntaje z calculado con la mediana y la desviación absoluta de la mediana (MAD) en lugar de la media y la desviación estándar, para que los picos pasados no inflen la referencia. |
