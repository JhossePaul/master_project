# Model Card: RoBERTuito ajustado con la plata de Gemini para el sentimiento de reseñas bancarias

* **Versión:** 0.3 (2026-11-30).
  * **0.2:** el modelo en producción (registro, delta diario, reentrenamiento, *re-scoring*, promoción y monitoreo), su uso en el portal y los límites revisados.
  * **0.1** (2026-10-22): primera versión, con la competencia de modelos, la calibración y la evaluación en el oro *test*.
* **Formato:** sigue *Model Cards for Model Reporting* (Mitchell et al., 2019); ver [`references.md`](references.md).
* **Fuentes:**
  * [competencia de modelos y evaluación en el oro *test*](../analytics/sentiment/sentiment_models_v0_report.md) (secciones 12 a 15);
  * [calibración y revisión humana](../analytics/calibration/calibration_report.md);
  * [escala y monitoreo](../analytics/scale/scale_report.md);
  * [temas por día y validación con una semana real](../analytics/incidents/incidents_report.md);
  * [registro de decisión](../analytics/decision_record.md) y [contrato de las salidas](../contracts/analytics_outputs_v3.md);
  * [Data Card](data_card.md) y [FMEA](ethical_fmea_matrix.md).

## 1. Detalles del modelo

| Campo | Valor |
| :--- | :--- |
| Nombre y versión | `robertuito_sentiment_v1`, el modelo promovido en producción: semilla 1 de la competencia de modelos (decisión del autor, 2026-10-22). Hay un candidato reentrenado, `robertuito_sentiment_v2`, sin promover (sección 6) |
| Tarea | Clasificar el sentimiento del **texto** de una reseña en `NEG`, `NEU` o `POS`, separado de las estrellas |
| Arquitectura | `pysentimiento/robertuito-sentiment-analysis` (RoBERTa de 109 M de parámetros, preentrenado con tuits en español) con todos los pesos ajustados |
| Entrenamiento | Etiquetas de la plata: Gemini `gemini-3.6-flash` con `prompt_v3` sobre 63 415 textos únicos, sin `NA` ni reseñas del oro. 2 épocas, AdamW con lr 2e−5, lote 32 y fp16, en una T4 de Kaggle (~6 min). Época elegida con un 5 % de validación agrupada por texto |
| Entrada | `texto_sanitizado` con el preprocesamiento de `pysentimiento` y hasta 128 *tokens* (cubre el 99.8–99.9 % de los textos) |
| Calibración | *Temperature scaling* con T = 1.68, ajustada en el oro *dev* aleatorio. No cambia la clase predicha |
| Reglas previas | `eligibility_rules_v1`: las reseñas de una palabra cubiertas por el léxico se etiquetan por regla (`RULE_BASED`), sin el modelo; las vacías, sin contenido o fuera de rango se excluyen ([reglas](../analytics/eda/eligibility_rules.md)) |
| Pesos | fp16, 218 MB, fuera de git, en el bucket privado del proyecto y registrados en Vertex AI Model Registry |
| Otras alternativas | Gemini como clasificador (referencia de la sección 3). El método Delora de detección de etiquetas ruidosas se probó y quedó como resultado negativo: peor y más caro que este modelo (κ 0.866 en el oro *dev*; [competencia, sección 13](../analytics/sentiment/sentiment_models_v0_report.md)) |
| Autor | El autor del proyecto, como trabajo académico independiente de los bancos |
| Licencia | **Solo uso no comercial e investigación**, heredada del checkpoint de `pysentimiento` y de TASS |

## 2. Usos

### 2.1 Previstos y fuera de alcance

* **Previstos:**
  * estimar el sentimiento real frente a las estrellas, por banco y periodo, con intervalos (*gap* en estrellas con *prediction-powered inference*, PPI);
  * marcar las reseñas negativas que entran a familias y tópicos;
  * ordenar la cola de revisión humana por confianza.
