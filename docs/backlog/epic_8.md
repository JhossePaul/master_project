# EPIC-8: Pendientes técnicos

* **Estado (2026-11-30):** abierta como lista. Siguen el 13 (confirmar el correo), desplegar el 3 antes del 2027-01-01 y el 1 (repetir el respaldo al etiquetar y proteger los originales). El autor lleva el 25 (etiquetado). El resto no bloquea la entrega.
* **Cerrados el 2026-11-30:** el 5 (la carga inicial terminó, así que el choque de nombres ya no puede ocurrir), el 22 (el Explorador oculta la predicción de los casos a ciegas sin revisar) y el 24 (el κ toma una sola revisión por caso). Del 16 se quitaron las corridas colgadas, que eran un falso diagnóstico: `inference_runs` guarda una fila al empezar y otra al terminar, y todas tienen su fila final. El etiquetado en Streamlit (antes 12) está en uso ([guía](../analytics/labeling/hitl_streamlit.md)) y la muestra del tercer trimestre está completa.
* **Antes:** Reúne deudas que no bloquean cerrar EPIC-6 ni empezar EPIC-7; se atienden al final del proyecto o cuando una de ellas empiece a costar.
* **Regla:** una deuda entra aquí con su motivo y su efecto; si se decide no atenderla, se tacha con la fecha y el criterio.

---

## Pendientes

