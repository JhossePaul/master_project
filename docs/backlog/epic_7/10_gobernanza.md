# Paso 10. Feature 7.11: Data Card, Model Card y FMEA

* **Estado (2026-11-29):** **Terminado** en lo imprescindible: los tres documentos. La página `/gobernanza` (deseable, sección 4) queda **pendiente**.
* **Nivel:** imprescindible (los documentos); la página del portal, deseable.
* **Depende de:** pasos 1 a 8, porque los documentos describen lo que quedó construido. Como solo toca `docs/governance/`, puede correr en una sesión paralela cuando los pasos 1 a 8 estén terminados.
* **Objetivo:** que los tres documentos de `docs/governance/` reflejen lo decidido en EPIC-5, lo desplegado en EPIC-6 y el portal de EPIC-7, sin texto de la especificación anterior (Delora como propuesta, entropía 0.65, 768 dimensiones, paridad dialectal sintética, "priorizar incidencias").

**Lenguaje:** los documentos están fuera de `docs/backlog/`, así que describen con palabras y no citan códigos del backlog. Los ids de fila de la FMEA (`F-01`…) son propios de ese documento y se pueden usar en él; en la Data Card y la Model Card, una fila se nombra por su tema y se enlaza.

## 1. Model Card (`docs/governance/model_card.md`, hoy v0.1 del 2026-10-22)

* **Versión 0.2.** Mantener lo que ya está al día: RoBERTuito ajustado con la plata de Gemini, calibrado con temperatura (1.68), métricas en el oro *test* y validación HITL de los temas por día.
* **Agregar lo de producción:**
  * registro en Vertex Model Registry con alias para promover y regresar;
  * carga de los pesos fp16 en fp32 en el delta de 1 vCPU;
  * reentrenamiento con la receta de los experimentos desde el modelo base (no desde el vigente), una semilla, con la plata reciente de Gemini (tope de $2) y las revisiones HITL que no son de la muestra de monitoreo;
  * temperatura y curva de cobertura y riesgo de cada candidato contra el oro *dev*;
  * *re-scoring* del histórico antes de promover;
  * regla de promoción (diferencias pareadas de κ y macro-F1 con *bootstrap*; si alguna queda significativamente peor, solo con promoción forzada y motivo);
  * monitoreo trimestral del κ con piso de 0.89 y avisos de corrección y de acuerdo con Gemini;
  * disparo manual por defecto.
* **Uso en el portal:** revisión humana por cobertura (90 % por defecto), casos de la muestra a ciegas, la explicación por oclusión (con dirección) solo en el Explorador y nunca en la revisión, y el *gap* en estrellas con PPI.
* **Límites:** revisar los 12. El límite sobre variantes regionales se redacta como "no se evaluó el desempeño por variante regional del español", sin mencionar el corpus sintético de la especificación anterior. Agregar: la explicación dice qué palabras movieron la predicción, no la causa técnica del fallo.
* **Citas:** por ahora, los reportes de `docs/analytics/`; el paso 12 cambia los enlaces por los capítulos de la tesis.

## 2. Data Card (`docs/governance/data_card.md`, hoy borrador 0.3)

* **Versión 0.4** (y corregir en `docs/backlog/epic_5.md` la mención "v0.2").
* **§2:** las familias con la taxonomía `v2.1` (11 familias y las marcas `u` y `s`), no la v1.
* **§4:** unificar la tasa de nombres con la FMEA y la Model Card (1 300 reseñas y ~0.4 %).
* **§5:** quitar "priorizar incidencias"; el uso es describir y priorizar por volumen de negativas por familia, sin detección de incidentes.
* **§8:** retirar los pendientes ya resueltos (una palabra, conteos `v1`, guía de aspectos, tópicos, backfill).
* **Agregar:**
  * las cifras de la carga del histórico (filas de predicciones, textos únicos, familias, embeddings) y su corte;
  * las tablas de producción y su regla de solo inserción;
  * quién accede a qué en el portal: los cuatro roles, IAP, las cuentas de `up.edu.mx`, `bbva.com` y Gmail, y que el lector nunca recibe texto;
  * la sanitización con Cloud DLP de los comentarios y las notas del portal;
  * que las consultas de búsqueda no se guardan;
  * los registros de auditoría de acceso a datos de BigQuery.

## 3. FMEA (`docs/governance/ethical_fmea_matrix.md`)

* **Introducción y sección "Pendiente":** reescribir. Ya no hay filas por añadir de EPIC-5 a EPIC-7: se cierran aquí.
* **F-15** (el Explorador amplía quién lee reseñas): calificar S, O, D y RPN con los controles del paso 6 (rol analista, sin descarga de texto, consultas no registradas, auditoría). Partida: RPN 50.
* **F-19** (leer un pico de temas como un incidente): **ya calificada el 2026-10-26, al cerrar el paso 3** (S 1, O 1, D 1, RPN 1, decisión del autor: hallazgo de la investigación, sin producción); solo se confirma que la fila cita los controles del cockpit.
* **F-17 y F-18:** quitar "incidente" donde ya no aplica.
* ***Label Noise Bias*:** el título deja de decir "propuesta, no validada": está confirmado con el oro *test* (RPN 60).
* **Filas nuevas del portal:**

