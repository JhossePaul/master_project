# EPIC-8: Pendientes técnicos

* **Estado (2026-11-28):** abierta como lista. Los pendientes 12 (etiquetar en Streamlit) y 13 (atender las alertas abiertas) son los urgentes.
* **Antes:** Reúne deudas que no bloquean cerrar EPIC-6 ni empezar EPIC-7; se atienden al final del proyecto o cuando una de ellas empiece a costar.
* **Regla:** una deuda entra aquí con su motivo y su efecto; si se decide no atenderla, se tacha con la fecha y el criterio.

---

## Pendientes

| # | Pendiente | Por qué importa | Origen |
| :-: | :--- | :--- | :--- |
| 1 | **Respaldar en GCS los insumos locales de EPIC-5** (`experiments/analytics/data/`: backfill del 2026-10-22, pesos, curaduría de tópicos, colas del oro, `daily_topics_v0`) y que `load-local`, `upload-gold-ids` y la validación de temas diarios lean de GCS | La carga depende de la máquina del autor y los archivos no tienen respaldo en la nube. Decisión del autor (2026-10-25): fue un error de diseño; se corrige aquí, sin detener el cierre de EPIC-6 | EPIC-6, 6.6 |
| 2 | **Borrar las copias locales** que usó la carga (FMEA F-11), después del pendiente 1 | Mantener texto de reseñas en una laptop es el riesgo que F-11 acota | EPIC-6, antes paso 13 de los pendientes en dev |
| 3 | **Precio de Gemini en la infraestructura:** pasar `GEMINI_PRICE_IN` y `GEMINI_PRICE_OUT` como configuración del stack | Hoy el precio por defecto vive en `ml-inference` y se cambia con variables de entorno a mano; el introductorio vence el 2026-12-31 | Auditoría de EPIC-6 (2026-10-25) |
| 4 | **Plata y oro anclados al archivo de EPIC-5** (`archive/epic5/labels/silver_v0/`, `gold_epic5_v1`) | Cada reentrenamiento parte de la misma plata y del mismo oro *dev*; un oro nuevo (7.10) exige cambiar `GOLD_VERSION` y subir sus ids de exclusión | Auditoría de EPIC-6 |
| 5 | **`topics-refit` con la tabla de versiones vacía** propone `topics_v1`, el mismo nombre que carga `load-local` | Solo pasa si el re-ajuste corre antes de la carga; el orden de 6.6 lo evita | Auditoría de EPIC-6 |
| 6 | **Avisos de los caminos que hoy solo dejan un log**: sin vocabulario, sin cliente de Gemini o sin modelo de tópicos, el delta y el monitor siguen | Un hueco de datos puede pasar sin que nadie lo vea | Auditoría de EPIC-6 |
| 7 | **Un solo modelo y bancos fijos** (`robertuito-sentiment` en Vertex, `BankKey`) | Agregar otro modelo o banco exige cambiar código | Auditoría de EPIC-6 |
| 8 | **El monitor no escribe en `inference_runs`** | MLOps (7.9) infiere su última corrida de `kpi_estimates` y no tiene su duración, su memoria ni su costo | Planificación de EPIC-7 (2026-10-25) |
| 9 | **La ingesta no registra costo** (`ingestion_runs_log_v2`) | AIOps (7.9) muestra la duración derivada y el costo como "sin dato"; medirlo exigiría la exportación de Cloud Billing | Planificación de EPIC-7 (2026-10-25) |
| 10 | **Días en hora de la Ciudad de México** en vez de UTC: `DATE(fecha, 'America/Mexico_City')` en `daily_topic_labels`, en las series diarias de la API y en todas las vistas y tablas que agrupan por día o por mes (`kpi_estimates`, `drift_metrics`), con la validación de temas diarios repetida contra los experimentos | Una reseña de las 20:00 de CDMX cuenta en el día siguiente, y eso mueve reseñas entre días en las series y en el top 5 diario. Decisión del autor (2026-10-25): no le encanta UTC, pero cambiarlo exige tocar todas las vistas que se consumen; mientras tanto el portal rotula el eje "día (UTC)" | Cuestionario de diseño de EPIC-7 (L-05) |
| 11 | **Portal amigable en el teléfono** (ver la sección "Portal móvil") | La decisión `L-04` fijó escritorio primero: por debajo de 1 024 px solo la landing y las tarjetas se leen en una columna, y el HITL, el Explorador y la administración piden una pantalla más ancha | Revisión de la landing en dev (2026-10-26) |
| 12 | **Etiquetar en Streamlit sobre la cola de BigQuery** (urgente; ver la sección "Etiquetado en Streamlit"). La app quedó lista y **la muestra a ciegas del tercer trimestre se completó el 2026-11-29** (300 de 300, más 32 casos de baja confianza); el monitor calcula el κ en su siguiente corrida semanal. **Fecha límite: 2026-12-31**: el monitor calcula el κ solo del último trimestre cerrado y con la muestra completa, así que si las 300 del tercer trimestre no están revisadas al cerrar el año, ese κ no se calcula nunca. Reemplaza al antiguo "HITL sin espera" | El autor declaró la pantalla de revisión del portal inoperable para etiquetar (2026-11-28). Sin etiquetas no se calcula el κ trimestral del monitor: la muestra a ciegas del tercer trimestre lleva 22 de 300 revisiones | Decisión del autor (2026-11-28) |
| 13 | **Atender las primeras alertas de deriva reales** (urgente): el monitor emitió 5 el 2026-11-02, todas de octubre y todas abiertas (Azteca: familias de atención y de dinero y cargos, y vocabulario fuera del léxico; BBVA: atención; Santander: diseño visual; z entre 4.4 y 7.7 con umbral 4). Revisarlas en `/alertas`, confirmarlas o descartarlas, y comprobar que llegó el correo: el canal de avisos manda a la cuenta de `alert_email` en Pulumi, que no es la cuenta de Gmail conectada a esta sesión, y en esa no hay ningún aviso | El autor creía que no había avisos porque no le llegó nada; el correo no se ha verificado y las alertas siguen sin dueño. Con ellas también se revisan los parámetros que la administración dejó nulos (tope semanal, subida y doble revisión) | Paso 7 de EPIC-7; revisión del 2026-11-28 |
| 14 | **Cerrar MLOps en dev** (paso 8 de EPIC-7): aplicar la infraestructura (permisos de la API sobre los cuatro Jobs y sobre `ml_artifacts/`), desplegar la imagen, comprobar que el registro muestra `robertuito_sentiment_v1` promovido con sus métricas y, **con aprobación del autor**, lanzar "Re-ajustar tópicos" desde el botón (costo $0) y ver su corrida en `inference_runs` con quién y por qué | La API, `ml-inference` y el portal se probaron con datos de muestra, con lectores falsos y en local; lo que no se ejerció es el Job real lanzado por la cuenta de la API y las lecturas contra `model_versions` y `model_quality` de dev. El botón de re-ajuste de tópicos solo se habilita con `topic_refit_trigger = manual` | Paso 8 de EPIC-7 (2026-10-26) |
| 15 | **Nombre del permiso de IAP por persona**: `voc-portal-iap-<10 hex>` sale del SHA-256 del correo sin sal y se puede adivinar por diccionario (aparece en el estado de Pulumi). Cambiarlo a un HMAC con clave propia o a un índice estable | Cambiar el nombre recrea el permiso de cada persona; conviene hacerlo antes de dar acceso a alguien más que el autor | Paso 1 de EPIC-7 |
| 16 | **Corridas de entrenamiento colgadas y candidato sin decidir**: `inference_runs` tiene 3 corridas `training` del 2026-10-25 y 26 que se quedaron en `running`, y `model_versions` tiene `robertuito_sentiment_v2` como candidato (κ *dev* 0.937 contra 0.933 del vigente) sin promover ni descartar | MLOps muestra trabajos que no corren, y el candidato queda en el registro sin una decisión registrada | Revisión del 2026-11-28 |
| 17 | **Paleta de las familias**: al apilarlas en el cockpit, las de tonos vecinos (falla general y lentitud, ambas verdes) se distinguen poco | Lectura de las gráficas; afecta el color de las once familias en la guía visual | Paso 3 de EPIC-7 |
| 18 | **Texto libre sin Cloud DLP**: el ticket de una alerta, el nombre curado de un tópico (lo ve el lector) y los motivos de los cambios no pasan por DLP; el buscador no avisa que no se escriban datos personales, y el aviso de la revisión promete un reemplazo que DLP no garantiza | FMEA F-22 (RPN 70) | Gobernanza (2026-11-29) |
| 19 | **Limpieza de Kaggle y de `rescore/`**: el dataset `voc-training-202610260031` sigue en Kaggle, y el dataset y `rescore/<corrida>/texts/` solo se borran si la corrida termina bien; el ciclo de vida de 7 días no cubre `rescore/`. A Kaggle van ids de *tokens* que se pueden volver a convertir en texto con el tokenizador público, así que equivale a subir texto | FMEA F-13; borrar el dataset es acción del autor | Gobernanza (2026-11-29) |
| 20 | **`promote` por línea de comandos no exige un *re-scoring* verificado** (el botón del portal sí) | Se puede promover un candidato sin el histórico re-calificado | Gobernanza (2026-11-29) |
| 21 | **Sin avisos por fallos de Jobs, de la ingesta o de DLP**: solo avisan la deriva y la calidad del modelo | Un delta fallido (como el del 2026-11-19) solo se ve al mirar MLOps | Gobernanza (2026-11-29) |
| 22 | **Quien tiene los roles de analista y revisor ve en el Explorador la predicción de un caso de la muestra a ciegas** | Rompe el modo ciego para esa persona; hoy solo afecta al autor | Gobernanza (2026-11-29) |
| 23 | **Cifras de los reportes que la tesis corrigió**: el *gap* por banco del KPI adoptado (+0.10 a +0.26, no +0.27), el estrechamiento de PPI por banco (1.5 a 5.7 veces), el error con 20 % de revisión (~17–18 %) y la tasa de nombres propios (0 en 1 000, cota 0.3 %, contra el ~0.4 % de la Model Card y la FMEA) | Que los informes de `docs/analytics/`, la Model Card y la tesis digan lo mismo | Tesis (2026-11-29) |
| 24 | **Revisiones duplicadas del portal**: 3 casos de la muestra a ciegas tienen dos filas con el mismo `review_id` en `hitl_reviews` (insertadas con milisegundos de diferencia el 2026-10-26 y 27, desde la pantalla del portal). El monitor las une por `item_id` y las contaría dos veces. Deduplicar por `review_id` en la consulta del κ (`monitor/quality.py`) | Las etiquetas duplicadas son idénticas, así que el κ apenas cambia; la regla de solo inserción no debería dejar pasar un reintento | Verificación del etiquetado (2026-11-29) |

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

