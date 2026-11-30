# Data Card — Corpus de reseñas de banca móvil (TDS)

* **Versión:** 0.4 (2026-11-29).
  * **0.4:** las familias vigentes, la carga del histórico, las tablas de producción, quién accede a qué en el portal y qué se sanitiza.
  * **0.3** (2026-10-22): reglas de elegibilidad `v1` aprobadas en el registro de decisión, con sus conteos.
  * **0.2:** análisis exploratorio completo (tokens, multi-aspecto y léxico), oro y plata vigentes y etiquetas de aspecto.
  * **0.1** (2026-10-17): primera versión, con el análisis exploratorio global y las reglas de elegibilidad.
* **Formato:** sigue la estructura de *Datasheets for Datasets* (Gebru et al., 2021); ver [`references.md`](references.md).
* **Fuentes de esta versión:** [cierre de la ingesta y el almacenamiento](../backlog/epics.md#cierre-de-las-épicas-1-a-4), [ingesta del histórico](../operations/full_backfill.md), [contrato de las salidas analíticas](../contracts/analytics_outputs_v3.md), [despliegue](../operations/deployment.md), [EDA global](../analytics/eda/eda_report.md) (incluida la sección 5), [patrones temporales](../analytics/eda/eda_temporal_report.md), [reglas de elegibilidad](../analytics/eda/eligibility_rules.md), [`gold_v1`](../analytics/labeling/gold_v1_report.md), [plata](../analytics/labeling/silver_v0_report.md) y [guía de aspectos](../analytics/eda/eda_aspects_guideline.md).

## 1. Motivación

| Pregunta | Respuesta |
| :--- | :--- |
| ¿Para qué se creó? | Trabajo académico de maestría: medir la brecha entre las estrellas y el sentimiento real del texto (*Label Noise Bias*) y describir las quejas por familia y tópico, en las apps de banca móvil de México |
| ¿Quién lo creó y financia? | El autor del proyecto, de forma independiente. **No hay relación con los bancos** ni un dueño de negocio; las decisiones de alcance son metodológicas y del autor |
| ¿Qué no es? | No es una muestra representativa de la clientela de cada banco, ni una medición oficial de su satisfacción |

## 2. Composición

### 2.1 Corpus

* **Unidad:** una reseña pública de Google Play, identificada por `(bank_id, id_resena)`. No hay duplicados de esa clave.
* **Volumen** (snapshot `tds_20261016T054714Z`, el de los análisis; la ingesta diaria sigue sumando reseñas):

  | Banco | App (`app_id`) | Reseñas | Desde | Estrellas prom. |
  | :--- | :--- | ---: | :--- | ---: |
  | BBVA | `com.bancomer.mbanking` | 787 875 | 2011-04 | 3.72 |
  | SANTANDER | `mx.bancosantander.supermovil` | 623 594 | 2012-03 | 4.03 |
  | AZTECA | `mx.com.bancoazteca.bazdigitalmovil` | 590 981 | 2017-03 | 4.40 |
  | BANORTE | `org.microemu.android.model.common.VTUserApplicationBNRTMB` | 518 393 | 2012-03 | 4.25 |
  | NUBANK | `com.nu.production` | 128 204 | 2015-08 | 4.21 |
  | **Total** | | **2 649 047** | hasta 2026-10-14 | |

* **Campos:**
  * texto sanitizado y limpio;
  * estrellas (1–5);
  * votos de utilidad;
  * versión de la app (`UNKNOWN` en el 8.8 %);
  * fecha;
  * hash irreversible del usuario (`usuario_hash`);
  * conteo de hallazgos de PII;
  * `sanitized_at` y `source_observed_at` (momento de captura).
* **Campos vacíos por diseño:**
  * `titulo`: Google Play no expone títulos.
  * Respuesta del banco y su fecha: excluidas intencionalmente en la ingesta, porque no son el foco del análisis y a menudo citaban el nombre de usuario.

### 2.2 Etiquetas

* **Las estrellas** son una etiqueta **ruidosa** del sentimiento del texto, no la verdad.
  * **Oro:** 1 730 reseñas anotadas a ciegas por el autor, en dos rondas (`gold_v0_r2` y `gold_v1`): *dev* aleatorio 799, *dev* dirigido 300, *test* 601 y 30 de calibración. Solo los bloques aleatorios, estratificados por banco × periodo (y estrellas en `gold_v1`), dan cifras poblacionales. Guía vigente: `annotation_guideline_v2.2`.
    * Las estrellas difieren del oro en el 12.5 % de las filas elegibles (EE 1.3), con el *dev* aleatorio de la segunda ronda. Con las 794 etiquetas evaluables de las dos rondas que usa PPI, la proporción es 12.1 % [9.7, 14.5]; no se contradicen, son bases distintas.
    * Los casos se nombran con la taxonomía de Abaiyan et al.: *Polite Inflator* (texto negativo con estrellas altas) y *Obligatory 5-Star* (texto neutro con 4 o 5 estrellas, poco frecuente aquí); *Label Noise Bias* es el término general.
    * Gemini (`prompt_v3`) coincide con el oro con κ 0.92 en 600 textos nuevos.
    * Ver el [reporte de `gold_v1`](../analytics/labeling/gold_v1_report.md) y la [historia del etiquetado](../analytics/README.md#3-etiquetado-guía-pilotos-oro-y-plata).
  * **Plata:** 99 926 filas (70 284 textos únicos) etiquetadas por Gemini 3.6 Flash con `prompt_v3`; κ contra el oro de 0.84 a 0.93. Ver [reporte](../analytics/labeling/silver_v0_report.md).
  * **Acuerdo entre personas:** un segundo anotador independiente etiquetó a ciegas 100 ítems de `gold_v1`; κ con el autor 0.81 [0.70, 0.91] con 4 clases y 0.87 con 3. El desacuerdo principal es la regla 2 amplia (cualquier queja concreta es `NEG`), que el segundo anotador tendía a decidir por el tono.
  * **Aspectos de las negativas:** 1 434 textos negativos de la plata, codificados por Gemini con la [guía de aspectos `v2.1`](../analytics/eda/eda_aspects_guideline.md) (`aspects_v2_1`). Multi-aspecto: 24.7 % [22.6, 26.8] según Gemini. Contra el autor: κ de `UX` 0.74, marca `u` κ 0.70 (usable); la marca `s` no es concluyente (6–8 positivos). Antecedente: con la [guía `v1`](../analytics/eda/archive/eda_aspects_guideline_v1.md) (`aspects_v1`) era 32.1 % y el autor, a ciegas en 100 textos, marcaba 44 % (κ 0.42). Son una medición exploratoria, no una etiqueta para entrenar. Ver el [EDA](../analytics/eda/eda_report.md#521-guía-de-aspectos-v2-y-v21-reapertura-para-55), sección 5.2.1.
  * **Limitación:** el oro refleja cómo aplica la guía un anotador, el autor, cuya calibración no es del todo independiente de Gemini. Los modelos con κ 0.91–0.93 contra ese oro ya están al nivel del acuerdo entre personas.

### 2.3 Familias de aspectos

Taxonomía de la [guía `v2.1`](../analytics/eda/eda_aspects_guideline.md): 11 familias de problema y dos marcas. Una reseña negativa puede tener varias familias o ninguna (cuando solo valora mal, sin decir qué falla).

| Código | Familia |
| :---: | :--- |
| `AC` | Acceso y autenticación |
| `FA` | Falla general de la app |
| `LE` | Lentitud general |
| `TR` | Transferencias y pagos |
| `DI` | Dinero y cargos |
| `PR` | Productos y cuentas |
| `AT` | Atención |
| `DV` | Diseño visual |
| `UX` | Usabilidad, recorrido y cambios de funciones |
| `CO` | Compatibilidad, instalación y actualización |
| `OT` | Sin familia: un problema concreto que no cabe en ninguna otra |

* **`u`:** el texto atribuye su queja a una actualización o a un cambio de versión.
* **`s`:** la queja trata de seguridad o de privacidad. Su calidad no es concluyente.
* Las marcas no son familias. Aparte se registra si la queja además elogia algo concreto.
* **En producción** las asigna Gemini en Vertex AI, con el prompt `aspects_v2_1`, a las negativas de dos palabras o más. Son etiquetas de un modelo, con un acuerdo contra el autor que cambia por familia.

### 2.4 Características relevantes

* Muy concentrado en textos cortos: 18.3 % de una palabra; mediana anual de 3–19 palabras; p99 de 50–89; 1.46 % supera 60 palabras.
* Alta repetición: 52.2 % de textos únicos; "excelente" aparece 171 013 veces.
* Distribución de estrellas en J: 58–76 % de 5★ según el banco; BBVA con 24 % de 1★.
* La longitud se relaciona fuertemente con las estrellas: 4.75★ con una palabra, ~1.9★ con más de 60.
* Español informal con faltas frecuentes ("exelente", "mui"); muy pocas reseñas en otros idiomas.
* Votos de utilidad escasos: el 2–12 % de las reseñas tiene al menos uno.
* **En tokens** (tokenizadores de RoBERTuito y BETO, sobre `texto_sanitizado`): mediana de 7–8 tokens, p99 de 83–88; el tope de 128 que usan los modelos trunca menos del 0.1 % de las filas.
* **Las quejas mezclan problemas:** entre el 32 % (Gemini, cota inferior) y el 44 % (autor) de las reseñas negativas nombra dos o más problemas; la mitad de las de 20 palabras o más. Las familias más frecuentes son acceso, falla general, diseño y actualizaciones y transferencias.
* **Pocas formas concentran las reseñas de una palabra:** 151 formas normalizadas ("excelente", "buena", "bien"…) cubren el 95.3 % de ellas.

### 2.5 Carga del histórico en producción

El histórico se calculó en los experimentos (corte del 2026-10-22) y se cargó en BigQuery el 2026-10-25. En esa fecha el TDS tenía 2 655 053 reseñas, hasta el 2026-10-23.

| Tabla | Filas | Textos únicos |
| :--- | ---: | ---: |
| `review_predictions` (sentimiento) | 2 654 106 | 1 429 622 |
| `review_aspects` (familias) | 703 369 | 659 286 |
| `text_embeddings` (búsqueda semántica) | 1 826 977 | 1 429 616 |
| `segment_embeddings` (cláusulas, para asignar tópicos) | 1 035 052 | — |
| `topic_assignments` | 1 079 153 | — |

* Se cargaron además el modelo de tópicos `topics_v1` (97 tópicos), 35 decisiones de curaduría y el oro de producción (`gold_labels`): 794 reseñas del *dev* aleatorio y las 300 de aspectos. El oro *test* no se cargó.
* Las 947 reseñas del TDS que quedaron fuera por el corte las procesó el primer delta.
* Desde entonces el delta suma cada día lo que trae la ingesta, y un *re-scoring* añade una predicción por reseña con la versión del modelo candidato.

## 3. Proceso de recolección

* **Fuente:** Google Play, idioma `es` y país `mx`. Cliente propio del protocolo interno `batchexecute` (`oCPfdb`), ordenado por más recientes y con páginas de 199 reseñas.
* **Cobertura:** cada banco se recorrió hasta agotar el cursor (`SOURCE_EXHAUSTED_OBSERVED`). Los conteos difieren de las cifras de la tienda entre −0.7 % y +0.4 %, salvo NUBANK (+19.4 %, la cifra de la tienda no es un tope).
* **No hay prueba independiente de exhaustividad.**
* **Excluido en el origen:** 100 de 2 649 145 filas sin texto (0.004 %), registradas en el ledger de descartes.
* **Temporalidad:** `fecha` es la fecha de la **última edición** de la reseña, no la de creación. La carga tiene un retraso de ~24 h frente al origen.
* **Consentimiento:** reseñas públicas. No se recolectan perfiles ni contactos; el nombre de usuario se reemplaza por un hash con sal.

## 4. Preprocesamiento y sanitización

* **Sanitización de PII:** solo regex local (Cloud DLP desactivado por defecto).
  * Detecta correos, teléfonos, tarjetas, CLABE, cuentas, RFC y CURP, y los reemplaza por tokens `[TIPO]`. Se encontraron 15 filas con hallazgos.
  * **No detecta nombres de personas:** solo Cloud DLP lo hacía. Los nombres que el usuario escriba en el texto pueden seguir presentes.
  * Por eso **puede quedar PII residual** ([FMEA](ethical_fmea_matrix.md): nombre propio en el texto libre): no publicar ejemplos sin revisión. En 1 300 reseñas anotadas del oro no apareció ningún nombre propio, con una cota superior al 95 % de ~0.4 % ([`gold_v1`](../analytics/labeling/gold_v1_report.md), sección 5). Es una medición sobre una muestra, no una garantía. Gemini se usa en Vertex AI dentro del proyecto, con la ubicación `global`; enviar texto fuera de GCP requiere la autorización del autor y una fila en la [matriz FMEA](ethical_fmea_matrix.md).
* **Limpieza:** `texto_limpio` pasa a minúsculas y quita URLs, menciones y hashtags, y repeticiones de 3 o más caracteres (`limpiar_texto_bancario`). El texto sanitizado sin limpiar se conserva en `texto_sanitizado`, que es el que usan los modelos de sentimiento; `texto_limpio` solo define las reglas de longitud.
* **Sin filtro de longitud en el almacenamiento:** el rango 2–60 palabras del EDA inicial se aplica, si acaso, en el análisis.
* **Elegibilidad por tarea** (`eligibility_rules_v1`; [conteos](../analytics/eda/eligibility_rules.md)):
  * **Sentimiento:** el 81.7 % de las filas lo predice RoBERTuito ajustado con la plata de Gemini y el 16.7 % (reseñas de una palabra cubiertas por un léxico de 151 formas, 99 % de exactitud en el oro *dev*) se etiqueta por regla.
  * **Se excluye el 1.6 %:** las reseñas de una palabra sin forma en el léxico (22 164), las que no tienen contenido alfanumérico (19 586), las 174 de NUBANK anteriores a 2020 y las vacías (8).
  * **Familias y tópicos:** solo las negativas predichas de dos palabras o más (26.6 % de las filas).
  * Las filas excluidas se conservan y se reportan, nunca se borran.

### 4.1 Sanitización de lo que se escribe en el portal

* **Con Cloud DLP:** el comentario del revisor y la nota de una alerta de deriva pasan por DLP antes de guardarse. Busca nombres de personas, correos, teléfonos, tarjetas, CURP, CLABE, RFC y cuentas, desde la probabilidad "posible". Si DLP falla, no se guarda nada. La pantalla pide no copiar el texto de la reseña. DLP también puede pasar por alto un nombre.
* **Sin sanitizar:** el ticket de una alerta, el nombre curado de un tópico (lo ven todos los roles, incluido el lector) y los motivos que se escriben al cambiar una política, crear una muestra o una versión del oro y lanzar acciones sobre modelos. Se guardan como se escriben; el motivo de una muestra y el de una promoción forzada llegan además a Cloud Logging.
* **Consultas de la búsqueda semántica:** la API no guarda ni registra el texto, que solo viaja al servicio interno que lo convierte en un vector. Ese vector va como parámetro de la consulta a BigQuery, así que queda en la configuración del trabajo. El buscador no avisa que no se escriban datos personales.
* Los riesgos tienen su fila en la [FMEA](ethical_fmea_matrix.md).

## 5. Usos

* **Previstos:**
  * estimar el sentimiento real frente a las estrellas;
  * describir las quejas por familia y tópico, por banco, versión de la app y periodo;
  * ordenar la atención por el volumen de negativas de cada familia, en un portal con revisión humana. No hay detección de incidentes: un pico no es un incidente confirmado.
* **No previstos o desaconsejados:**
  * identificar o perfilar usuarios;
  * comparar bancos como medición oficial de satisfacción;
  * entrenar modelos con el texto para fines ajenos al proyecto;
  * publicar textos individuales.
* **Sesgos a considerar en cualquier uso:**
  * **Autoselección:** quien escribe reseñas no representa a todos los usuarios.
  * **Campañas aparentes de calificación** que inflan las estrellas en algunos meses.
  * **Deriva fuerte de las estrellas en el tiempo.**
  * **Exclusiones por regla:** cambian los agregados (por ejemplo, −0.10 a −0.21 estrellas si se excluyen las reseñas de una palabra; de −0.001 a −0.007 si solo se excluyen las que el léxico no cubre).

## 6. Distribución y acceso

### 6.1 Dónde están los datos

* **BigQuery:** dataset `bbva_voc_tds`, en un proyecto GCP privado.
* **Cloud Storage:** un bucket privado con la captura cruda (se borra a los 7 días), los modelos y el archivo de los experimentos. En dev, ni las tablas ni el bucket usan llaves propias (CMEK).
* **Copias locales para experimentación:** en `experiments/analytics/data/`, excluidas de git. Siguen en la laptop del autor, pendientes de respaldo y borrado ([FMEA](ethical_fmea_matrix.md): copias locales).
* **Etiquetado en la laptop:** el autor decidió etiquetar en una app local de Streamlit que lee la cola y el texto sanitizado de BigQuery con su propia cuenta, con el texto solo en memoria. A esta versión **está en construcción** ([FMEA](ethical_fmea_matrix.md): texto en la laptop del autor).
* **Repositorio:** solo se versionan agregados y frases genéricas repetidas al menos 500 veces y de hasta 4 palabras. La excepción aprobada es el léxico de una palabra (151 formas con su etiqueta agregada). Los textos, las etiquetas individuales y las codificaciones del autor quedan fuera de git.

### 6.2 Tablas de producción

* **Del TDS:** `sanitized_reviews_tds` e `ingestion_runs_log_v2`. `sanitized_reviews_tds` **se actualiza:** cuando un usuario edita su reseña, la ingesta reemplaza la fila por la versión más reciente.
* **Analíticas:** 28 tablas y 10 vistas, descritas en el [contrato](../contracts/analytics_outputs_v3.md):

  | Grupo | Tablas |
  | :--- | :--- |
  | Salidas del modelo | `review_predictions`, `review_aspects`, `text_embeddings`, `segment_embeddings`, `topic_model_versions`, `topic_catalog`, `topic_assignments`, `curation_topics` |
  | Operación | `model_versions`, `inference_runs`, `drift_metrics`, `drift_alerts`, `drift_alert_events`, `kpi_estimates`, `review_explanations`, `model_quality`, `promotion_checks`, `gold_labels` |
  | Políticas | `risk_policy`, `hitl_boosts`, `drift_policy`, `drift_policy_template`, `hitl_coverage_curves` |
  | Revisión humana | `hitl_items`, `hitl_events`, `hitl_reviews`, `guidelines`, `gold_versions` |

* **Regla de solo inserción:** en las 28 tablas analíticas nada se edita ni se borra; lo vigente es la última fila de cada clave, que sale en una vista. **La regla la cumple el código, no IAM:** las cuentas de servicio que escriben tienen permisos que también dejarían modificar o borrar filas.
* **Sin copias de texto:** las tablas analíticas leen el texto del TDS por el identificador de la reseña. La excepción es el texto libre que se escribe en el portal (sección 4.1).
* **Etiquetas individuales:** `gold_labels` y `hitl_reviews` viven solo en BigQuery.

### 6.3 Quién accede a qué en el portal

El portal está en dev, en Cloud Run **detrás de Identity-Aware Proxy (IAP)**. La API verifica además la identidad que firma IAP y busca el correo en un mapa de roles, que se guarda cifrado en la configuración de la infraestructura y se publica en Secret Manager. Un correo fuera del mapa recibe un rechazo.

| Rol | Qué puede hacer | ¿Lee texto de reseñas? |
| :--- | :--- | :---: |
| Lector (lo tienen todos) | Inicio, tableros agregados y resumen de alertas | No |
| Analista | Explorador y búsqueda, explicación por palabras, bandeja y estado de las alertas, vista de modelos y operación | **Sí** |
| Revisor (por tarea) | La cola de revisión de las tareas que tenga asignadas | **Sí** |
| Administrador | Políticas, muestras, oro y acciones sobre modelos; incluye al analista, no al revisor | **Sí** |

* **Hoy:** la única cuenta con acceso es la del autor (administrador y revisor), confirmado el 2026-11-29. Las demás se dan de alta para la presentación.
* **Cuentas externas:** en la prueba de acceso (2026-10-25) entraron cuentas de Gmail y de `up.edu.mx`. Las de `bbva.com` **no entran**, por un bloqueo de su Google Workspace; la alternativa prevista es pedir la excepción y, mientras tanto, usar una cuenta de Gmail.
* **El lector nunca recibe texto de reseñas.** Una prueba automática recorre las rutas de lectura del lector con datos sintéticos; no prueba contra BigQuery. El lector sí ve los nombres curados de los tópicos.
* **Sin descarga de texto:** la exportación del Explorador solo trae agregados. No hay límite de frecuencia de consultas ni un impedimento técnico para copiar lo que se ve.
* **No hay caducidad ni revisión automática de los accesos.** El mapa se revisa a mano antes de la presentación y al cerrar el proyecto.
* **Identidad en las tablas:** quien revisa o cambia algo queda como un SHA-256 de su correo con una sal. Es un seudónimo, no anonimato.
* **Fuera del portal:** quien tenga permisos de lectura en BigQuery lee el texto directamente, sin pasar por los roles del portal.

### 6.4 Registros de acceso

* **La API** registra ruta, resultado, latencia y el seudónimo de quien pide. **No registra qué reseña se leyó** en el Explorador, ni cuerpos de petición o respuesta, ni correos. En la revisión humana, abrir un caso sí queda en `hitl_events`.
* **Registros de auditoría de acceso a datos de BigQuery:** Google los genera por defecto; la infraestructura del proyecto no los configura ni los apaga, y para esta versión no se comprobaron en dev. Sirven para los accesos directos con una cuenta personal. **No identifican a quien usa el portal:** sus consultas aparecen con la cuenta de servicio de la API.

### 6.5 Datos que salen del proyecto

| Cuándo | Qué sale | Adónde | Borrado |
| :--- | :--- | :--- | :--- |
| Experimentos | Texto sanitizado, con etiquetas para entrenar o una clave del propio texto para el backfill | Datasets privados de Kaggle | La copia del corpus completo se borró el 2026-10-23 |
| Reentrenamiento | Ids de *tokens* del texto, etiquetas y la máscara de validación; los ids del oro *dev* con la clave de cada texto; el modelo base y su tokenizador | Dataset y kernel privados de Kaggle | Solo si la corrida termina bien |
| *Re-scoring* | Ids de *tokens* de todos los textos únicos, una clave por texto y los pesos del candidato. Antes, el texto se exporta a una carpeta del bucket del proyecto | Dataset y kernel privados de Kaggle | El dataset y la carpeta, solo si la corrida termina bien; la regla de borrado a los 7 días no cubre esa carpeta |

* **Los ids de *tokens* no anonimizan:** con el tokenizador se vuelven a leer como texto (con su preprocesamiento y hasta 128 *tokens*). Hay que tratarlos como texto.
* Queda **pendiente** borrar, o confirmar que ya no existe, el dataset de un entrenamiento fallido (`voc-training-202610260031`).
* No viajan identificadores de reseña, hashes de usuario, banco, fecha ni estrellas.

## 7. Mantenimiento

* **Ingesta incremental diaria** con ventana de revisita de 3 días, seguida de la sanitización y del delta analítico.
* **Snapshots de análisis** fechados, con manifiesto (filas, rango de fechas, esquema, SHA-256).
* **Cambios de reglas o limpieza** se versionan (`eligibility_rules_vX`), y cada corrida de predicción registra la versión usada.
* **Oro nuevo:** las revisiones de la muestra a ciegas pueden formar versiones separadas del oro; el oro de los experimentos no cambia.

## 8. Pendiente

* Respaldar en Cloud Storage los insumos locales de los experimentos y borrar las copias de la laptop.
* Borrar o confirmar el borrado del dataset de Kaggle del entrenamiento fallido.
* Etiquetar la muestra a ciegas: sin ella no hay medición de calidad del modelo en producción ([Model Card](model_card.md#7-monitoreo)).