| # | Pendiente | Por qué importa | Origen |
| :-: | :--- | :--- | :--- |
| 1 | **Mantener y completar el respaldo.** El 2026-11-30 se copió a `voc-archive-<proyecto>`, fuera del stack y con retención de 1 año ([guía](../operations/deployment.md#bucket-protegido)): los insumos de EPIC-5, los modelos y 26 tablas de BigQuery, con su contenido verificado. Falta: (a) repetir la copia de las tablas humanas después de cada sesión de etiquetado; (b) limitar el `storage.admin` de Cloud Build, que puede quitar la retención, y revisar las tres cuentas propietarias del proyecto; (c) quitar `force_destroy` y `delete_contents_on_destroy` en dev y activar `deletion_protection`; (d) que `load-local`, `upload-gold-ids` y la validación de temas diarios lean de GCS | La copia es una foto y los originales todavía se pueden borrar | EPIC-6, 6.6; respaldo del 2026-11-30 |
| 2 | **Borrar las copias locales** que usó la carga (FMEA F-11), con la aprobación del autor, después del pendiente 1 y de decidir si hace falta otra copia fuera de la región o del proyecto | Mantener texto de reseñas en una laptop es el riesgo que F-11 acota; hoy es la única copia fuera del proyecto de GCP | EPIC-6, antes paso 13 de los pendientes en dev |
| 3 | **Desplegar el precio de Gemini por fecha antes del 2027-01-01.** El código pasa solo de 0.75 y 3.75 USD por millón de tokens (entrada y salida) a 1.50 y 7.50 el 2027-01-01, según la [tarifa oficial](https://cloud.google.com/vertex-ai/generative-ai/pricing), y ajusta con ella los costos estimados. `GEMINI_PRICE_IN` y `GEMINI_PRICE_OUT` siguen sirviendo para fijar otra tarifa, siempre las dos. El tope de la plata reciente pasó de 2 a 3 USD (decisión del autor, 2026-11-30), porque 20 000 textos pasarán de ~0.96 a ~1.92 USD | Sin desplegarlo, en 2027 el costo registrado sería la mitad del real y los topes dejarían gastar cerca del doble | Auditoría de EPIC-6; código del 2026-11-30 |
| 4 | **Plata y oro anclados al archivo de EPIC-5** (`archive/epic5/labels/silver_v0/`, `gold_epic5_v1`) | Cada reentrenamiento parte de la misma plata y del mismo oro *dev*; un oro nuevo (7.10) exige cambiar `GOLD_VERSION` y subir sus ids de exclusión | Auditoría de EPIC-6 |
| 6 | **Avisos de los caminos que hoy solo dejan un log**: sin vocabulario, sin cliente de Gemini o sin modelo de tópicos, el delta y el monitor siguen | Un hueco de datos puede pasar sin que nadie lo vea | Auditoría de EPIC-6 |
| 7 | **Un solo modelo y bancos fijos** (`robertuito-sentiment` en Vertex, `BankKey`) | Agregar otro modelo o banco exige cambiar código | Auditoría de EPIC-6 |
| 8 | **El monitor no escribe en `inference_runs`** | MLOps (7.9) infiere su última corrida de `kpi_estimates` y no tiene su duración, su memoria ni su costo | Planificación de EPIC-7 (2026-10-25) |
| 9 | **La ingesta no registra costo** (`ingestion_runs_log_v2`) | AIOps (7.9) muestra la duración derivada y el costo como "sin dato"; medirlo exigiría la exportación de Cloud Billing | Planificación de EPIC-7 (2026-10-25) |
| 10 | **Días en hora de la Ciudad de México** en vez de UTC: `DATE(fecha, 'America/Mexico_City')` en `daily_topic_labels`, en las series diarias de la API y en todas las vistas y tablas que agrupan por día o por mes (`kpi_estimates`, `drift_metrics`), con la validación de temas diarios repetida contra los experimentos | Una reseña de las 20:00 de CDMX cuenta en el día siguiente, y eso mueve reseñas entre días en las series y en el top 5 diario. Decisión del autor (2026-10-25): no le encanta UTC, pero cambiarlo exige tocar todas las vistas que se consumen; mientras tanto el portal rotula el eje "día (UTC)" | Cuestionario de diseño de EPIC-7 (L-05) |
| 11 | **Portal amigable en el teléfono** (ver la sección "Portal móvil") | La decisión `L-04` fijó escritorio primero: por debajo de 1 024 px solo la landing y las tarjetas se leen en una columna, y el HITL, el Explorador y la administración piden una pantalla más ancha | Revisión de la landing en dev (2026-10-26) |
| 13 | **Confirmar que llega un correo de alerta.** El correo se fijó otra vez el 2026-11-30 y su valor cifrado está en git (`ea263cf`); el despliegue de `06d758e` lo aplicó al canal ese mismo día. Las cinco alertas de deriva de octubre no requieren acción (decisión del autor, 2026-11-30): no son fallas del modelo, así que no se reentrena ni se cambian umbrales. Siguen como abiertas en `/alertas` | Sin comprobar el correo no se sabe si alguien se entera de la siguiente alerta | Revisado el 2026-11-30 |
| 14 | **Probar un Job real desde el botón de MLOps**: **con aprobación del autor**, lanzar "Re-ajustar tópicos" (costo $0) y ver su corrida en `inference_runs` con quién y por qué. El botón solo se habilita con `topic_refit_trigger = manual` | El lanzamiento desde el portal solo se probó con datos de muestra y en local; al 2026-11-30 no hay ninguna corrida de ese tipo | Paso 8 de EPIC-7 |
| 15 | **Nombre del permiso de IAP por persona**: `voc-portal-iap-<10 hex>` sale del SHA-256 del correo sin sal y se puede adivinar por diccionario (aparece en el estado de Pulumi). Cambiarlo a un HMAC con clave propia o a un índice estable | Cambiar el nombre recrea el permiso de cada persona; conviene hacerlo antes de dar acceso a alguien más que el autor | Paso 1 de EPIC-7 |
| 16 | **Candidato sin cierre en el registro**: el autor decidió no promover `robertuito_sentiment_v2` (κ *dev* 0.937 contra 0.933 del vigente), pero sigue como candidato en `model_versions` | El registro no muestra la decisión, que hoy solo consta en el reporte | Revisión del 2026-11-28 |
| 17 | **Paleta de las familias**: al apilarlas en el cockpit, las de tonos vecinos (falla general y lentitud, ambas verdes) se distinguen poco | Lectura de las gráficas; afecta el color de las once familias en la guía visual | Paso 3 de EPIC-7 |
| 18 | **Texto libre sin Cloud DLP**: el ticket de una alerta, el nombre curado de un tópico (lo ve el lector) y los motivos de los cambios no pasan por DLP; el buscador no avisa que no se escriban datos personales, y el aviso de la revisión promete un reemplazo que DLP no garantiza | FMEA F-22 (RPN 70) | Gobernanza (2026-11-29) |
| 19 | **Limpieza automática de Kaggle y de `rescore/`**: el dataset y `rescore/<corrida>/texts/` solo se borran si la corrida termina bien, y el ciclo de vida de 7 días no cubre `rescore/`. El autor se encarga de borrar `voc-training-202610260031` (2026-11-30) | FMEA F-13: los ids de *tokens* se pueden volver a convertir en texto, así que equivalen a subir texto | Gobernanza (2026-11-29) |
| 20 | **`promote` por línea de comandos no exige un *re-scoring* verificado** (el botón del portal sí) | Se puede promover un candidato sin el histórico re-calificado | Gobernanza (2026-11-29) |
| 21 | **Sin avisos por fallos de Jobs, de la ingesta o de DLP**: solo avisan la deriva y la calidad del modelo | Un delta fallido (como el del 2026-11-19) solo se ve al mirar MLOps | Gobernanza (2026-11-29) |
| 23 | **Cifras de los reportes que la tesis corrigió**: el *gap* por banco del KPI adoptado (+0.10 a +0.26, no +0.27), el estrechamiento de PPI por banco (1.5 a 5.7 veces), el error con 20 % de revisión (~17–18 %) y la tasa de nombres propios (0 en 1 000, cota 0.3 %, contra el ~0.4 % de la Model Card y la FMEA) | Que los informes de `docs/analytics/`, la Model Card y la tesis digan lo mismo | Tesis (2026-11-29) |
| 25 | **Seguimiento de la calidad**: el 2026-11-30 el κ fue de 0.894 [0.841, 0.942] (n = 299, umbral 0.89) y la tasa de corrección, de 65.6 % (n = 32, aviso sobre 28 %). El autor etiqueta en Streamlit la cola de baja confianza. Al cierre del 2026-11-30 había 338 revisados y 2 137 en cola; con los 338, la tasa es del 42.6 % (144). Son los menos seguros (confianza de hasta 0.65), así que no representan la cola. Por decidir: revisarla toda, o estimar la tasa con una muestra aleatoria de lo que falta, ponderada con lo revisado. Con cualquiera de las dos hay que acordar cómo leer la señal del monitor, que cuenta las revisiones de 4 semanas sin ponderar. Después, completar la muestra a ciegas del cuarto trimestre cuando el monitor la arme | El κ está casi en el umbral, que cae dentro de su intervalo. Estas revisiones no cambian el κ, que sale de la muestra a ciegas | Monitor del 2026-11-30 |
| 26 | **Ramas y *worktrees* terminados**: `feature/cierre-tesis-gobernanza-hitl` y tres `claude/*` con su carpeta en `.claude/worktrees/`. Comprobar que no tengan cambios sin mezclar y borrarlos con la aprobación del autor | Duplican el repositorio y confunden las búsquedas | Revisión del 2026-11-30 |

---

## Portal móvil

* **Estado (2026-10-26):** pendiente, sin fecha. Decisión del autor: hacer el portal amigable en el teléfono después de cerrar EPIC-7; hoy se diseña para escritorio y para proyectar (`L-04`, opción a).
* **Alcance propuesto:**
  * **Navegación:** en pantallas de menos de 768 px, el menú lateral pasa a un cajón que se abre desde el encabezado; la barra de filtros globales se pliega en un botón "Filtros".
  * **Landing, Reporte y Cockpit:** una columna; las gráficas ocupan el ancho completo, con etiquetas legibles y zoom táctil en las series de dygraphs.
  * **Tablas** (Explorador, Alertas, MLOps): filas como tarjetas o desplazamiento horizontal con la primera columna fija.
  * **HITL:** una revisión por pantalla con botones grandes y atajos táctiles; el modo ciego y el asistido se conservan.
  * **Administración:** puede quedar solo en escritorio, con el aviso actual, porque cambiar políticas desde el teléfono no es un caso de uso.
* **Criterios de terminado:**
  * `axe` sin violaciones a 375 px en todas las secciones que se habiliten;
  * objetivos táctiles de al menos 44 px;
  * sin desplazamiento horizontal de la página;
  * una prueba por sección con la ventana a 375 × 812;
  * la guía visual (sección 8.3) y el cuestionario (`L-04`) actualizados con lo que se decida.
* **Antes de empezar:** revisar con el autor qué secciones sí valen la pena en el teléfono; esta lista es una propuesta.

---