## Etiquetado en Streamlit

* **Estado (2026-11-29):** implementado y probado contra un dataset desechable; falta la primera sesión real sobre `bbva_voc_tds`, con la aprobación del autor. Uso, diseño y riesgos en [`hitl_streamlit.md`](../analytics/labeling/hitl_streamlit.md). Decisión del autor (2026-11-28): la pantalla de revisión del portal no sirve para etiquetar (lenta, incómoda); se etiqueta con la app de Streamlit de los experimentos (`experiments/analytics/src/voc_analytics/annotation/app.py`), que el autor ya usó para el oro. La propuesta anterior ("HITL sin espera", con Firestore o Redis) se descarta; queda en el historial de git.
* **Decisiones del autor (2026-11-28):**
  * `voc-common` entra como dependencia de ruta del proyecto de experimentos: las filas se validan con los mismos contratos que la API;
  * sin comentario libre (`comment` nulo): no hace falta Cloud DLP en la laptop;
  * el hash del revisor usa la misma sal que la API (`USER_HASH_SALT`), y la app muestra cuántas revisiones previas tiene ese hash;
  * pantalla fluida: los casos se toman por lotes en segundo plano, cada respuesta va a una caché local sin texto y se sube con un botón o al terminar la sesión;
  * el orden es el de la prioridad del portal (primero `monitor_sample`, después `low_confidence`);
  * solo sentimiento; aspectos queda pendiente hasta que haya casos.