* **Fuera de alcance:**
  * uso comercial (licencia);
  * decisiones sobre una persona: el modelo describe reseñas públicas, no clientes;
  * otros idiomas, otras tiendas (el corpus es solo de Google Play) u otros dominios distintos de la banca móvil en México;
  * tomar la etiqueta de una sola reseña como verdad sin revisión, en los casos de baja confianza.

### 2.2 En el portal

El portal está desplegado en dev, privado, detrás de Identity-Aware Proxy y con cuatro roles ([acceso](data_card.md#6-distribución-y-acceso)).

* **Revisión humana por cobertura:** la política de riesgo vigente acepta sin revisión el 90 % más seguro. El resto (~10 %) se marca para revisión. La cobertura es un parámetro configurable y versionado; el tope semanal, la subida automática por una alerta de deriva y la doble revisión entre personas están apagados.
* **Muestra a ciegas:** cada trimestre, 300 reseñas al azar se revisan sin ver la predicción. La doble revisión y todo caso que pueda entrar al oro también van a ciegas.
  * El modo ciego lo garantiza la pantalla de revisión, no los permisos: quien además tiene el rol de analista puede ver la predicción en el Explorador. Hoy el autor tiene los dos roles.
* **Dónde se etiqueta:** la pantalla de revisión está desplegada, pero al autor le resultó inoperable para etiquetar. El 2026-11-28 decidió etiquetar en una app local de Streamlit sobre la misma cola de BigQuery. A esta versión de la tarjeta esa app **está en construcción**; su riesgo está en la [FMEA, texto en la laptop del autor](ethical_fmea_matrix.md#matriz).
* **Explicación por palabras (oclusión):** quita una palabra a la vez y mide cuánto cambian las tres probabilidades calibradas, así que indica hacia qué clase empuja cada palabra.
  * Se muestra **solo en el Explorador**, al rol de analista, con el texto fijo "Indica qué palabras movieron la predicción del modelo; no es la causa técnica del fallo".
  * **Nunca** aparece en la pantalla de revisión, para no anclar al revisor. El delta la precalcula para los casos en cola, pero esa pantalla no la lee.
  * Se calcula dentro de GCP y guarda posiciones y cambios de probabilidad, no palabras. El servicio en línea acepta hasta 128 palabras.
* **Términos:** *Label Noise Bias* es el sesgo de tomar las estrellas como etiqueta del sentimiento del texto (12.5 % de filas elegibles con estrellas distintas del oro). Sus casos siguen la taxonomía de Abaiyan et al.: *Polite Inflator*, texto negativo con estrellas altas, y *Obligatory 5-Star*, texto neutro con 4 o 5 estrellas.
* ***Gap* en estrellas:** el promedio de estrellas menos el puntaje del texto (`NEG` = 1, `NEU` = 3, `POS` = 5), por banco y mes. Se muestra la estimación con PPI y su intervalo junto a la versión cruda. La corrección usa todo el oro *dev* de cada banco y se aplica a cada mes: supone que el sesgo del modelo es estable en el tiempo.
* **Temas por día:** las familias y los tópicos de las negativas son una descripción; no detectan incidentes.

## 3. Métricas

**Oro *test*** (594 reseñas aleatorias, anotadas a ciegas; evaluado una sola vez, antes del despliegue):

| Métrica | Semilla 1 (producción) | Media de 3 semillas | Gemini (referencia) |
| :--- | :---: | :---: | :---: |
| κ de Cohen (IC 95 %) | 0.929 (0.901–0.955) | 0.929 | 0.943 (0.917–0.966) |
| κ ponderado por diseño | 0.927 | 0.927 | 0.942 |
| F1 `NEG` / `NEU` / `POS` | 0.970 / 0.629 / 0.978 | — | 0.979 / 0.718 / 0.981 |
| Recall / precisión de `NEG` | 0.976 / 0.963 | 0.975 / 0.964 | 0.981 / 0.977 |
| ECE sin calibrar → calibrado | 0.029 → 0.014 | — | — |

* **Gemini menos este modelo en κ:** +0.014 [−0.010, 0.037] con la semilla 1. No es significativo en ninguna semilla, y tampoco hay diferencia significativa en `NEG`. Con la regla aprobada antes de mirar el *test*, se eligió RoBERTuito por costo y por no depender de un servicio externo.
* **Contra las estrellas como etiqueta:** κ 0.68 y recall de `NEG` 66 % en el *dev*. Las estrellas esconden una de cada tres quejas; el modelo pierde el 2.4 % en el *test* (5 de 212).
* **Casos difíciles** (*dev* dirigido, n = 297): κ 0.63, contra 0.61 de Gemini.
* **Entre personas:** κ 0.81–0.87 con un segundo anotador (100 reseñas). Diferencias de ~0.02 entre los mejores modelos quedan por debajo de ese ruido.
* **Por banco:** contra la plata en una muestra reservada de textos nuevos, κ de 0.92 a 0.97. No hay oro suficiente para medirlo contra humanos por banco.
* **Revisión humana** (curva de cobertura y riesgo, oro *dev*): con 90 % de cobertura se revisa el ~10 % menos seguro (~350 textos por semana). El error entre lo que se acepta sin revisión es 0.42 % [0.03, 1.06], la revisión atrapa el 87 % de los errores y una de cada cuatro reseñas revisadas (24.9 %) necesita corrección.
  * La curva sale un poco optimista: se mide con el mismo oro *dev* con que se ajusta la temperatura.
* **Validación con una semana real** (2026-10-23; revisión del autor a ciegas de la cola del 2026-10-05 al 11): con el umbral del 90 % del *dev*, la cobertura real fue 86.4 % (cola de 387 textos, no ~350). La tasa de corrección fue **18.3 % [14.6, 22.6]** en 356 evaluables, menor que la esperada; el 8.0 % de la cola fue no evaluable. Los errores se concentran en lo predicho `POS` (33 % corregido, casi siempre a `NEG`: elogios con una queja), y lo predicho `NEG` casi no se corrige (5 %). Revisar la cola tomó ~80 min activos (mediana de 7 s por reseña).

**Costo de operación:**

* **En los experimentos:** una T4 procesa ~4 000 textos/s (histórico de 1 429 675 textos únicos en ~6 min por semilla); Cloud Run de 1 vCPU en fp32, 22.6 textos/s.
* **En dev:** el delta diario del 2026-10-26 (556 reseñas nuevas, con familias, embeddings y tópicos) tardó 6 min 44 s con un pico de 1 880 MiB; el *re-scoring* del histórico con un candidato (2 655 705 filas), 22 min 30 s; un reentrenamiento completo, 29 min y ~$0.91 de Gemini.

## 4. Datos de evaluación y de entrenamiento

* **Oro:** 1 700 reseñas anotadas por el autor (400 de `gold_v0_r2` y 1 300 de `gold_v1`, con la guía de sentimiento `v2`, vigente `v2.2`), divididas en *dev* (799 aleatorias y 300 dirigidas; 794 y 297 evaluables) y *test* (601 aleatorias, 594 evaluables). Las aleatorias tienen pesos de diseño (1/π) para estimar la población. En producción solo está el *dev* aleatorio: el *test* no se cargó.
* **Plata:** etiquetas de Gemini sobre una muestra estratificada del corpus; κ 0.93 contra el oro.
* Detalle en la [Data Card](data_card.md).

## 5. Límites y riesgos

Cuando un riesgo tiene fila en la [FMEA](ethical_fmea_matrix.md), se nombra por su tema.

1. **Licencia no comercial** de `pysentimiento`. El modelo sirve para la tesis; un uso comercial exige reentrenar desde un checkpoint sin esa restricción o usar Gemini (FMEA: uso fuera de la licencia).
2. **`NEU` es la clase débil:** F1 de 0.63 contra 0.72 de Gemini. Casi todos sus errores van a `POS`. Afecta poco a la brecha entre estrellas y texto, que depende sobre todo de `NEG`.
3. **Casos difíciles:** en el *dev* dirigido el error sigue en 17–23 % aun revisando el 20 %, y la confianza calibrada vale menos ahí (ECE 0.10–0.14). Una predicción incierta aceptada sin revisión puede ordenar mal las quejas (FMEA: predicción incierta aceptada sin revisión).
4. **Aprende el criterio de Gemini,** incluidos sus sesgos: su techo práctico es el acuerdo de Gemini con el oro.
5. **Oro de un solo anotador principal** (el autor), con κ 0.81–0.87 contra un segundo anotador en 100 reseñas. Las métricas, la calibración y las revisiones del portal heredan su criterio; la doble revisión entre personas está apagada (FMEA: sesgo del anotador).
6. **Familias y tópicos dependen de Gemini:** las 11 familias de aspectos son etiquetas de Gemini, con κ de 0.55 a 0.86 contra el autor según la familia (FMEA: familias mal asignadas). Un cambio de prompt no re-etiqueta el histórico, así que una serie larga puede mezclar prompts.
7. **Sin detección de incidentes:** la detección automática quedó fuera del alcance (decisión del autor, 2026-10-22). El portal muestra por día los temas de las negativas como descripción; un pico no es un incidente confirmado (FMEA: pico de negativas leído como incidente). Las alertas de deriva avisan que una serie mensual de un banco cambió, no qué pasó.
8. **`fecha` es la de la última edición** de la reseña, no la de creación. Las series pueden desplazar una queja al mes en que se editó. Los días y los meses se cuentan en UTC.
9. **PII residual:** la sanitización de las reseñas es solo regex y no detecta nombres (0 nombres en 1 300 reseñas anotadas, con una cota superior al 95 % de ~0.4 %; FMEA: nombre propio en el texto libre). Cloud DLP, que sí busca nombres, se usa en el comentario del revisor y en la nota de una alerta, no en las reseñas ni en los demás textos que se escriben en el portal.
10. **Texto fuera de GCP:** el entrenamiento y el backfill de los experimentos, y en producción el reentrenamiento y el *re-scoring*, usan datasets privados de Kaggle. En producción el texto viaja codificado como ids de *tokens*; **no es anonimización**, porque con el tokenizador, que también se sube, se vuelve a leer. El riesgo está aceptado por el autor (FMEA: entrenamiento y backfill fuera de GCP).
11. **No se evaluó el desempeño por variante regional del español.**
12. **No es representativo de la clientela:** las reseñas públicas son una muestra autoseleccionada. El *gap* mide la brecha entre las estrellas y el texto de quienes escriben, no la satisfacción del total de clientes.
13. **La explicación dice qué palabras movieron la predicción, no la causa técnica del fallo** (FMEA: explicación leída como causa).
14. **La calidad en producción solo tiene una medición con personas:** el primer κ trimestral quedó apenas sobre su umbral, que está dentro de su intervalo (sección 7). Las métricas de la sección 3 son anteriores al despliegue.

## 6. Producción y ciclo de vida

* **Registro:** cada versión queda en BigQuery (`model_versions`, con su temperatura, su curva, κ, ECE y AURC del oro *dev* y el *hash* de sus datos de entrenamiento) y en Vertex AI Model Registry, con alias para promover y regresar. El delta toma la versión promovida de `model_versions`; los alias de Vertex la siguen.
* **Delta diario:** un Job de Cloud Run de 1 vCPU y 4 GiB. Los pesos fp16 del registro se cargan en fp32, sin cuantizar a int8. Con 2 GiB el primer delta en dev se quedó sin memoria al calcular embeddings y asignar tópicos.
* **Reentrenamiento:**
  * parte del **modelo base** de `pysentimiento`, no del modelo vigente, con la receta de los experimentos y **una semilla**: un error de una versión no se hereda a la siguiente;
  * datos: la plata de entrenamiento de los experimentos, hasta 20 000 textos de los últimos 12 meses etiquetados por Gemini en ese momento (**tope de $2 por corrida**) y las revisiones humanas de la cola por baja confianza o por deriva. La revisión reemplaza a la plata del mismo texto;
  * **se excluyen** la muestra de monitoreo, la de doble revisión, las no evaluables y todo texto del oro *dev* y *test*;
  * las revisiones que sí entran se hacen en modo asistido, viendo la predicción, así que pueden arrastrar anclaje;
  * **el disparo es manual por defecto.** La política permite pasarlo a automático cuando el κ trimestral cae bajo su piso; aun así llega como mucho al *re-scoring* del candidato.
* **Calibración de cada candidato:** temperatura propia y curva de cobertura y riesgo contra el oro *dev*, antes de registrarlo.
* ***Re-scoring*:** antes de promover se vuelve a predecir el histórico con el candidato; cada fila lleva su `model_version`, y las del candidato no se ven hasta que se promueve.
* **Regla de promoción:** diferencia pareada candidato − vigente en κ y macro-F1 ponderados por 1/π en el oro *dev*, con *bootstrap* estratificado por banco × periodo (2 000 réplicas). Se promueve si es mejor o empata. Si el intervalo de alguna queda entero bajo 0, solo se promueve de forma **forzada, con motivo**.
  * La promoción siempre es humana. Regresar a una versión ya promovida no vuelve a pasar la regla.
  * El botón del portal exige un *re-scoring* verificado. La línea de comandos solo exige que el candidato tenga predicciones sobre el oro *dev*.
* **Estado del candidato:** `robertuito_sentiment_v2` (2026-10-26) da κ 0.937 contra 0.933 del vigente en el oro *dev*. La regla lo declara mejor: κ +0.004 [−0.004, +0.012] y macro-F1 +0.012 [+0.000, +0.035], con 794 reseñas. Cambia el 0.67 % de las predicciones del modelo. **No se ha promovido ni descartado.**

## 7. Monitoreo

Un Job corre cada lunes.

| Señal | Regla | Estado en dev (2026-11-30) |
| :--- | :--- | :--- |
| **κ trimestral** contra la muestra humana a ciegas de 300 reseñas | Si queda debajo de **0.89** (percentil 5 de un modelo sin cambios), se pide reentrenar | **0.894 [0.841, 0.942]** en el tercer trimestre (300 revisadas, 299 evaluables): no pide reentrenar, pero el intervalo incluye el umbral |
| Aviso de corrección | Tasa de corrección de la cola en 4 semanas **> 28 %**; no dispara nada solo | **Aviso:** 65.6 % [49.2, 82.1] con solo 32 revisiones. La cola muestra primero los casos prioritarios, así que no la representan |
| Aviso de acuerdo con Gemini | Acuerdo en 4 semanas **< 94 %**, con 500 textos por semana; no dispara nada solo | 0.970 a 0.982 por semana |
| Validación de las familias | Acuerdo exacto ≥ 53 % en 300 reseñas anotadas por el autor, al cambiar el modelo o el prompt de Gemini | 0.553 |
| Deriva de entrada y de predicción | Por banco, con su política: z ≥ 4 contra los 12 meses previos (incluidas las 11 familias y la marca de actualización) y PSI ≥ 0.25 en la longitud | 5 alertas del 2026-11-02, sobre octubre, siguen abiertas; el autor decidió que no requieren acción |

* **El κ trimestral solo se calcula con las 300 reseñas revisadas, y el monitor solo mira el último trimestre cerrado.** La muestra del tercer trimestre se completó a tiempo. La del cuarto debe terminarse antes de que cierre el primer trimestre de 2027, o el monitor ya no la calculará.
* **No se ha comprobado que los avisos lleguen:** salían a una cuenta que el autor no revisa. El correo se fijó otra vez el 2026-11-30 y se aplica con el siguiente despliegue; falta confirmar que llega un aviso (FMEA: avisos que nadie recibe).
* Al promover un modelo se re-predice todo el histórico (sección 6).
