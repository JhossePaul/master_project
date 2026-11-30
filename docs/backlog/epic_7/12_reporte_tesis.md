# Paso 12. Feature 7.4: Reporte de la tesis

* **Estado (2026-11-29):** **borrador en Markdown terminado** (integrado en `feature/cierre-tesis-gobernanza-hitl`), para que el autor lo revise y lo reescriba. Están los capítulos 1 a 5, el resumen, el glosario, `references.json` (52 entradas verificadas) y `tools/check_thesis.py`, que pasa. El 2026-11-29 se llenó la portada y se hizo una revisión de lenguaje y consistencia (ver «Avance»). Falta: la revisión del autor, la sección `/reporte` del portal con D3 (sección 3) y el tag `tesis-v1`.
* **Depende de:** el aporte reformulado del autor (insumo 1) y su visto bueno al índice (insumo 3). No espera al paso 11.
* **Objetivo:** la tesis redactada, publicada como sección del portal con un submenú por capítulo. Cuenta una historia en lenguaje humano y académico. **No es una copia de los reportes de `docs/analytics/`:** esos reportes son la evidencia de la experimentación, se conservan como histórico y la tesis los usa como fuente de cifras. Es una **foto versionada** (fecha y commit) que no cambia con la operación diaria.

## Decisiones del autor

**Del 2026-10-24:**

* **Estructura:**
  1. Introducción.
  2. Antecedentes.
  3. Análisis, técnico en el sentido académico:
     1. metodología;
     2. resultados, negativos y positivos (Delora descartado, la detección de incidentes que no se alcanzó, la inestabilidad de los tópicos entre semillas, junto con los que funcionaron);
     3. discusión;
     4. conclusiones.
  4. Despliegue y operativización:
     1. sistema de extracción y sanitización (EPIC-2 a EPIC-4);
     2. sistema de MLOps y AIOps (EPIC-6 y EPIC-7).
  5. Referencias.
* **Aporte:** se reformula, porque el *Incident Analyzer* no se alcanzó. La formulación nueva la fija el autor antes de redactar la introducción.
* **Gráficas:** se generan de los JSON de métricas, nunca transcritas, con D3 (y dygraphs donde convenga, por ejemplo para series largas). Cada gráfica trae "cómo leerla" e intervalo cuando corresponde.
* **Idioma:** español, con los términos técnicos en inglés donde son los de uso común (*gold* y *silver labels*, *temperature scaling*, *coverage*, *drift*…). Un glosario fija cada término una vez.
* **Datos:** solo resultados analíticos (agregados, métricas, intervalos); nunca datos crudos ni texto de reseñas. Los ejemplos, sintéticos.
* **Bancos anonimizados:** seudónimo fijo por banco, conservando su color representativo (azul BBVA, verde Azteca, rojo Santander, morado Nu, negro Banorte), igual en todo el portal.
* **Contexto:** la maestría la patrocinó BBVA, que recibe los beneficios del trabajo. Se declara en la introducción.
* **Referencias:** las de [`references.md`](../../governance/references.md), que hay que completar (huecos en su sección 12). La tesis cita solo entradas verificadas.
* **Relación con otras features:** la Model Card y la Data Card citan la tesis; las ayudas de Administración pueden enlazar su capítulo.

**Del 2026-10-25:**

* **Redacción:** la sesión de ejecución redacta un borrador de cada capítulo a partir de los reportes y las métricas; el autor lo revisa y reescribe.
* **Sin PDF:** la tesis vive solo en el portal.
**Del cuestionario de diseño (2026-10-25 y 2026-10-26), que se retiró del backlog:**

* **Seudónimos:** Banco Azul (BBVA), Verde (Azteca), Rojo (Santander), Morado (Nu) y Gris (Banorte).
* **Patrocinio:** la introducción nombra a BBVA como patrocinador y se acepta que se puede inferir su seudónimo.
* **Citas:** APA 7.
* **Extensión:** sin requisito del programa; se apunta a 25 000–35 000 palabras.
* **Resumen:** solo en español; los términos técnicos sin traducción establecida, en inglés y en cursiva la primera vez.

## 1. Insumos del autor antes de redactar

| # | Insumo | Bloquea |
| :-: | :--- | :--- |
| 1 | El aporte reformulado (2 o 3 frases) y las preguntas de investigación | Introducción y conclusiones |
| 2 | El título de la tesis, el nombre del programa, el autor, el asesor y el año | Portada |
| 3 | Aprobar el índice detallado de cada capítulo (sección 4, paso 1) | Cada capítulo |