| Id | Modo de falla | Control |
| :--- | :--- | :--- |
| F-22 | El comentario del revisor o la nota de una alerta trae datos personales | Sanitización con Cloud DLP antes de guardar, con *fail-closed*; aviso en pantalla |
| F-23 | Una cuenta externa (`bbva.com`, `up.edu.mx`) entra con más permisos de los que necesita, o sigue entrando después de dejar el proyecto | IAP por correo, mapa de roles cifrado y versionado en Pulumi, revisión del mapa antes de la presentación y al cerrar |
| F-24 | La explicación por palabras se lee como la causa del fallo | Texto fijo bajo la explicación; solo en el Explorador; sin ella en la revisión |
| F-25 | Una consulta de búsqueda semántica trae datos personales | No se guarda ni se registra; viaja solo dentro de GCP |

  Calificar cada una (S, O, D, RPN) con el criterio de la matriz.

## 4. Página del portal (deseable)

`/gobernanza`, rol lector: los tres documentos renderizados al construir (`import … from "../../../../docs/governance/model_card.md?raw"` y `react-markdown` con `remark-gfm`), con un índice lateral, los límites declarados arriba (la licencia no comercial de los modelos de `pysentimiento`, la tasa de nombres que la sanitización no detecta, el corpus en un dataset privado de Kaggle) y la fecha y el commit. El `.dockerignore` suma `docs/governance/`.

## Terminado cuando

* [x] Los tres documentos reflejan lo decidido y lo construido, y `grep -i -E "delora|0\.65|768|paridad dialectal|incidencias"` en `docs/governance/{data_card,model_card,ethical_fmea_matrix}.md` solo encuentra menciones históricas explícitas (Delora como resultado negativo).
* [x] F-15, F-19 y F-22 a F-25 están calificadas (y las dos filas nuevas, F-26 y F-27).
* [ ] (Deseable) `/gobernanza` muestra los tres documentos. Pendiente.

## Avance

* **Documentos (2026-11-29):** Model Card 0.2 (conserva la numeración de los 12 límites, que citan otros reportes, y suma el 13 y el 14), Data Card 0.4 y FMEA reescrita en lenguaje común, sin códigos del backlog, con F-26 (texto en la laptop al etiquetar en Streamlit) y F-27 (avisos que nadie recibe). En `epic_5.md` se corrigió la línea de `docs/governance/`; las otras menciones de la `v0.2` son registro de lo que entregó 5.2.
* **Comprobaciones:** el `grep` de menciones obsoletas deja tres coincidencias: Delora como resultado negativo en la Model Card y en F-13, y el "0.65" que es el límite inferior del IC de κ de las estrellas (0.65–0.72), no el umbral de entropía. Los enlaces y las anclas de los tres documentos resuelven y las 25 filas con calificación multiplican bien. Los hechos del portal y de la inferencia se verificaron leyendo el código; no se consultó GCP ni Kaggle.
* **Decisiones del autor (2026-11-28 y 29), en S·O·D = RPN:**

| Tema | Decisión |
| :--- | :--- |
| F-15 | 5·1·7 = 35; si otra cuenta recibe el rol de analista, O sube a 2 (70) |
| F-22 | Se amplía a todo el texto libre del portal; 5·2·7 = 70 por los campos sin DLP |
| F-23, F-24, F-25 | 5·2·5 = 50; 2·2·7 = 28; 3·1·10 = 30 |
| F-26 (Streamlit) | 5·2·7 = 70; D baja a 4 cuando una prueba verifique que no se escribe texto en disco |
| F-27 (avisos) | 3·8·5 = 120, sobre el umbral; acción a cargo del autor |
| F-17 y F-20 | D sube a 7 (63 y 56): sus controles de detección no operan |
| F-19 | Confirmada; los controles del cockpit están en el código |
| F-09 y F-11 | F-09 cerrada; F-11 sigue abierta hasta respaldar y borrar las copias |
| Introducción | Calificaciones del autor sin validación independiente; Data Owner y QA serían requisito de un uso real |
| Kaggle | El dataset sin borrar (`voc-training-202610260031`) queda como acción abierta de F-13 |
| Accesos | Hoy solo la cuenta del autor |

* **Diferencias entre lo que decía el backlog y lo construido** (los documentos describen lo construido):
  * a Kaggle van ids de *tokens* con el tokenizador, así que el texto se puede reconstruir; "ids de tokens, no texto" (`epic_6.md`, restricciones de despliegue) no es anonimización;
  * `bbva.com` no entra al portal (bloqueo de su Workspace);
  * los registros de auditoría de BigQuery no identifican a quien usa el portal, y no hay registro de qué reseña se leyó; no se comprobó en dev que estén activos;
  * la regla de solo inserción la cumple el código, no IAM, y el TDS sí se actualiza;
  * el delta usa 4 GiB (la Model Card 0.1 decía 2 GiB).
* **Hallazgos de código, para la sesión principal** (fuera de las rutas de este paso; candidatos a EPIC-8):
  1. **Con fecha límite:** `ml_inference/monitor/quality.py` calcula el κ solo del último trimestre cerrado y con la muestra completa. Si las 300 del 3T no se revisan antes del 2026-12-31, el monitor no lo calculará.
  2. Sin DLP: ticket de alerta, nombre curado de tópico (lo ve el lector) y motivos; el buscador no avisa sobre datos personales y el aviso de la revisión promete un reemplazo que DLP no garantiza.
  3. El dataset de Kaggle y `rescore/<corrida>/texts/` solo se borran si la corrida termina bien, y el ciclo de vida de 7 días no cubre `rescore/`.
  4. `promote` por línea de comandos no exige un *re-scoring* verificado (el botón del portal sí).
  5. No hay avisos por fallos de Jobs, ingesta o DLP.
  6. Quien es analista y revisor puede ver en el Explorador la predicción de un caso a ciegas.
* **Pendiente:** la página `/gobernanza` (sección 4).
