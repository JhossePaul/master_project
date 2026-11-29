# Etiquetado en Streamlit sobre la cola HITL

La app de anotación del oro (`experiments/analytics/src/voc_analytics/annotation/app.py`) tiene un modo que etiqueta sentimiento sobre la cola de revisión humana de BigQuery, la misma que usa el portal. Las revisiones quedan en `hitl_reviews` con el mismo esquema y la misma semántica que las del portal, así que el monitor las cuenta igual: el κ trimestral de la muestra a ciegas y la tasa de corrección de los casos de baja confianza.

Existe porque la pantalla de revisión del portal resultó lenta para etiquetar cientos de casos: cada guardado esperaba varias escrituras en BigQuery.

## Arranque

Desde `experiments/analytics`:

```bash
./hitl.sh
```

El lanzador lee el correo de `experiments/analytics/.env.hitl` (fuera de git; una línea `HITL_REVIEWER_EMAIL=...`, que debe ser el correo con el que entras al portal) y la sal de Pulumi (`user_hash_salt` del stack `dev`), la misma que usa la API. **No uses la sal del `.env` de la raíz:** es otra, y con ella el sistema te contaría como otro revisor. Esto se comprobó el 2026-11-29: las revisiones del portal coinciden con el correo del autor y la sal de Pulumi, no con la del `.env`. Sin `-- --hitl` la app sigue anotando la cola local del oro, como antes.

| Variable | Para qué | Por omisión |
| :--- | :--- | :--- |
| `HITL_REVIEWER_EMAIL` | Tu correo; solo se usa para calcular el hash del revisor y nunca se guarda | obligatoria |
| `USER_HASH_SALT` | La sal del despliegue, la misma de la API; sale de la configuración secreta de Pulumi | obligatoria |
| `HITL_DATASET` | Dataset de la cola | `bbva_voc_tds` |
| `HITL_PROJECT` | Proyecto de GCP | el de `infra/Pulumi.dev.yaml` |
| `HITL_BATCH` | Casos que se toman por adelantado en cada lote | 20 |
| `HITL_MAX_BYTES` | Tope de bytes facturados de cada consulta | 2 000 000 000 |

Las credenciales son las *Application Default Credentials* de la máquina. Al arrancar, la barra lateral muestra cuántas revisiones previas tiene tu hash. Si en `bbva_voc_tds` muestra cero, el correo o la sal no son los del portal: detente y corrígelos, porque con otro hash el sistema te trataría como otro revisor.

## Cómo se trabaja

La pantalla muestra una reseña a la vez y no espera a BigQuery entre casos.

| Tecla | Acción |
| :--- | :--- |
| `1`, `2`, `3` | NEG, NEU, POS: guarda y pasa al siguiente |
| `0` | No evaluable |
| `F`, `D`, `N` | Marcas *menciona falla*, *duda* y *nombre propio* (se activan antes de elegir la clase) |
| `S` | Saltar el caso |
| `Z` | Corregir la respuesta anterior (si aún no se subió) |
| `U` | Subir ahora |

Las colas salen en el orden del portal, por prioridad: primero la muestra a ciegas del trimestre (prioridad 1) y después los casos de baja confianza. En la muestra a ciegas la pantalla no muestra la predicción. En los asistidos muestra la propuesta del modelo con sus probabilidades y resalta su botón. Ningún caso muestra banco, estrellas, fecha, motivo ni la explicación del modelo.

**Subir.** Las respuestas se suben con el botón «Subir ahora» (`U`) o con «Terminar sesión», que además devuelve a la cola los casos tomados y sin contestar. Streamlit no se entera de que se cerró la pestaña: si cierras sin subir, la próxima vez que arranques la app sube primero lo que quedó en la caché.

## Qué hace por dentro

