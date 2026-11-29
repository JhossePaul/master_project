# *Label Noise Bias* y *Satisfaction Gap* en reseñas de apps bancarias mexicanas: estimación con PPI y operación con MLOps y revisión humana

**Autor:** Paul Marquez
**Programa:** [programa por definir]
**Asesor:** [asesor por definir]
**Año:** [año por definir]

> **Estado:** borrador para la revisión del autor (2026-11-28). Datos de la experimentación al 2026-10-23 y de la operación al 2026-11-28. Los metadatos están en [`thesis.json`](thesis.json).

---

## Resumen

Las reseñas de las apps bancarias en Google Play traen una calificación de una a cinco estrellas y un texto, y suele reportarse solo la calificación. Esta tesis estudia si las estrellas miden lo mismo que el texto en 2 649 047 reseñas de las apps de cinco bancos que operan en México, de 2011 a 2026. Con un oro de 1 730 reseñas anotadas a ciegas por una persona, se mide que el 12.5 % de las reseñas tiene estrellas distintas del sentimiento de su texto y que el error casi siempre va en la misma dirección: el texto es más negativo que la calificación (*Label Noise Bias*, *Obligatory 5-Star*). Para medir el sentimiento del texto a escala, un modelo de lenguaje grande (Gemini) etiqueta una plata de unas 100 000 reseñas y con ella se ajusta un modelo propio, RoBERTuito. En un *test* evaluado una sola vez, el modelo propio alcanza un κ de 0.929 frente a 0.943 de Gemini, una diferencia no significativa, sin costo por texto y con probabilidades que se pueden calibrar. Un método de aprendizaje robusto al ruido (Delora) resultó peor que el ajuste simple, y los tópicos automáticos no fueron estables entre semillas. Con *prediction-powered inference* se estima, con intervalos válidos, la brecha entre las estrellas y el texto (*Satisfaction Gap*): 0.21 [0.17, 0.24] estrellas en el corpus, de 0.10 a 0.26 según el banco. Por último, la medición se opera en Google Cloud con inferencia diaria, revisión humana a ciegas de las predicciones menos seguras, monitoreo de deriva, registro de modelos y documentación de gobernanza. La detección automática de incidentes, prevista en el planteamiento original, queda como trabajo futuro.

**Palabras clave:** reseñas de apps, ruido de etiquetas, análisis de sentimiento, español, banca móvil, *prediction-powered inference*, calibración, revisión humana, MLOps.

---

## Contenido

1. [Introducción](01_introduccion.md)
2. [Antecedentes](02_antecedentes.md)
3. Análisis
   1. [Metodología](03_analisis/01_metodologia.md)
   2. [Resultados](03_analisis/02_resultados.md)
   3. [Discusión](03_analisis/03_discusion.md)
   4. [Conclusiones](03_analisis/04_conclusiones.md)
4. Despliegue y operativización
   1. [Sistema de extracción y sanitización](04_despliegue/01_extraccion_y_sanitizacion.md)
   2. [Sistema de MLOps y AIOps](04_despliegue/02_mlops_y_aiops.md)
5. [Referencias](05_referencias.md)

[Glosario](glosario.md)
