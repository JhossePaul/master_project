# Backlog

Esta es la única lista de pendientes, con corte al 2026-11-30. Lo terminado y sus decisiones están en [`docs/history/`](../history/README.md); el detalle que se retiró, en git (último commit con él: `c623e45`).

## Falta para cerrar

Orden recomendado. Cada cambio de permisos o de infraestructura se aplica con la aprobación del autor y después de revisar su plan.

### 1. Cierre técnico

| # | Qué | Terminado cuando |
| :-: | :--- | :--- |
| T1 | **Desplegar los cambios técnicos del 2026-11-30:** protección del bucket, el dataset y las tablas; avisos de fallas; limpieza de Kaggle y `rescore/`, y la nueva condición de `promote`. Las cuatro suscripciones de Pub/Sub ya existen sin caducidad | El plan no borra ni reemplaza nada y se comprueba en dev |
| T2 | **Reducir los permisos de Cloud Build** en los [pasos de la guía](../operations/deployment.md), con aprobación para cada cambio, y revisar las tres cuentas propietarias | Los builds funcionan sin `storage.admin` de proyecto y el autor confirma qué cuentas deben quedar |

Después de cada sesión de etiquetado se corre el [respaldo de las tablas humanas](../operations/deployment.md#bucket-protegido).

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
| A1 | Abrir `/reporte` y `/gobernanza` con sesión |
| A2 | Etiquetar en Streamlit los 2 137 casos de baja confianza que faltan (decisión del 2026-11-30). Con 338 revisados, el 42.6 % se corrigió; son los menos seguros y no representan la cola. La tasa del monitor cuenta 4 semanas sin ponderar: solo representa la cola si el etiquetado cabe en esa ventana |
| A3 | Completar la muestra a ciegas del cuarto trimestre cuando exista. El primer κ fue de 0.894 [0.841, 0.942], con el umbral de 0.89 |

Después de la corrida de las 9:30 del 2026-12-01 hay que revisar el delta, la primera desde los despliegues del 2026-11-30.

## Fuera del cierre (propuesta)

No bloquean la entrega. Se retoman solo si aparece la condición.

| Qué | Cuándo retomarlo |
| :--- | :--- |
| Borrar las copias locales (FMEA F-11) | Después de T1 y T2 y de decidir si hace falta otra copia fuera del proyecto. Antes, `load-local`, `upload-gold-ids` y la validación de temas diarios tendrían que leer de GCS |
| Plata, oro, modelo y bancos fijos en el código | Con un oro nuevo, otro modelo u otro banco |
| Avisos cuando el delta o el monitor omiten un paso y solo lo registran | Si los avisos de fallas no bastan para verlo |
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
