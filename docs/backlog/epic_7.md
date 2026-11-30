# EPIC-7: Portal de consumo, HITL y gobernanza (API y frontal web)

* **Estado (2026-11-30):** **Portal funcional y desplegado en dev** desde el 2026-10-26. El reporte, la gobernanza y el etiquetado en Streamlit están terminados. Faltan el cierre (7.12) y publicar la versión 1 del reporte (7.4).
* **El HITL del portal no sirve para etiquetar** (decisión del autor, 2026-11-28): la pantalla es lenta e incómoda y el autor prefiere etiquetar en Streamlit. Las pantallas siguen desplegadas, pero se etiqueta en Streamlit sobre la misma cola de BigQuery ([guía](../analytics/labeling/hitl_streamlit.md)).
* **Recorte del 2026-11-28:** se quitaron del backlog los archivos de los pasos terminados (0 a 9), el anexo B y el cuestionario de diseño. Las decisiones de diseño viven en la [guía visual](../design/visual_guide.md) y el [stack](../design/frontend_stack.md); el detalle de cada paso, en el historial de git (último commit con ellos: `5fbff2c`).
* **Dependencias:** [EPIC-6](epic_6.md) (tablas, políticas y Jobs, según el [esquema v3](../contracts/analytics_outputs_v3.md)) y el [registro de decisión](../analytics/decision_record.md).
* **Directorios:** `services/api-backend/` (FastAPI, también sirve el portal), `web/portal/` (React, TypeScript y Vite), `services/ml-inference/` (`voc-ml-online`), `docs/governance/`, `docs/thesis/` (texto del reporte) y `docs/tesina/` (versión en LaTeX).

---

## ✅ Lo terminado

| Feature | Qué quedó |
| :--- | :--- |
| 7.0 Preparación | Bloqueantes resueltos; `pulumi-gcp` 8.x; IAP directo en Cloud Run |
| 7.1 API y 7.2 Acceso | `voc-api-backend` detrás de IAP; cuatro roles desde un mapa cifrado en Pulumi; ningún lector recibe texto (prueba con centinela) |
| 7.3 Landing | Navegación por rol, estado de los datos, avisos |
| 7.5 Cockpit | Vistas diaria, de evolución y de tópicos; *gap* en estrellas con PPI; pestaña por versión |
| 7.6 Explorador | Tabla con filtros, búsqueda semántica y explicación por oclusión (`voc-ml-online`) |
| 7.7 HITL | Sentimiento (modo ciego y asistido), aspectos, curaduría de tópicos y pestaña Muestras. **Inoperable para etiquetar** (ver arriba) |
| 7.8 Alertas de deriva | Bandeja, detalle y transiciones auditadas |
| 7.9 MLOps y AIOps | Señales de calidad, registro de modelos y acciones (reentrenar, *re-scoring*, promover, *rollback*, re-ajustar tópicos) |
| 7.11 Gobernanza | Model Card 0.3, Data Card 0.4 y FMEA al día (2026-11-30), con las filas del etiquetado en Streamlit y de los avisos que nadie recibe |
| 7.4 Reporte | Capítulos, 16 figuras y 19 ecuaciones en `/reporte`; tesina en LaTeX y PDF generada del mismo texto ([`docs/tesina/`](../tesina/README.md)). El 2026-11-30 se separaron antecedentes, metodología y resultados y se hizo la revisión final de consistencia. Las decisiones de redacción y su historia están en el historial de git (`12_reporte_tesis.md`, último commit con él: `029f204`). **Falta publicar la versión 1** (ver abajo) |
| Página `/gobernanza` | Model Card, Data Card y matriz de riesgos en el portal |
| 7.10 Administración | `risk_policy` y `drift_policy` versionadas, historial y oro desde el HITL |

Las verificaciones en dev que no bloquean están en [EPIC-8](epic_8.md) (pendientes 13 a 15).

## ⏳ Lo que falta

| Paso | Feature | Estado | Detalle |
| :-: | :--- | :--- | :--- |
| 11 | 7.12 Pruebas, revisión de seguridad, costo y cierre | Pendiente (las *quality gates* pasan en CI; faltan la revisión de seguridad en dev, la tabla de costo y la documentación) | [`11_cierre_y_pruebas.md`](epic_7/11_cierre_y_pruebas.md) |
| — | 7.4 Publicar la versión 1 del reporte | Pendiente del autor: lectura final, tag `tesis-v1` y `version`, `commit` y `estado` en `thesis.json` (los enlaces al repositorio quedan fijos a ese commit). Antes de entregar, aclarar la base de «una de cada tres» de Molla et al. en 2.1 | — |

## 🧭 Principios que siguen valiendo

* **Agregados separados de texto:** el reporte y el cockpit muestran solo agregados; las reseñas se leen en el Explorador y en el HITL.
* **Sin anclaje en la revisión:** el HITL nunca muestra la explicación, y `monitor_sample` se revisa a ciegas, sin la predicción del modelo. Vale también para Streamlit.
* **Cada número con su procedencia:** versión de modelo, de política y de guía; intervalo cuando es una estimación PPI.
* **Configurar es crear una versión**, con quién (hash) y por qué.

## Checklist de aceptación

* [x] Portal privado con IAP y cuatro roles; ningún lector recibe texto (7.2).
* [x] Landing y cockpit diario con el *gap* en estrellas y sus intervalos (7.3 y 7.5).
* [x] HITL de sentimiento con la cola, la guía y el modo ciego; sin XAI en la revisión (7.7). El etiquetado real pasa a Streamlit.
* [x] `risk_policy` y `drift_policy` versionadas y usadas por la siguiente corrida (7.10).
* [x] Explorador, alertas de deriva, MLOps y AIOps, pestaña por versión y HITL de aspectos y tópicos (7.6 a 7.9).
* [x] Data Card, Model Card y FMEA actualizadas (7.11, 2026-11-29).
* [ ] Revisión de seguridad, costo y documentación del cierre (7.12).
* [x] Reporte en el portal, con los bancos anonimizados, y tesina en PDF (7.4, 2026-11-30).
* [ ] Versión 1 del reporte publicada, con el tag `tesis-v1` (7.4).
