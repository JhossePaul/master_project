# Backlog

Esta es la única lista de pendientes, con corte al 2026-11-30. Lo terminado y sus decisiones están en [`docs/history/`](../history/README.md); el detalle que se retiró, en git (último commit con él: `c623e45`).

## Falta para cerrar

Orden recomendado. Cada cambio de permisos o de infraestructura se aplica con la aprobación del autor y después de revisar su plan.

### 1. Cierre técnico

| # | Qué | Por qué vale la pena |
| :-: | :--- | :--- |
| T1 | **Recrear las tres suscripciones de Pub/Sub que caducaron y evitar que vuelva a pasar (urgente):** `voc-raw-reviews-dlq-sub`, `voc-incident-alerts-sub` y `voc-model-quality-sub`. Desactivar la caducidad en las cuatro (`expiration_policy` con `ttl` vacío), porque `voc-raw-reviews-sub` también tiene el límite de 31 días sin actividad. Revisar con `pulumi refresh` antes de aplicar: un plan normal no ve que faltan. Después, corregir lo que la matriz de riesgos dice de esa cola | Si el procesamiento de una reseña falla cinco veces, hoy **se perdería**. Las métricas de las dos primeras terminan 31 días después de crearlas y las de la tercera, unos 32. En 41 días no registran ningún mensaje enviado a la cola de fallidos |
| T2 | **Proteger los originales:** en dev, quitar `force_destroy` y `delete_contents_on_destroy` y activar `deletion_protection` en las tablas | `pulumi destroy` todavía borraría el bucket y BigQuery; la [copia protegida](../operations/deployment.md#bucket-protegido) no incluye los datos nuevos |
| T3 | **Repetir el respaldo de las tablas humanas** con un script y correrlo después de cada sesión de etiquetado | Las etiquetas nuevas solo están en BigQuery y no se pueden volver a generar |
| T4 | **Avisar cuando falle un Job o la ingesta** | Hoy solo avisan la deriva y la calidad; el delta que falló el 2026-11-19 solo se veía en MLOps |
| T5 | **Limpiar Kaggle y `rescore/` también cuando una corrida falle**, sin impedir que se retome, y cubrir `rescore/` con el borrado a los 7 días | Esos datos equivalen al texto de las reseñas (FMEA F-13) |
| T6 | **Que `promote` exija por línea de comandos un *re-scoring* completo**, como el botón del portal | Hoy basta con que el candidato tenga predicciones del oro *dev* |
| T7 | **Reducir el `storage.admin` de Cloud Build** al bucket que necesita, comprobando que las imágenes se sigan construyendo, y revisar las tres cuentas propietarias | Cloud Build y las propietarias pueden quitar la retención de la copia |

### 2. Cierre del portal

| # | Qué | Terminado cuando |
| :-: | :--- | :--- |
| P1 | **Revisión de seguridad en dev** | Sin sesión no se llega a la API (el 302 de IAP se comprobó el 2026-11-30); una cuenta con IAP y sin rol recibe 403; un día de registros no tiene texto, búsquedas ni correos; los encabezados están en las respuestas con sesión; `voc-sa-portal-api` no puede escribir en `review_predictions`; y se atendió la revisión de código |
| P2 | **Antes de dar acceso a alguien más:** cambiar el nombre del permiso de IAP, que sale del correo sin sal, y pasar por DLP el ticket, los motivos y los nombres de tópicos, con un aviso en el buscador (FMEA F-22) | Las cuentas de la demo entran con su rol, probadas con días de anticipación, y el texto libre pasa por DLP |
| P3 | **Tabla de costo y documentación** | Hay bytes facturados por pantalla y costo mensual, con `voc-ml-online`; `deployment.md` cubre el portal, las personas, los roles y cómo se publica el reporte; y el contrato v3 incluye `occlusion_v2`, `topic_refit` y la revisión no evaluable |
| P4 | **Presentación** | Hay un guion por sección, el delta del día corrió y la demo local funciona con datos de prueba. Si se muestra el lanzamiento de Jobs, "Re-ajustar tópicos" se probó antes, con aprobación (0 USD) |

### 3. Autor

| # | Qué |
| :-: | :--- |
| A1 | Confirmar que llegó la prueba del correo de avisos (enviada el 2026-11-30) y abrir `/reporte` y `/gobernanza` con sesión |
| A2 | Decidir si etiqueta los 2 137 casos de baja confianza en cola o una muestra aleatoria de unos 200, ponderada con los 338 revisados (42.6 % corregidos; son los menos seguros y no representan la cola). El monitor seguirá sin ponderar su tasa |
| A3 | Completar la muestra a ciegas del cuarto trimestre cuando exista. El primer κ fue de 0.894 [0.841, 0.942], con el umbral de 0.89 |
| A4 | Hacer la lectura final y publicar la versión 1: tag `tesis-v1` y `version`, `commit` y `estado` en `thesis.json` |
| A5 | Borrar de Kaggle el dataset `voc-training-202610260031` (a su cargo) |
| A6 | Aprobar el borrado de cuatro ramas locales y tres *worktrees*; el 2026-11-30 no tenían commits sin mezclar ni cambios: `feature/cierre-tesis-gobernanza-hitl`, `claude/gobernanza-fmea-a205af`, `claude/streamlit-hitl-ad7205` y `claude/tesis-redaccion-d26a4a` |

Después de la corrida de las 9:30 del 2026-12-01 hay que revisar el delta, la primera desde los despliegues del 2026-11-30.

## Fuera del cierre (propuesta)

No bloquean la entrega. Se retoman solo si aparece la condición.

| Qué | Cuándo retomarlo |
| :--- | :--- |
| Borrar las copias locales (FMEA F-11) | Después de T2, T3 y T7 y de decidir si hace falta otra copia fuera del proyecto. Antes, `load-local`, `upload-gold-ids` y la validación de temas diarios tendrían que leer de GCS |
| Plata, oro, modelo y bancos fijos en el código | Con un oro nuevo, otro modelo u otro banco |
| Avisos cuando el delta o el monitor omiten un paso y solo lo registran | Si T4 no basta para verlo |
| Duración y costo del monitor; costo de la ingesta | Si hace falta medir todo el costo; el de la ingesta necesita la exportación de Cloud Billing |
| Días en hora de la Ciudad de México, en lugar de UTC | Si el corte diario afecta una decisión; cambia todas las series |
| Portal en el teléfono y colores de las familias | Si el portal se usa fuera de la computadora o la lectura falla con usuarios |
| Retirar del registro `robertuito_sentiment_v2`, que el autor decidió no promover | Cuando se registre otro candidato |
| Pruebas de punta a punta con Playwright | Si el portal sigue cambiando después de la entrega |
| Detección de incidentes | Trabajo futuro de la tesis |

Las cinco alertas de deriva de octubre no requieren acción (decisión del autor, 2026-11-30).

## Reglas para cada cambio

* Se pregunta al autor antes de gastar dinero (Gemini o consultas de más de 5 GB), aplicar infraestructura, cambiar un contrato o una tabla, dar acceso a alguien, borrar datos o enviar texto fuera de GCP.
* Nunca van a git el texto de las reseñas ni las etiquetas individuales, tampoco como datos de prueba.
* Los datos pasan entre capas con los modelos de `voc-common`. Las dependencias se agregan con `uv add --package`.
* Un pendiente terminado se quita de esta lista, y solo se anota en `docs/history/` si deja una decisión.

```bash
uv run ruff check . && uv run ruff format --check .
uv run pyrefly check
uv run bandit -c pyproject.toml -r .
```

También se corren las pruebas de cada paquete, con los umbrales de [`ci.yaml`](../../.github/workflows/ci.yaml). Si cambia el portal, desde `web/portal/`: `npm run check`, `npm test` y `npm run build`.
