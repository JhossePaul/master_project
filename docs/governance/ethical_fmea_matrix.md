# Matriz Ethical FMEA

Análisis de modos de falla del proyecto completo: ingesta, sanitización y
almacenamiento; experimentación, modelo y salidas; portal y operación. Cada
modo de falla identificado tiene aquí su fila; ninguno queda por añadir ni por
calificar, salvo los riesgos que el autor aceptó sin calificar (F-13 y F-14).

* **Estado (2026-11-29):** las calificaciones S, O y D son del autor del
  proyecto, un trabajo académico sin relación con los bancos. **No tienen
  validación independiente:** no hubo Data Owner ni QA. Un uso en una entidad
  exigiría las dos, como pide la Norma de Gobierno de Modelos de BBVA.
* **Sobre el umbral:** una fila de la matriz, F-27 (avisos que nadie recibe, RPN 120). Los escenarios sobre el umbral de la [calificación del *Label Noise Bias*](#calificación-del-label-noise-bias-confirmada-con-el-oro-test) no se usan en el producto.
* **Con una acción abierta:** F-11 y F-27 (ver [Pendiente](#pendiente-acciones-abiertas)).
* Lo que se dice "verificado" se comprobó en el código; el estado de dev que se
  cita viene de las anotaciones del proyecto y de lo que confirmó el autor.

## Escalas

| Escala | 1 | 5 | 10 |
| :--- | :--- | :--- | :--- |
| **S** Severidad | Sin efecto sobre personas | Exposición de un dato de identidad parcial (p. ej. nombre de pila) | Exposición de datos financieros o de identidad completa |
| **O** Ocurrencia | Improbable (no observado, causa controlada) | Ocasional | Ocurre de forma sistemática |
| **D** Detección | Un control automático lo detecta siempre | Solo una revisión periódica manual lo detecta | Sin mecanismo de detección |

`RPN = S × O × D`. **Umbral de acción:** `RPN ≥ 100`, o `S ≥ 8` con cualquier
ocurrencia. Las filas bajo el umbral se monitorean; las que lo superan exigen
una acción con responsable antes del siguiente despliegue.

## Evidencia usada

* **Medición de PII** sobre `experiments/playstore/evidence/` (798 reseñas únicas de BBVA, muestra no
  aleatoria, mediana de 4 palabras): `experiments/pii_measurement/measure_pii.py`.
  Reproducible con `uv run python experiments/pii_measurement/measure_pii.py`;
  imprime solo conteos. Los resultados y su interpretación están en el
  [README del servicio](../../services/sanitization-pipeline/README.md#política-de-sanitización-decisión-basada-en-datos).
* **Código y contratos de la ingesta:** `SanitizedReviewRecord` (sin `usuario` ni `imagen_usuario`),
  `LocalRegexFallbackSanitizer`, `infra/modules/storage_bq.py` (TTL de 7 días del
  crudo), `infra/modules/pubsub.py` (retención de 7 días).
* **Código del portal y de la inferencia:** `services/api-backend/`,
  `services/ml-inference/`, `web/portal/`, `infra/` y los
  [contratos](../contracts/analytics_outputs_v3.md).
* **Mediciones del modelo:** los reportes de [`docs/analytics/`](../analytics/README.md),
  resumidos en la [Model Card](model_card.md).

## Matriz

### Ingesta, sanitización y almacenamiento

| ID | Modo de falla | Efecto | Causa | Controles actuales | S | O | D | RPN | Acción / estado |
| :--- | :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| **F-01** | Un nombre propio escrito en el texto libre llega al TDS | El nombre queda visible para quien consulte `sanitized_reviews_tds` y para quien lea reseñas en el portal | La regex local no detecta nombres; Cloud DLP (NER) está desactivado por defecto en la ingesta | Regex local para datos estructurados; `usuario`/`imagen_usuario` no existen en el TDS; solo texto, calificación e id; muestra: 0 de 798 con presentación o firma con nombre; oro `gold_v1`: 0 nombres en 1 300 reseñas anotadas (en las 1 000 aleatorias, cota superior al 95 % de ~0.4 %; 0.3 % sin efecto de diseño) | 5 | 2 | 7 | 70 | Monitorear. Acción 1 hecha; falta la acción 2 para bajar D (ver detalle) |
| **F-02** | La respuesta de la entidad (que saluda al autor por su nombre) se almacena | Nombre de pila del autor en el TDS (medido en 249 de 302 respuestas) | `texto_respuesta` se capturaba y persistía | Se descarta antes de persistir: `titulo`, `texto_respuesta` y `fecha_respuesta` quedan `NULL` (commit `0da26dd`) | 5 | 2 | 3 | 30 | Controlado; el dato crudo sigue en tránsito (F-05) |
| **F-03** | Falso positivo de la regex altera el texto | Pérdida de señal (p. ej. un monto de 10 dígitos se vuelve `[BBVA_ACCOUNT_NUMBER]`); sesgo menor en el modelo | Reglas numéricas sin contexto suficiente | El contexto (`cuenta`, `cel`…) decide entre cuenta y teléfono; pruebas con corpus adversarial; se conserva `ref: 3702…` | 3 | 3 | 5 | 45 | Monitorear: medir la tasa en el conjunto de oro |
| **F-04** | Re-identificación a partir de `usuario_hash` | Un atacante con la sal puede confirmar si un usuario conocido está en el TDS | Sin `user_hash_salt`, el stack usa `DEV_USER_HASH_SALT`, una constante pública del repositorio; además la sal viaja como variable de entorno de Cloud Run, no como secreto | SHA-256 salado e irreversible; prod exige sal propia (validador); la sal de `dev` se fijó el 2026-10-15 cifrada con Cloud KMS (el repositorio es público) | 6 | 2 | 6 | 72 | Parcialmente controlado: queda la variable de entorno en claro |
| **F-05** | Acceso indebido al crudo retenido (`raw_staging/` y Pub/Sub, 7 días) | Quien lo lea ve `usuario`, `imagen_usuario`, respuesta y texto sin sanitizar | La sanitización ocurre después de publicar el sobre crudo | TTL de 7 días en GCS y retención de 7 días en Pub/Sub; IAM por recurso (`voc-sa-sanitization`, `voc-sa-ingestion`); sin invocación pública | 5 | 2 | 5 | 50 | Monitorear; reducir si la ingesta deja de capturar usuario y respuesta |
| **F-06** | `experiments/playstore/evidence/` y `.env` con datos sensibles fuera de control | Nombres y URL de avatares en respuestas crudas; el `.env` local contiene una passphrase y la sal | Artefactos de trabajo en el árbol del repositorio | `evidence/` (cualquier nivel) y `.env` en `.gitignore` y `.gcloudignore`, y fuera de la lista de permitidos de `.dockerignore`; no se versionan | 5 | 2 | 4 | 40 | Monitorear; borrar `experiments/playstore/evidence/` al terminar el análisis |
| **F-07** | La política real deja de coincidir con el compromiso del caso de uso | El caso de uso promete "sanitización del 100 % de PII" y un KPI de PII; el sistema cumple con regex local y no almacena la respuesta | Cambio de política (Cloud DLP pasó a opcional) sin actualizar el documento comprometido | Nota de revisión en el backlog de la sanitización (historial de git), README del servicio, este análisis | 6 | 4 | 3 | 72 | Actualizar el objetivo 3 y el KPI del caso de uso con la redacción medible |
| **F-08** | Una página queda cerrada con hueco por un error del lector y no por expiración | Pérdida silenciosa de reseñas en el TDS (1 645 filas, las páginas finales de los cinco bancos, el 2026-10-16) | El replay rápido cierra la página de forma irreversible (el primero gana) y trataba cualquier captura ilegible como `STAGING_EXPIRED`; la imagen de sanitización traía un parser anterior a la ingesta | Conteo esperado frente a TDS, evento `Page closed` con `GAPS_DETECTED`; ahora `CaptureUnreadable` deja la página abierta y el Job sale con error | 2 | 4 | 3 | 24 | Controlado; desplegar siempre juntas las imágenes que comparten código |
| **F-09** | Crudo sin sanitizar acumulado en la cola de Pub/Sub durante la carga histórica, y permisos de invocación ampliados | ~2.6 M de mensajes con `usuario`, `imagen_usuario` y respuesta retenidos hasta 7 días (ver F-05); `serviceAccountTokenCreator` y `run.invoker` concedidos a cuentas de usuario | El replay rápido no consume Pub/Sub; el token de usuario da 401 y se usó una cuenta de servicio | DLQ vacía; IAM por recurso; retención de 7 días | 5 | 3 | 4 | 60 | **Cerrada (decisión del autor, 2026-11-29).** Evidencia: dos días después de la carga (2026-10-16 y 17) la cola y la DLQ estaban en 0 y los permisos temporales, revocados ([cierre de la carga](../operations/deployment.md)). La suscripción de la DLQ desapareció hacia el 2026-11-15, al cumplir 31 días sin actividad. Se recreó el 2026-11-30 sin caducidad, junto con las dos de avisos; las métricas de 41 días no muestran ningún mensaje enviado a esa cola. La calificación se conserva como registro |

### Experimentación, modelo y salidas

| ID | Modo de falla | Efecto | Causa | Controles actuales | S | O | D | RPN | Acción / estado |
| :--- | :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| **F-10** | Un dato personal residual del texto llega al LLM | El nombre que la regex no detecta (F-01) sale del TDS hacia Gemini | Gemini `gemini-3.6-flash` en Vertex AI etiquetó el oro y la plata en los experimentos. En producción etiqueta las familias de las negativas nuevas, mide cada semana el acuerdo con el modelo, valida las familias y etiqueta la plata reciente de cada reentrenamiento | Vertex AI en el propio proyecto, sin endpoints dedicados; solo viaja `texto_sanitizado` con un índice local, sin `id_resena`, `usuario_hash` ni estrellas; un backfill de familias exige aprobación y tope de costo, y la plata reciente tiene un tope de $2 por corrida. En los experimentos también nombró tópicos viendo reseñas representativas; en producción los nombres los pone el curador. Los embeddings no pasan por Gemini. Un envío fuera de Vertex AI (API externa, otro proveedor) requiere fila nueva y la autorización del autor | 5 | 2 | 7 | 70 | Monitorear. S y D heredan F-01 y bajan con ella. La ubicación configurada es `global`, no una región fija: confirmar la residencia de datos si el proyecto la exige |
| **F-11** | Acceso indebido a las copias locales del Mac del autor | Quien acceda al disco ve el corpus (texto sanitizado, `usuario_hash`), las etiquetas de oro y las anotaciones | Los experimentos trabajaron con un snapshot de 2 649 047 filas en `experiments/analytics/data/`, y la carga de producción partió de esos archivos | `experiments/analytics/data/` en `.gitignore`; `experiments/` en `.gcloudignore` y fuera de la lista de permitidos de `.dockerignore`; solo se versionan agregados; la app de anotación escucha solo en `localhost`. El snapshot y el archivo de los experimentos tienen copia en el bucket del proyecto, con conteos y bytes verificados | 5 | 2 | 4 | 40 | **Abierta (decisión del autor, 2026-11-29).** Faltan respaldar en Cloud Storage los insumos locales de la carga y borrar las copias de la laptop; con eso se cierra. Responsable: autor |
| **F-12** | El texto de reseñas queda expuesto a un segundo anotador | Una persona fuera del proyecto lee 100 reseñas del oro | Medir el acuerdo entre personas sin la contaminación por Gemini | Subconjunto de 100 ítems, a ciegas, misma app y misma guía; la cola solo lleva el texto. Sesión presencial en la app local del Mac del autor, sin copia del archivo; acuerdo verbal de confidencialidad (ambos confirmados por el autor). El nombre del segundo anotador está en su archivo de anotaciones, fuera de git y no en `docs/`: en local (cubierto por F-11) y, desde el 2026-10-23, en el archivo de los experimentos en el bucket (decisión del autor de conservarlo ahí). 0 nombres marcados en esos 100 ítems | 5 | 1 | 5 | 25 | **Cerrada.** Calificada después de la anotación (2026-10-20); calificación aprobada por el autor. La anotación se hizo una sola vez y el texto no salió del equipo |
| **F-13** | Entrenamiento de modelos fuera de GCP | Textos y etiquetas salen del perímetro del proyecto hacia Kaggle | Entrenar los modelos necesita GPU. En los experimentos, incluidos RoBERTuito, BETO y el método Delora (que quedó como resultado negativo); en producción, cada reentrenamiento | **Experimentos:** viajó `texto_sanitizado` con etiquetas de la plata, el oro *dev* y una muestra reservada; el oro *test* no. **Producción:** a un dataset y un kernel privados van los ids de *tokens*, las etiquetas, la máscara de validación, los ids del oro *dev* con la clave de cada texto y el modelo base con su tokenizador. **Los ids de *tokens* no anonimizan:** con el tokenizador se vuelven a leer como texto. El dataset se borra al terminar la corrida, **también si falla**, salvo que el kernel pueda seguir corriendo o no se sepa si el dataset es de esa ejecución. En esos casos se queda y el registro indica cómo borrarlo. `rescore/` se borra además a los 7 días (cambios del 2026-11-30). El disparo es manual por defecto; pasarlo a automático es la aprobación de que cada reentrenamiento salga sin aprobación por corrida (decisión del autor, 2026-10-24); la promoción siempre es humana | — | — | — | — | **Riesgo aceptado por el autor (2026-10-19)**, con su criterio: priorizar el entrenamiento, que era crucial para continuar, porque la PII observada tras la regex es insignificante (la tasa de F-01 lo dimensiona). Se descartó la GPU en el propio proyecto. La aceptación se dio para el texto completo, así que cubre los ids. El autor se hizo cargo del dataset que dejó un entrenamiento fallido (`voc-training-202610260031`) y cerró la acción el 2026-11-30; no se verificó en Kaggle desde el proyecto |
| **F-14** | Backfill o *re-scoring* del corpus completo fuera de GCP | Todos los textos únicos (~1.4 M) salen del perímetro hacia un dataset privado de Kaggle | Predecir el histórico en CPU tomaría ~17 h en Cloud Run con 1 vCPU; en una T4 de Kaggle, ~9 min por semilla ([escala](../analytics/scale/scale_report.md)) | **Experimentos:** viajó `texto_sanitizado` con una clave SHA-256 del propio texto y su número de filas; la copia del corpus se borró el 2026-10-23 y las salidas del kernel solo tienen la clave y probabilidades. **Producción:** el Job de *re-scoring* corre en GCP con el token de Kaggle en Secret Manager; exporta el texto a una carpeta del bucket, lo convierte a ids de *tokens* (que, con el tokenizador, se vuelven a leer) y sube un dataset privado por corrida con los ids, una clave por texto y los pesos. Sin `id_resena`, `usuario_hash`, banco, fecha ni estrellas. El dataset y la carpeta se borran **solo si la corrida termina bien**; la regla de borrado a los 7 días no cubre esa carpeta | — | — | — | — | **Riesgo aceptado por el autor (2026-10-22)**, con su criterio: priorizar el tiempo de ejecución del backfill y del *re-scoring*. En una entidad todo quedaría en GCP. La tasa de F-01 (0 nombres en 1 300 reseñas anotadas) lo dimensiona. Si una corrida falla, borrar a mano el dataset y la carpeta |
| **F-15** | El Explorador de reseñas del portal amplía quién lee el texto | Los analistas, además de los revisores, leen reseñas sanitizadas con filtros y búsqueda semántica; un nombre que la regex no detectó (F-01) queda visible para más personas | El portal tiene una tabla con filtros, la ficha de cada reseña y búsqueda por significado | **Verificado:** portal privado con IAP; el texto solo lo ven analista, revisor y administrador; solo `texto_sanitizado`; sin descarga de texto (el CSV trae conteos y nombres de tópicos); el texto de la consulta de búsqueda no se guarda ni se registra; la infraestructura solo declara a la cuenta de la API como invocadora del servicio de explicación y de embeddings. **No hay:** registro de qué reseña leyó cada quién (la API registra ruta y seudónimo; los registros de BigQuery solo ven su cuenta de servicio), revisión periódica de accesos, límite de frecuencia ni impedimento para copiar | 5 | 1 | 7 | 35 | **Calificada (decisión del autor, 2026-11-28):** S 5, identidad parcial; O 1, con la tasa de F-01 y el rol de analista solo en la cuenta del autor (confirmado el 2026-11-29); D 7, nada automático detecta un nombre ni una lectura indebida. Bajo el umbral: se monitorea. **Condición:** si otra cuenta recibe el rol de analista o de administrador, O sube a 2 (RPN 70) |
| **F-16** | Uso del modelo fuera de la licencia | El modelo de sentimiento parte de un checkpoint de `pysentimiento`, solo para uso no comercial e investigación (heredado de TASS) | Se eligió RoBERTuito por desempeño y costo | Uso académico declarado en la [Model Card](model_card.md) (límite 1); la vista de modelos del portal muestra la licencia de cada versión, sin un aviso general. Un uso comercial exige reentrenar desde un checkpoint sin esa restricción o usar Gemini | 2 | 2 | 5 | 20 | **Calificada (decisión del autor, 2026-10-23):** S 2, sin efecto sobre personas; O 2, uso académico declarado; D 5, solo una revisión manual detecta un uso comercial. Bajo el umbral: se monitorea |
| **F-17** | Priorización errónea por una predicción incierta aceptada sin revisión | Una queja mal clasificada no llega a familias ni a la cola, o un banco o una familia quedan mal ordenados | En los casos difíciles (*dev* dirigido) el error sigue en 17–23 % aun revisando el 20 %, y la confianza calibrada vale menos (ECE 0.10–0.14) | Revisión humana con 90 % de cobertura (error aceptado 0.42 % [0.03, 1.06] en el *dev* aleatorio); muestra trimestral a ciegas; avisos de tasa de corrección y de acuerdo con Gemini. **Al 2026-11-28 los controles de detección casi no operan:** la muestra del tercer trimestre lleva 22 de 300; la cola por baja confianza (2 387 casos) no tiene revisiones, así que el aviso de corrección no puede activarse; el κ solo se calcula con las 300 y solo para el último trimestre cerrado; los avisos no llegan a nadie (F-27). El acuerdo semanal con Gemini sí corre (0.970 a 0.982) | 3 | 3 | 7 | 63 | **Recalificada (decisión del autor, 2026-11-28):** D sube de 4 a 7; O 3 sin cambio (error aceptado de 0.42 %). La validación única de la cola con una semana real dio 18.3 % de corrección, debajo del aviso de 28 %. Bajo el umbral: se monitorea. **D vuelve a 4** cuando el κ trimestral se calcule con las 300 revisiones y la cola tenga revisiones cuyos avisos lleguen a alguien |
| **F-18** | Familias mal asignadas por Gemini | Una queja se atribuye a otra familia o no aparece en la suya, y las series y el orden por familia salen mal | Las 11 familias las etiqueta Gemini, con κ de 0.55 a 0.86 contra el autor según la familia | Revalidación contra 300 reseñas anotadas por el autor al cambiar el modelo o el prompt (acuerdo exacto vigente 0.553, piso 0.53; ninguna familia con prevalencia ≥ 5 % bajo el límite inferior de su intervalo); pantalla de revisión de aspectos en el portal, todavía sin muestras revisadas; alertas de deriva por familia desde el 2026-10-25 | 3 | 5 | 5 | 75 | **Calificada (decisión del autor, 2026-10-23):** O 5, κ de 0.55 a 0.86 según la familia; D 5, la revalidación solo corre al cambiar el modelo o el prompt. Bajo el umbral: se monitorea |
| **F-19** | Un pico de negativas se lee como incidente confirmado | El lector atribuye a un incidente o a un tema un pico que puede ser ruido, una quincena o un cambio de volumen | El tablero muestra por día las familias y los tópicos de las negativas, sin una señal de incidentes validada: la detección quedó fuera del alcance (decisión del autor, 2026-10-22). Las alertas de deriva son mensuales y avisan que una serie cambió, no qué pasó | Etiquetas descriptivas, sin alertas de incidentes ni umbrales en la serie diaria. En el portal: aviso permanente en el panel del día ("describe lo que dicen las reseñas negativas de ese día; no es un diagnóstico ni la detección de un incidente"), participación habitual de 28 días al lado de la del día, insignia "Solo modelo", el mismo z robusto del monitor en la vista de anomalía (el tablero y las alertas no se contradicen) y, en la vista por versión, "descriptivo: no hay pruebas de cambio de nivel entre versiones"; las familias declaran su κ (F-18). Controles confirmados en el código el 2026-11-29 | 1 | 1 | 1 | 1 | **Calificada (decisión del autor, 2026-10-26):** S 1, O 1, D 1. Es un hallazgo de la investigación y el producto no está en producción: el riesgo de que se malinterprete un pico es mínimo, perder la funcionalidad no tiene efecto y el conflicto para la entrega del trabajo es muy bajo. Bajo el umbral: se monitorea |
| **F-20** | Sesgo del anotador en las métricas | Las métricas, la calibración y las revisiones del portal heredan el criterio de una sola persona | El oro lo anotó el autor; el segundo anotador solo cubrió 100 reseñas (κ 0.81–0.87) | Guía versionada (`v2.2`); oro *test* a ciegas; muestras del portal a ciegas. La doble revisión entre personas está construida pero **apagada** en la política de riesgo vigente (sin tamaño ni frecuencia). El modo ciego lo garantiza la pantalla de revisión: quien tiene además el rol de analista puede ver la predicción en el Explorador | 2 | 4 | 7 | 56 | **Recalificada (decisión del autor, 2026-11-28):** D sube de 5 a 7 porque la doble revisión no está encendida; O 4 sin cambio. Bajo el umbral: se monitorea. **D vuelve a 5** al encender la doble revisión con una segunda persona |
| **F-21** | Texto nuevo y etiquetas individuales en las tablas de producción | Un dato personal escrito en la revisión o en una alerta queda guardado; las etiquetas por reseña quedan en BigQuery | `hitl_reviews.comment` y `drift_alert_events.note` son texto nuevo; `gold_labels` carga el oro *dev* aleatorio y las 300 reseñas de aspectos, y `hitl_reviews` guarda decisiones por reseña | Comentario y nota pasan por Cloud DLP antes de guardarse (F-22); revisores como hash SHA-256 con sal; en la base de producción, las etiquetas individuales viven en BigQuery, nunca en git, y sin el oro *test*. Desde el 2026-11-30, el respaldo protegido en GCS (`voc-archive`, con retención de 1 año) guarda también esas tablas, el texto sanitizado y el archivo de los experimentos, que sí incluye el oro *test*. En dev no hay CMEK; la cuenta de inferencia tiene `bigquery.dataEditor` en todo el proyecto y la del portal solo escribe en una lista de tablas. Las tablas analíticas no copian el texto del TDS | 5 | 2 | 4 | 40 | **Calificada (decisión del autor, 2026-10-23):** S 5, dato personal, como F-10 y F-11; O 2, tasa de F-01 y comentario opcional; D 4, la sanitización filtra el comentario y la nota, pero un nombre se puede escapar. Bajo el umbral: se monitorea. Los textos libres sin sanitizar se califican en F-22 |

### Portal y operación

| ID | Modo de falla | Efecto | Causa | Controles actuales | S | O | D | RPN | Acción / estado |
| :--- | :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| **F-22** | Un texto libre escrito en el portal trae datos personales | El dato queda guardado en las tablas o en los registros, y algunos campos los ven más personas | El portal pide comentarios, notas, tickets, nombres de tópico y motivos | **Con Cloud DLP** (nombres, correos, teléfonos, tarjetas, CURP, CLABE, RFC y cuentas, desde "posible"): el comentario del revisor y la nota de una alerta; si DLP falla no se guarda nada, y la pantalla pide no copiar el texto de la reseña. **Sin sanitizar:** el ticket de una alerta, el nombre curado de un tópico (lo ven hasta los lectores) y los motivos de políticas, muestras, versiones del oro y acciones sobre modelos (el de una muestra y el de una promoción forzada llegan a Cloud Logging). Solo escriben analistas, revisores y administradores (hoy, el autor). El aviso de pantalla dice que los nombres "se reemplazan", pero DLP no lo garantiza | 5 | 2 | 7 | 70 | **Calificada por los campos sin sanitizar (decisión del autor, 2026-11-28):** S 5, dato personal; O 2, campos cortos que escriben pocas personas; D 7, nada automático revisa esos campos. Bajo el umbral: se monitorea. Mejora propuesta: pasar por DLP el ticket y el nombre del tópico antes de dar acceso a más personas |
| **F-23** | Una cuenta externa entra con más permisos de los que necesita, o sigue entrando después de dejar el proyecto | Alguien que no debe lee reseñas, cambia políticas o lanza acciones sobre modelos | Las cuentas de la presentación son de fuera de la organización (Gmail, `up.edu.mx` y, si se desbloquea, `bbva.com`) | **Verificado:** IAP por correo y, detrás, la API busca el correo en el mapa de roles (rechazo si no está); el mapa va cifrado en la configuración de Pulumi y versionado en Secret Manager. **No hay** caducidad ni revisión automática. Hoy solo entra el autor (confirmado el 2026-11-29); `bbva.com` está bloqueado por su Workspace | 5 | 2 | 5 | 50 | **Calificada (decisión del autor, 2026-11-28):** S 5, leería texto con un posible nombre; O 2, pocas cuentas y todas puestas a mano; D 5, solo la revisión manual lo detecta. Bajo el umbral: se monitorea. **Acción:** revisar el mapa antes de la presentación y al cerrar el proyecto. Responsable: autor |
| **F-24** | La explicación por palabras se lee como la causa del fallo | El lector cree que las palabras resaltadas explican el problema de la app y decide sobre esa base | La oclusión mide cuánto cambia la predicción al quitar cada palabra, no por qué falló algo | Texto fijo bajo la explicación ("Indica qué palabras movieron la predicción del modelo; no es la causa técnica del fallo"); solo en el Explorador, al rol de analista; no aparece en la pantalla de revisión | 2 | 2 | 7 | 28 | **Calificada (decisión del autor, 2026-11-28):** S 2, casi sin efecto sobre personas; O 2, el aviso acompaña cada explicación; D 7, nada detecta cómo se lee. Bajo el umbral: se monitorea |
| **F-25** | Una consulta de búsqueda semántica trae datos personales | Quien busque escribe un nombre o un dato de una persona, y algo de él queda en la infraestructura | La búsqueda acepta texto libre | **Verificado:** la API no guarda ni registra el texto, que solo viaja dentro de GCP al servicio que lo convierte en un vector; consulta de 3 a 300 caracteres. **Residual:** el vector va como parámetro de la consulta a BigQuery y queda en la configuración del trabajo; el buscador no avisa que no se escriban datos personales | 3 | 1 | 10 | 30 | **Calificada (decisión del autor, 2026-11-28):** S 3, lo que queda es un vector, no el texto; O 1, se buscan problemas, no personas; D 10, como nada se guarda, nada puede detectarlo. Bajo el umbral: se monitorea. Mejora propuesta: el aviso en el buscador |
| **F-26** | El texto de la cola de revisión llega a la laptop del autor al etiquetar con Streamlit | Un nombre que la regex no detectó (F-01) sale de GCP a un equipo personal, donde podría quedar en disco; el acceso directo no pasa por los roles ni los registros del portal | La pantalla de revisión del portal resultó inoperable para etiquetar; el autor decidió (2026-11-28) etiquetar en una app local que lee la cola y el texto sanitizado de BigQuery con su cuenta | **Verificado:** la configuración de la app la deja escuchar solo en `localhost` y sin estadísticas de uso. **De diseño, sin verificar porque la app está en construcción:** texto sanitizado solo en memoria (ni CSV ni parquet con texto); muestra a ciegas sin la predicción y ningún caso con explicación; las revisiones van a `hitl_events` y `hitl_reviews` con el hash del revisor y la versión de la guía. Si la app guarda un comentario, debe sanitizarlo como el portal, porque el [contrato](../contracts/analytics_outputs_v3.md) lo exige | 5 | 2 | 7 | 70 | **Calificada (decisión del autor, 2026-11-28):** S 5, identidad parcial; O 2, tasa de F-01 y un solo usuario; D 7, nada automático verifica que no se escriba texto. Bajo el umbral: se monitorea. **D baja a 4 (RPN 40)** cuando una prueba verifique que la app no escribe texto en disco |
| **F-27** | Los avisos de deriva y de calidad del modelo no los recibe nadie | Un cambio en las reseñas de un banco o una degradación del modelo pasan sin atender; las alertas quedan abiertas sin dueño | El único canal es un correo a una cuenta que el autor no revisa; sin repetición ni escalamiento, y el aviso de Cloud Monitoring se cierra solo; las alertas no tienen responsable ni plazo; los fallos de los Jobs, de la ingesta y de DLP no generan aviso | Dos políticas de correo (alertas de deriva y avisos de calidad); bandeja de alertas y resumen en el portal, que hay que ir a mirar; el mensaje queda en Pub/Sub y en BigQuery. **Observado:** las 5 alertas del 2026-11-02 seguían abiertas el 2026-11-28. Un mensaje de prueba sí llegó a la cuenta configurada (2026-10-25); la entrega de los avisos de esas alertas no se ha verificado | 3 | 8 | 5 | **120** | **Sobre el umbral. Abierta (decisión del autor, 2026-11-28):** S 3, efecto indirecto sobre las personas; O 8, pasó con todas las alertas reales; D 5, solo una revisión manual del portal lo detecta. **Acción antes del siguiente despliegue** (responsable: autor): ver el detalle |

## Detalle de las filas

### F-01 Nombres propios en texto libre

**Qué se midió.** En 798 reseñas únicas: 0 tokens de PII estructurada tras la
regex; 0 presentaciones ("me llamo…") o firmas con nombre; 2 reseñas (0.3 %)
cuyo texto contiene un token del nombre de usuario del propio autor. Esas dos no
se revisaron una a una; pueden deberse a palabras comunes.

**Alcance de la conclusión.** Con 0 hallazgos en 798, la tasa de PII que la
regex detecta es menor que ~0.4 % (regla del tres, 95 %). Para reseñas largas
(≥ 40 palabras, solo 63) la cota sube a ~5 %. La regex no puede ver nombres, así
que la ausencia de hallazgos de nombres descansa en heurísticas de presentación,
no en una detección real. El riesgo residual existe.

**Acciones propuestas** (responsable: autor del proyecto):

1. Durante el etiquetado manual del conjunto de oro, añadir un campo
   "contiene nombre propio de una persona" a cada reseña. Da una tasa real y un
   intervalo, no una cota por heurística.
2. Muestreo periódico del TDS (≥ 500 reseñas recientes) con el mismo campo.
3. **Disparador:** si se encuentra al menos un nombre en una muestra de ≥ 500, o
   si la tasa supera 1 %, activar Cloud DLP (`--use-cloud-dlp-api`, ya
   implementado y probado) y reprocesar.

Con las acciones 1 y 2 y el disparador definidos, la detección baja de D=7 a D=4
y el RPN a 60.

**Estado (2026-10-20):** la acción 1 está **hecha**. Con el campo
`nombre_persona` (guía `annotation_guideline_v2.1`) el autor anotó 1 300 reseñas
de `gold_v1` y no encontró ningún nombre: 0 en las 1 000 del bloque aleatorio
y 0 en las 300 del dirigido. La cota superior al 95 % es de ~0.4 %: la regla del
tres con el tamaño efectivo de ~720, porque el bloque aleatorio es estratificado
con pesos desiguales (efecto de diseño de Kish de ~1.4, ver el
[diseño de `gold_v1`](../analytics/labeling/gold_v1_design.md)). Sin el efecto de diseño
sería 0.3 %. Las dos quedan bajo el 1 % del disparador. El
segundo anotador tampoco marcó nombres en sus 100 ítems. No se cumple el
disparador. Ver el [reporte de `gold_v1`](../analytics/labeling/gold_v1_report.md),
secciones 5 y 7.

**Calificación (decisión del autor, 2026-10-20):** O baja de 3 a 2 (no
observado, pero la causa sigue sin control: la regex no ve nombres). D sigue en
7 porque el criterio de arriba exige también la acción 2, que no se ha hecho.
RPN 5 × 2 × 7 = **70**, bajo el umbral: la fila pasa a monitorearse. Con la
acción 2, D bajaría a 4 y el RPN a 40.

**La revisión humana marca el mismo campo** (`nombre_persona`). La muestra a
ciegas de reseñas recientes podría cubrir la acción 2 cuando acumule 500
revisiones; al 2026-11-28 lleva 22.

### F-04 `usuario_hash` y la sal

`infra/__main__.py` usa `DEV_USER_HASH_SALT` cuando `bbva-voc-infra:user_hash_salt`
no está configurado fuera de producción. Esa constante es pública
(`packages/voc-common/src/voc_common/config.py`), así que los hashes se podrían
reproducir. **Estado (2026-10-15):** la sal de `dev` está fijada como secreto de
Pulumi. El stack usa Cloud KMS; con una passphrase vacía y `Pulumi.dev.yaml`
versionado en un repositorio público el secreto habría sido descifrable por
cualquiera, y se descartó antes de escribir la sal.

**Residual:** la sal llega a Cloud Run como variable de entorno en claro y no
desde Secret Manager, así que quien pueda leer el servicio la ve. El portal usa
la misma sal para el seudónimo de quien revisa o cambia algo. Valorar Secret
Manager para entornos que no sean sandbox. Cambiar la sal tras escribir datos
deja hashes inconsistentes entre sí.

### F-27 Avisos que nadie recibe

**Qué pasó.** El monitor emitió 5 alertas de deriva el 2026-11-02, todas sobre
octubre. El 2026-11-28 seguían abiertas y el autor creía que no había avisos,
porque no le había llegado ninguno. Como el mismo canal lleva los avisos de
calidad, la petición de reentrenar tampoco le habría llegado.

**Acciones** (responsable: autor; antes del siguiente despliegue):

1. Cambiar el canal de correo (`alert_email`, cifrado en la configuración de
   Pulumi) a una cuenta que el autor revise.
2. Comprobar que un mensaje de prueba llega a esa cuenta.
3. Atender las 5 alertas abiertas: confirmarlas o descartarlas en el portal, con
   su nota.
4. Revisar la bandeja de alertas cada lunes, después del monitor.

**Seguimiento (2026-11-30).** El despliegue del 2026-11-29 probablemente
restauró la cuenta anterior, porque el valor nuevo no estaba en git. El correo
se fijó otra vez, se desplegó y **el autor confirmó que llegó una alerta de
prueba** (acciones 1 y 2). También decidió que las 5 alertas no requieren acción,
porque no son fallas del modelo; siguen abiertas en el portal. Falta la revisión
semanal (acción 4), así que la calificación no cambia.

**Cuándo se recalifica:** con las tres primeras hechas y la revisión semanal en
marcha, se vuelve a calificar la ocurrencia. El código ya
incluye avisos por fallos de Jobs, errores 5xx de la ingesta y reseñas en la cola
de fallidos (2026-11-30).

## Calificación del *Label Noise Bias* (confirmada con el oro *test*)

Califica el uso de las estrellas como etiqueta de sentimiento y de dos modelos
que la pueden reemplazar. Usa el *dev* aleatorio ampliado con
`gold_v1` ([reporte](../analytics/labeling/gold_v1_report.md), métricas en
[`sentiment_models_gold_v1_metrics.json`](../analytics/sentiment/sentiment_models_gold_v1_metrics.json),
commits `56786f4` y `763b63a`). **Confirmada con el oro *test* (2026-10-22):** el
modelo en producción, RoBERTuito ajustado con la plata de Gemini, pierde 5 de
212 quejas (recall 97.6 %, O = 2, RPN 60), así que queda bajo el umbral.

**Evidencia.** En el oro *dev* aleatorio (n = 794 evaluables: 199 de `gold_v0` y
595 de `gold_v1`; 273 quejas `NEG`). El bloque dirigido no entra en estas cifras:

| Etiqueta de sentimiento | Recall de `NEG` (IC 95 %) | Quejas perdidas | Precisión de `NEG` | κ (IC 95 %) |
| :--- | ---: | ---: | ---: | ---: |
| Estrellas (1–2 `NEG`, 3 `NEU`, 4–5 `POS`) | 66.3 % (62.7–70.2) | 92 de 273 (33.7 %) | 95.3 % | 0.68 (0.65–0.72) |
| TF-IDF + regresión logística, entrenado con la plata | 93.0 % (90.0–95.8) | 19 de 273 (7.0 %) | 94.1 % | 0.87 (0.84–0.90) |
| RoBERTuito ajustado con la plata | 96.0 % (93.8–98.1) | 11 de 273 (4.0 %) | 96.0 % | 0.91 (0.89–0.94) |

* **RoBERTuito** se reentrenó en el Mac con una semilla y sin ninguna reseña de
  las colas del oro. Supera a TF-IDF en κ por +0.04 (IC 95 % [0.02, 0.07]).
* Ponderado por diseño (población), el recall de `NEG` es 66.7 % para las
  estrellas, 94.8 % para TF-IDF y 97.3 % para RoBERTuito: se pierde el 33.3 %, el
  5.2 % y el 2.7 % de las quejas.
* Con el *dev* de 199 ítems, TF-IDF perdía 1 de 45 quejas (2.2 %). Esa cifra
  estaba inflada por el anclaje: esos textos se anotaron primero viendo la
  propuesta de Gemini, de la que TF-IDF aprende.
* Las quejas que las estrellas esconden están en 3★ y 4★: en la plata, el 73.3 %
  de las 3★ y el 28.5 % de las 4★ son `NEG` ([reporte](../analytics/labeling/silver_v0_report.md)).
* El efecto no es de privacidad, sino de omisión: quien se queja con 3★ o 4★ no
  aparece en los agregados de quejas ni llega a priorización.

**Criterio.** Las escalas de arriba miden exposición de datos; para este modo se
leen así:

* **S**, según el daño a los usuarios cuyas quejas no se ven: 1 = ninguna queja
  perdida; 5 = pérdida ocasional; 10 = una clase de usuarios queda invisible de
  forma sistemática.
* **O**, según la fracción de quejas perdidas en el oro (muestra): ≤ 5 % → 2;
  5–15 % → 4; 15–30 % → 6; > 30 % → 7 o más.
* **D**, con la escala de arriba: solo el oro y la revisión humana, a mano y por
  rondas, revelan las quejas perdidas.

| Escenario | S | O | D | RPN | Lectura |
| :--- | :-: | :-: | :-: | :-: | :--- |
| Estrellas como etiqueta | 6 | 7 | 5 | **210** | Sobre el umbral: una de cada tres quejas se pierde (33.7 %). No se usa así en el producto |
| TF-IDF como etiqueta | 6 | 4 | 5 | **120** | Sobre el umbral: se pierde el 7.0 % (con 199 ítems era 2.2 %, O = 2 y RPN 60). No se usa |
| RoBERTuito como etiqueta | 6 | 2 | 5 | 60 | Bajo el umbral: se pierde el 4.0 % (2.7 % ponderado). **Es el modelo en producción** |

* **S = 6** en todos: el daño de cada queja perdida no cambia con el modelo, solo
  su frecuencia. Queda debajo de 8 porque no expone datos ni decide sobre una
  persona.
* **D = 5** en todos: no hay control automático; la detección depende de
  re-anotar oro. Bajaría con un muestreo periódico de reseñas de 3★ y 4★
  contra el modelo. En producción la medición periódica es la muestra trimestral,
  que todavía no se ha completado (F-17).
* **TF-IDF cruza el umbral** con el *dev* ampliado. Ponderado por población
  (5.2 %) queda en el borde entre O = 2 y O = 4.
* **RoBERTuito es el único escenario medido bajo el umbral.** En el *dev* quedaba
  cerca del borde de O = 2 (4.0 % contra 5 %) y con una sola semilla; el oro
  *test* (594 evaluables, 212 `NEG`) no movió O: la semilla en producción pierde
  el 2.4 % de las quejas (la media de las 3 semillas, el 2.5 %).
* **Límites:**
  * *dev* ya no es chico (273 `NEG`; una queja equivale a 0.4 puntos de recall),
    pero las 199 de `gold_v0` conservan el residuo de anclaje que favorece a
    TF-IDF;
  * TF-IDF aprende el criterio de Gemini, incluidos sus sesgos.

## Pendiente: acciones abiertas

No quedan filas por añadir. Lo que falta son acciones, todas a cargo del autor:

| Fila | Acción | Cuándo |
| :--- | :--- | :--- |
| F-27 (sobre el umbral) | Revisar la bandeja cada lunes y recalificar. El canal y la entrega ya se comprobaron | Con la revisión semanal en marcha |
| F-11 | Respaldar los insumos locales y borrar las copias de la laptop | Antes del cierre del proyecto |
| F-23 | Revisar el mapa de roles | Antes de la presentación y al cerrar |
| F-15 | Recalificar si otra cuenta recibe el rol de analista o de administrador | Al dar el acceso |
| F-26 | Probar que la app no escribe texto en disco; con eso D baja a 4 | Al terminar la app |
| F-17 | Completar la muestra a ciegas antes de que cierre el cuarto trimestre (2026-12-31), o el monitor ya no calculará el κ del tercero | Antes del 2026-12-31 |

## Revisión

Revisar esta matriz en cada cambio de política de sanitización, en cada nueva
fuente de datos, al dar acceso al portal a una persona nueva y antes del
despliegue a un entorno que no sea sandbox.