## 2. Dónde vive

* **Texto:** `docs/thesis/`, un archivo MDX por sección:

```
docs/thesis/
├── thesis.json                      # título, autor, asesor, programa, versión publicada, fecha
├── 00_portada.mdx
├── 01_introduccion.mdx
├── 02_antecedentes.mdx
├── 03_analisis/
│   ├── 01_metodologia.mdx
│   ├── 02_resultados.mdx
│   ├── 03_discusion.mdx
│   └── 04_conclusiones.mdx
├── 04_despliegue/
│   ├── 01_extraccion_y_sanitizacion.mdx
│   └── 02_mlops_y_aiops.mdx
├── 05_referencias.mdx               # generado de references.json
├── glosario.mdx
├── references.json                  # entradas verificadas: id, tipo, autores, año, título, fuente, doi/url, verified: true
└── data/                            # agregados exportados de BigQuery para la tesis (sección 3.2)
```

* **Versión:** publicar una versión es un tag de git `tesis-v<n>` y la actualización de `thesis.json`; el portal muestra "Versión 1 · 15 nov 2026 · commit abc1234". La operación diaria no la cambia: las gráficas leen archivos versionados, nunca la API.

## 3. Construcción

### 3.1 Canal de MDX (`web/portal/`)

* Dependencias: `@mdx-js/rollup`, `remark-gfm`, `remark-math`, `rehype-mathjax` (fórmulas a SVG al construir), `rehype-slug`, `rehype-autolink-headings`, `mermaid` (cargado de forma perezosa) y `react-markdown` si no estaba.
* `vite.config.ts`: el plugin de MDX con esos *plugins*, el alias `@thesis` → `../../docs/thesis` y `server.fs.allow` para leer fuera del proyecto.
* **Componentes que el MDX puede usar** (`src/sections/report/mdx/`):
  * `<Figure id="…" />`: busca la figura en el registro, la numera por capítulo ("Figura 3.4") y la dibuja en un `ChartFrame` con su leyenda, "Cómo leerla", la fuente (ruta del JSON) y el intervalo;
  * `<Cite id="guo2017" />`: "(Guo et al., 2017)", con enlace a referencias; falla al construir si el id no existe o no está `verified`;
  * `<Term id="ppi" />`: el término con su definición del glosario;
  * los bloques de código `mermaid` se dibujan con `<Mermaid>`;
  * `<Callout>`.
* **Registro de figuras** (`src/sections/report/figures/index.ts`): `id → { component, caption, source, howToRead }`. Cada figura es un componente que importa su JSON (`import data from "@analytics/sentiment/sentiment_models_test_metrics.json"`) y usa las primitivas de `src/charts/`. Los bancos siempre pasan por `bankLabel()`.

### 3.2 Agregados para la tesis

Los JSON de `docs/analytics/` no traen series mensuales ni diarias por banco. `tools/export_thesis_aggregates.py` (con aprobación del autor para correr consultas; costo estimado < $0.10) exporta de BigQuery a `docs/thesis/data/`, **solo agregados**:

* proporción de `NEG` y *gap* crudo por banco y mes;
* *gap* en estrellas con PPI por banco y mes (de `kpi_estimates`);
* volumen y elegibilidad por banco y mes;
* medianas por versión.

Cada archivo lleva la fecha de corte y la consulta que lo produjo. Ningún archivo tiene ids de reseña ni texto.

### 3.3 Sección del portal (`/reporte`)

* Índice lateral por capítulo y sección, y la versión y la fecha arriba.
* Lectura en Source Serif 4 a 18 px, interlineado de 1.7, 68 caracteres por línea.
* Figuras a todo el ancho de la columna; notas al margen en pantallas anchas.
* Navegación anterior y siguiente al pie de cada capítulo.

## 4. Redacción

1. **Índice detallado primero:** por cada capítulo, sus secciones con 2 o 3 líneas de contenido, las figuras y tablas que lleva y sus fuentes. El autor lo aprueba antes de redactar.
2. **Un capítulo por vez**, en el orden 3 (análisis), 4 (despliegue), 2 (antecedentes), 1 (introducción) y conclusiones: la introducción se escribe al final, cuando el aporte está claro.
3. **Fuentes por capítulo:**