* **Qué había:** la app leía una cola local (`data/labels/gold_v0/queue.parquet`) y escribía un CSV local. La cola real vive en BigQuery (`hitl_items`, `hitl_events`, vista `hitl_queue`) y las revisiones van a `hitl_reviews`, que es lo que leen el monitor (κ trimestral, tasa de corrección) y el reentrenamiento.
* **Lo que falta al 2026-11-28** (conteo en dev):
  * **sentimiento a ciegas (`monitor_sample`, tercer trimestre): 281 pendientes** (280 en cola y 1 abierta) de 300; hechas 22. El κ del trimestre solo se calcula con las 300 revisadas. La del cuarto trimestre (otras 300) se crea al cerrar el 2026-12-31;
  * **sentimiento asistido (`low_confidence`): 2 387 en cola**, sin ninguna revisada, y crecen unas 400 a 600 por semana. No bloquean el κ; alimentan la tasa de corrección y el reentrenamiento;
  * **aspectos: 0** (no se ha creado ninguna muestra);
  * **curaduría de tópicos: 0** (no hay versión de tópicos más nueva que `topics_v1`; el re-ajuste es manual).
* **Alcance propuesto:**
  1. un modo de la app que tome casos de `hitl_queue` (por motivo y prioridad) con el mismo bloqueo de 15 minutos, lea el texto sanitizado del TDS y escriba en `hitl_events` y `hitl_reviews` con el mismo esquema, el hash del revisor y la versión de la guía;
  2. el modo ciego se respeta: `monitor_sample` nunca muestra la predicción; sin explicación en ningún caso;
  3. el texto se queda en la máquina del autor solo en memoria (ni CSV ni parquet con texto), con la cuenta del autor y dentro de GCP;
  4. primero `monitor_sample`, luego `low_confidence`.
* **Hecho (2026-11-29):** en un dataset desechable con el esquema de `bbva_voc_tds`, las revisiones hechas en Streamlit quedaron en `hitl_reviews` y las mediciones del monitor las contaron (κ con la muestra completa y tasa de corrección). Falta la fila de la matriz FMEA (la agrega la sesión de gobernanza; los riesgos están en el documento de uso).
* **Terminado cuando:** las revisiones hechas en Streamlit aparecen en `hitl_reviews` y el monitor las cuenta igual que las del portal (prueba con un dataset desechable), y la fila de la [matriz FMEA](../governance/ethical_fmea_matrix.md) sobre texto en la laptop cubre este uso.
