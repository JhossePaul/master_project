# Tesina en LaTeX

Versión en PDF del reporte de [`docs/thesis/`](../thesis/), como complemento académico del reporte en formato oficial. El PDF compilado es [`tesina.pdf`](tesina.pdf).

| Ruta | Qué es | ¿Se edita? |
| :--- | :--- | :--- |
| `tesina.tex` | Formato, portada y orden de las partes | Sí |
| `capitulos/*.tex` | Capítulos convertidos desde el Markdown | No: se generan |
| `figuras/*.pdf` | Gráficas del portal y diagramas, en vectores | No: se exportan |

El texto se corrige en `docs/thesis/`, que es también lo que muestra `/reporte`. Desde la raíz del repositorio:

1. Regenera los capítulos:

   ```bash
   uv run python tools/build_thesis_latex.py
   ```

2. Si cambió una gráfica o un diagrama, vuelve a exportar las figuras. Hacen falta Google Chrome y el portal local en el puerto 5173 con la API de datos de prueba:

   ```bash
   node tools/export_thesis_figures.mjs
   ```

3. Compila con [Tectonic](https://tectonic-typesetting.github.io/), que descarga los paquetes que falten:

   ```bash
   tectonic -X compile docs/tesina/tesina.tex
   ```

El documento usa XeLaTeX. En Overleaf se sube esta carpeta completa, se elige XeLaTeX como compilador y `tesina.tex` como documento principal.

Diferencias con el portal:

* Los enlaces a informes que van solos entre paréntesis son notas al pie. Apuntan al `commit` de `docs/thesis/thesis.json`, o a `main` si todavía no hay una versión publicada.
* Los datos de las gráficas están en el apéndice C y las referencias no llevan número de capítulo.
* Los diagramas se dibujan de arriba abajo, con hexágonos en lugar de rombos.
* El texto dice «este trabajo» donde el portal dice «este reporte».