| Capítulo | Fuentes |
| :--- | :--- |
| 1. Introducción | El aporte del autor, [`epics.md`](../epics.md), la [historia de los resultados](../../analytics/README.md) |
| 2. Antecedentes | [`references.md`](../../governance/references.md) (solo entradas verificadas) |
| 3.1 Metodología | Reportes de EDA, [reglas de elegibilidad](../../analytics/eda/eligibility_rules.md), oro y plata (`labeling/`), [protocolo de modelos](../../analytics/sentiment/sentiment_models_protocol.md), diseño de calibración, de tópicos y de escala |
| 3.2 Resultados | El [registro de decisión](../../analytics/decision_record.md) y los reportes de cada etapa, con sus JSON |
| 3.3 Discusión y 3.4 Conclusiones | Límites de la Model Card, trabajo futuro (detección de incidentes) |
| 4.1 Extracción y sanitización | [cierre de EPIC-1 a EPIC-4](../epics.md#cierre-de-las-épicas-1-a-4) (el detalle, en el historial de git de `epic_2.md` a `epic_4.md`), [contrato de ingesta](../../contracts/ingestion_v2.md), [despliegue](../../operations/deployment.md) |
| 4.2 MLOps y AIOps | [`epic_6.md`](../epic_6.md), [contrato v3](../../contracts/analytics_outputs_v3.md), esta épica y el portal |

4. **Lenguaje común:** la tesis no cita códigos del backlog (`M4`, `P8-9`, `D12`); los describe ("RoBERTuito ajustado con la plata de Gemini").
5. **Figuras candidatas**, de los JSON que existen:
   * escalera de modelos con κ e IC;
   * matriz de confusión en el *test*;
   * diagrama de confiabilidad antes y después de la temperatura;
   * curva de cobertura y riesgo;
   * ancho del intervalo con PPI frente a solo oro;
   * *gap* por banco;
   * elegibilidad por banco;
   * prevalencia y κ de las familias;
   * índices temporales;
   * tasas de alerta de deriva por banco;
   * costos y *benchmarks*;
   * validación HITL;
   * comparación de ventanas de la señal de incidentes;
   * diagramas de arquitectura en Mermaid.
6. **Referencias:** completar la sección 12 de `references.md` (verificar las candidatas de rechazo selectivo, PPI++, BERTopic, UMAP, HDBSCAN, Sentence-BERT y MiniLM, z robusto y PSI, Cohen, Efron y Tibshirani, oclusión, anotación con LLM y MLOps; resolver C5, C6, Zuhir 2025 y Yang 2021) y pasar las verificadas a `references.json`.

## 5. Pruebas

* Al construir: cada `<Figure>` y `<Cite>` existe; cada cita está verificada.
* `tools/check_thesis.py` (en CI): ningún nombre real de banco en `docs/thesis/` fuera de la declaración de patrocinio aprobada; ningún archivo de `docs/thesis/data/` tiene columnas `id_resena`, `texto*` ni `text_key`.
* `axe` sin violaciones en `/reporte`.

## Terminado cuando

* [ ] Los cinco capítulos están publicados en el portal con su versión (fecha y commit).
* [x] Cada cifra y gráfica sale de su JSON; no aparece ningún banco por su nombre ni ningún texto de reseña (2026-11-29, `/reporte`).
* [ ] Cada referencia citada está verificada en `references.md` y en `references.json`.
* [ ] La Model Card y la Data Card enlazan los capítulos de la tesis (paso 10).

## Avance

**2026-11-28 y 2026-11-29: borrador en Markdown (rama `claude/tesis-redaccion-d26a4a`).**

* **Decisiones del autor** (2026-11-28, en esta sesión):
  * **Aporte:** la opción A, medición y operación: las estrellas son una etiqueta ruidosa (12.5 %), RoBERTuito ajustado con la plata empata con Gemini en el *test* (κ 0.929 contra 0.943) y el *gap* en estrellas se estima con PPI; después se opera con MLOps, HITL y gobernanza. Las preguntas P1 a P4 están en la introducción.
  * **Título:** «*Label Noise Bias* y *Satisfaction Gap* en reseñas de apps bancarias mexicanas: estimación con PPI y operación con MLOps y revisión humana». Portada (2026-11-29): Jhosse Paul Márquez Ruíz; Universidad Panamericana, Posgrados; Maestría en Ciencia de Datos BBVA (va entre los marcadores de patrocinio); profesor de la materia Carlos González Martínez (no hay asesor); diciembre de 2026.
  * **Índice detallado:** aprobado tal cual (`indice_detallado.md`, archivado en la segunda ronda; queda en el historial de git).
  * **Alcance:** primero solo Markdown (`.md`, no MDX), legible en GitHub; la sección del portal va después. Las figuras son tablas con los datos del JSON, más un registro (`figuras.json`, 16 figuras) que dice qué gráfica de D3 las dibujará.
  * **Agregados de BigQuery:** no se exportaron; la tesis usa solo los JSON de `docs/analytics/` y las cifras de operación de [`epics.md`](../epics.md). `tools/export_thesis_aggregates.py` y `docs/thesis/data/` quedan para cuando se haga el portal.
* **Hecho:**
  * `docs/thesis/`: portada con resumen, capítulos 1 a 4 (unas 34 000 palabras), referencias generadas de `references.json` y un glosario de 67 términos. Los bancos aparecen siempre con su seudónimo; BBVA, solo en la declaración de patrocinio.
  * Las referencias: 52 entradas verificadas en su página primaria, en `references.json` y en la sección 12.1 de [`references.md`](../../governance/references.md), con las correcciones de autor y año (Aralikatte et al., 2018; Abaiyan et al., 2026; Zuhir et al., 2025, que resuelve el «Zuhir 2025» del caso de uso; y PPI++, 2026).
  * `tools/check_thesis.py` y sus pruebas (98 % de cobertura). Verifica que no haya nombres reales de banco fuera del patrocinio, columnas de reseña en `data/`, citas sin verificar, enlaces rotos, figuras sin registro ni códigos del backlog, y que `05_referencias.md` esté al día. La prueba `test_la_tesis_del_repo_pasa` lo corre sobre `docs/thesis/` en el paso de CI de `tools/tests`.
* **Cifras corregidas al redactar** (la tesis usa la vigente o la del JSON, y aquí se anota para corregir los reportes si el autor quiere):
  * el *gap* por banco del KPI adoptado (clases) va de +0.10 a +0.26; el +0.27 del registro de decisión y del README es la variante con probabilidades;
  * «2 a 4 veces más estrecho con PPI» vale para el corpus; por banco va de 1.5 a 5.7;
  * «17–23 % de error en los casos difíciles revisando el 20 %»: el 23 % es sin revisión y revisando el 20 % queda en ~17–18 %;
  * el *test* no tiene matriz de confusión, así que la figura 3.3 usa la del *dev* aleatorio;
  * el *backfill* en la T4 tomó ~6 min de GPU por semilla (los ~9 min eran la proyección);
  * las familias del histórico se midieron en 659 416 textos por $60.61 (la proyección era de ~788 000 y ~$72);
  * nombres propios: 0 en 1 000 (cota de 0.3 %, del reporte del oro), contra las 1 300 y el ~0.4 % de la Model Card y la FMEA.
* **Para el autor al revisar:** el capítulo 4.2 dice que los ids de tokens del *re-scoring* en Kaggle se pueden volver a convertir en texto con el tokenizador público, así que el riesgo es el mismo que subir texto; la FMEA dice «nunca texto». Los umbrales de 94 % (acuerdo con Gemini) y 53 % (familias) no tienen una derivación escrita en los reportes: la tesis los describe como debajo del mínimo observado y cerca del límite inferior del IC.
* **Revisión de lenguaje y consistencia (2026-11-29)**, pedida por el autor:
  * el documento se llama a sí mismo «reporte», no «tesis» (no hay examen ni sinodales); los documentos de `docs/analytics/` pasan a ser «informes técnicos del proyecto»;
  * cero referencias al backlog: los enlaces a `docs/backlog/` del capítulo 4 se cambiaron por `docs/operations/`, el contrato de salidas, la Model Card o el código; lo que solo el backlog respaldaba (la carga en dev, el primer *delta* y el primer ciclo de reentrenamiento, las señales al 2026-11-28) quedó como observación de la operación con su fecha; se quitaron los anclajes con códigos de los enlaces a `docs/analytics/`;
  * prosa menos telemétrica: fechas en palabras, sin claves de JSON ni nombres de artefactos en la prosa, párrafos que explican en lugar de encadenar cifras;
  * consistencia entre capítulos: la revisión de lo menos seguro va con la predicción a la vista y solo la muestra a ciegas vuelve al oro (como está desplegado); el κ de 0.68 es «sustancial»; el Banco Verde se separa del Azul, el Rojo y el Gris, no de todos; PPI usa unas 800 etiquetas evaluables del *dev* aleatorio; términos nuevos en el glosario (AURC, RCE, Cockpit, MLOps, AIOps, Delora); tablas 3.1 a 3.3 en orden de aparición;
  * `tools/check_thesis.py` ahora también rechaza enlaces y fuentes de figura en `docs/backlog/`, las palabras «épica» y «backlog» y «la/esta tesis».
* **Segunda ronda: feedback de un revisor externo (Gemini), 2026-11-29.** Cada punto se verificó contra el repo antes de aplicarlo.
  * **Decisiones del autor:**
    * voz impersonal, con "el autor" solo donde importa quién anotó, decidió o aceptó un riesgo (quedan 27 menciones, todas de ese tipo);
    * las anécdotas de depuración pasan al apéndice A, "Lecciones de la operación", y los capítulos solo enlazan informes técnicos;
    * los enlaces a JSON y código pasan al apéndice B, "Reproducibilidad" (71 filas), y `check_thesis.py` los rechaza fuera de él;
    * los artículos centrales se leyeron en su versión abierta (los 12 más Fort y Sagot; Landis y Koch no tiene versión abierta);
    * los objetivos y las hipótesis H1–H4 se presentan como del planteamiento original; H2 y H4 dicen que se agregaron el 15 de octubre, antes del primer experimento;
    * moneda en "USD" y comillas "";
    * el tope sube a ~38 000 palabras de prosa (quedan ~38 200; ~41 700 contando tablas y fórmulas);
    * `indice_detallado.md` se archiva (queda en git).
  * **Taxonomía de Abaiyan et al.:** la lectura completa mostró que su *Obligatory 5-Star* es texto neutro con 4–5★ y que el texto negativo con estrellas altas es su *Polite Inflator*. El autor adoptó la taxonomía tal cual, con *Label Noise Bias* como paraguas. Las cifras por categoría salen de PPI con Gemini (informe de calibración, sección 3.3).
  * **Correcciones de literatura:**
    * Aralikatte et al. sí anotaron a ciegas y con guía (~20 %: 16.4 % de texto más negativo y 3.8 % más positivo);
    * el 18.6 % de Abaiyan y el κ 0.459 de Molla se miden contra un modelo, no contra humanos;
    * Gilardi trabajó con tuits y noticias y no reporta κ;
    * Guo no estudió encoders ajustados.
  * **Cifras corregidas:**
    * PPI se estima sobre muestras de 99 018 y 99 789 filas ponderadas por 1/π, no sobre todo el corpus; solo el indicador mensual del portal usa todas las predicciones;
    * PII: 16 datos en 15 filas;
    * 2 607 115 elegibles con las reglas vigentes, frente al marco de 2 625 143 con las reglas previas;
    * textos únicos: 1 383 138 limpios (EDA) y 1 429 675 sanitizados (*backfill*);
    * el 60 287 se presenta en la metodología;
    * el oro solo da 12.1 %, y el 12.5 % es de la segunda ronda;
    * la ingesta diaria es un servicio de Cloud Run;
    * *vector scaling* es una temperatura más un sesgo por clase;
    * se quitó el costo del reentrenamiento (3.6 USD, "tres cuartas partes"), que no tiene fuente fuera del backlog.
  * **Alcance:**
    * la introducción crece a ~3 400 palabras, con objetivos, hipótesis y *Label Noise Bias* en el cuerpo;
    * las conclusiones crecen a ~1 650 palabras y contrastan H1–H4;
    * la metodología lleva seis ecuaciones, (3.1)–(3.6), revisadas contra el código;
    * la discusión contrasta los resultados con la literatura;
    * se cerraron las frases de obra en curso del capítulo 4, y cada sección del capítulo 4 abre con el requisito del capítulo 3 que resuelve.
  * **Estilo:**
    * se integraron los cierres "Cómo lo usa este reporte";
    * quedan 2 usos de "no es X, sino Y";
    * se quitaron los micro-títulos, los dos puntos encadenados y los coloquialismos;
    * la metodología ya no adelanta hallazgos.
  * **Rechazado o parcial:**
    * no hay frecuencias propias de cada categoría de Abaiyan en el oro, porque sus conteos no están ponderados; se usan las de PPI;
    * los anclajes y los nombres de archivo con "m4" siguen en las URL del apéndice B, porque renombrarlos toca fuera de `docs/thesis/`;
    * no se renumeraron "Diagrama 3.1" ni las figuras 4.x;
    * la extensión queda algo por encima del tope.
* **Tercera ronda (2026-11-29), siete puntos del revisor:**
  * 1.7 acota que el texto solo sale de Google Cloud al *dataset* privado de Kaggle del entrenamiento y del *re-scoring*;
  * se limpió una nota de edición del apéndice B;
  * *vector scaling* se describe como variante restringida de Guo et al. (una T más un sesgo por clase, comprobado en `calibrate.py`);
  * las fórmulas de 3.2.4 y 3.2.7 pasan a LaTeX y la ecuación (3.4) usa $N_U$;
  * se reordenó el glosario;
  * 4.2.5 remite a 3.2.6 en lugar de repetir las cifras de la revisión humana;
  * se quitaron cinco "trae/traiga" y dos "el autor" sueltos.
* **Falta (al cerrar la ronda):** la revisión y reescritura del autor; la sección `/reporte` del portal (MDX, D3, `<Cite>`, `<Figure>`) con los agregados de BigQuery; el tag `tesis-v1` con su commit en `thesis.json`; que la Model Card y la Data Card enlacen los capítulos (paso 10).

**2026-11-29: sección `/reporte` del portal (16 figuras).**

* **Decisión del autor:** las 16 figuras se dibujan en D3 antes de desplegar (no solo texto, ni texto primero).
* **Cómo quedó, distinto del plan de la sección 3:**
  * el texto se lee como Markdown (`.md`) con `react-markdown`, no como MDX: la tesis ya estaba en `.md` legible en GitHub y no hace falta `<Cite>` ni `<Term>`, porque las citas son enlaces a `05_referencias.md`;
  * fórmulas con KaTeX (`remark-math`, `rehype-katex`) y diagramas con Mermaid, cargado solo en los capítulos que lo usan; títulos con ancla (`rehype-slug`); versiones fijadas con al menos dos semanas de publicadas (`mermaid@12.3.0`, `katex@0.19.1`);
  * cada bloque `<!-- figura: … -->` … `*Fuente:*` se dibuja como figura: número y leyenda, la gráfica, «Cómo leerla» abierto, la tabla del texto detrás de «Ver datos» y la fuente. Si una gráfica falla, la figura muestra la tabla;
  * los datos de las 12 gráficas salen de los JSON de `docs/analytics/` con `tools/build_thesis_figures.py`, que escribe solo lo que dibuja cada figura en `docs/thesis/data/` (56 KB en vez de 1.4 MB) con los bancos ya con seudónimo; `--check` falla si están desactualizados. Las figuras 4.1 a 4.4 son los diagramas Mermaid del texto;
  * los enlaces a otros capítulos navegan dentro del portal; los enlaces a informes y código abren en GitHub (el repositorio es público), fijados al `commit` de `thesis.json` o a `main` mientras sea borrador;
  * los agregados de BigQuery (sección 3.2) no se exportaron: ninguna figura los necesita;
  * la imagen de la API copia `docs/thesis/` en la etapa del portal (`Dockerfile`, `.dockerignore`, `.gcloudignore`).
* **Pruebas:** 19 en el portal (todas las marcas de figura están en el registro y tienen gráfica; cada gráfica dibuja sin `NaN` ni nombres reales con un ancho simulado; enlaces; la ruta, el índice y axe en un capítulo) y 19 en `tools/tests/test_build_thesis_figures.py` (datos al día, sin nombres reales ni columnas de reseña, y cifras de las figuras 3.1, 3.5, 3.6, 3.7 y 3.12 iguales a las tablas del texto). `npm run check`, `npm test` (249), `npm run build`, `ruff`, `pyrefly` y las pruebas de `tools/` e `infra/` pasan. Revisado en el navegador a 1 400 px y a 375 px.
* **Pendiente:** desplegar la imagen y ver `/reporte` detrás de IAP; poner el tag `tesis-v1` y llenar `version` y `commit` en `thesis.json` al publicar.