1. **Toma por adelantado.** En segundo plano toma un lote de casos con una sola escritura de eventos `in_review` y los relee para quedarse con los que de verdad son tuyos. Es el mismo bloqueo de 15 minutos del portal. Sus textos se traen del TDS en una consulta. Cuando quedan menos de la mitad, pide otro lote, y renueva el bloqueo de los casos que llevan más de 12 minutos esperando.
2. **Contesta en local.** Cada respuesta se valida con el contrato de `voc-common` (`HitlReview`) y se agrega al instante a `data/labels/hitl_cache/<dataset>.jsonl`, fuera de git. La caché guarda la fila de la revisión y los saltos; nunca el texto de la reseña.
3. **Sube en dos sentencias.** Las revisiones van a `hitl_reviews` y los eventos `submitted` a `hitl_events`, cada tabla en una sola sentencia de solo inserción. Una respuesta sube solo si el caso sigue en revisión a tu nombre, la misma regla del portal. Si otro revisor lo tomó, la respuesta no sube y queda en `<dataset>.rechazadas.jsonl` para revisarla a mano. Las claves (`review_id` y `<review_id>:submitted`) hacen que un reintento no duplique filas.

El texto de las reseñas solo vive en la memoria del proceso de Streamlit y en el navegador. Las lecturas y escrituras van de la laptop a BigQuery con la cuenta del autor, sin salir de GCP.

### Diferencias con el portal

* **`opened_at`** es el momento en que el caso aparece en pantalla, no el del evento `in_review`. Con los casos tomados por adelantado el evento es anterior a la lectura; así `seconds_spent` mide la lectura real. El monitor no usa estas columnas.
* **Sin comentario libre**: `comment` siempre va nulo. Así no se escribe texto libre, que podría traer datos personales, ni hace falta Cloud DLP en la laptop. Las revisiones previas tampoco tienen comentario y nada lo consume.
* **Solo sentimiento.** La cola de aspectos no tiene casos todavía; la pantalla de aspectos queda pendiente.

## Riesgos que deja este uso

Para la [matriz FMEA](../../governance/ethical_fmea_matrix.md), que mantiene la sesión de gobernanza:

* **Etiquetas individuales en la laptop.** Entre la respuesta y la subida, la caché local guarda la etiqueta, las marcas, `id_resena` y el hash del revisor de cada caso. No guarda texto. Está fuera de git y se borra al subir, salvo el archivo de rechazadas, que hay que revisar y borrar a mano.
* **Respuestas sin subir y bloqueo vencido.** Si pasan más de 15 minutos sin subir, el bloqueo de los casos ya contestados vence y el portal podría ofrecérselos a otro revisor. Si otro los revisa antes, la respuesta de Streamlit no sube y queda en rechazadas. Con un solo revisor el riesgo es bajo; conviene subir con `U` cada tanto.
* **Sal en el entorno.** `USER_HASH_SALT` queda en la variable de entorno de la terminal mientras corre la app. No se guarda en ningún archivo del proyecto.

## Verificación

Antes de usarla sobre `bbva_voc_tds` se probó contra un dataset desechable de dev (`hitl_streamlit_prueba`, con caducidad de 3 días) con el mismo esquema (`bq_schema` de `voc-common`), la vista `hitl_queue` de la infraestructura y 8 casos sintéticos: 4 de la muestra a ciegas y 4 de baja confianza.

* La pantalla tomó los casos en lotes, no mostró la predicción en la muestra a ciegas y sí en los asistidos. Las teclas pulsadas mientras cargaba el siguiente lote no se aplicaron a un caso no visto. «Corregir la anterior» devolvió el caso a la pantalla y «Terminar sesión» devolvió 3 casos a la cola.
* Las 5 revisiones subidas quedaron en `hitl_reviews` con su evento `submitted`. Las mediciones del monitor (`services/ml-inference/src/ml_inference/monitor/quality.py`), corridas sobre ese dataset sin escribir en `model_quality`, calcularon el κ del trimestre con las 4 revisiones de la muestra y la tasa de corrección con el caso asistido.
* Las pruebas (`uv run pytest` desde `experiments/analytics`) cubren el orden de toma, el bloqueo, el modo ciego, la caché sin texto, la subida idempotente, los rechazos y dos ejecuciones concurrentes del script.
