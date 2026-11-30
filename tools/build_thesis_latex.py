"""Genera la tesina en LaTeX a partir de `docs/thesis/` (solo stdlib).

Los capítulos en Markdown son la única fuente del texto: el portal los
muestra en `/reporte` y este programa los convierte a LaTeX. Escribe
`docs/tesina/capitulos/*.tex`; el preámbulo y el orden de las partes están en
`docs/tesina/tesina.tex`, que sí se edita a mano.

* Los enlaces a informes técnicos que van solos entre paréntesis pasan a
  notas al pie; las citas enlazan con las referencias.
* Cada figura lleva su gráfica (`docs/tesina/figuras/`, ver
  `tools/export_thesis_figures.mjs`) y sus datos van en un apéndice.
* El texto del portal se llama a sí mismo «reporte». En la tesina se cambia
  por «trabajo», para no confundirla con el reporte del formato oficial.

    uv run python tools/build_thesis_latex.py           # genera
    uv run python tools/build_thesis_latex.py --check   # ¿está al día?
"""

import argparse
import json
import re
import sys
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
THESIS = ROOT / "docs" / "thesis"
OUT = ROOT / "docs" / "tesina" / "capitulos"
REPO_URL = "https://github.com/JhossePaul/master_project"
HEADER = (
    "% Generado por tools/build_thesis_latex.py desde docs/thesis/;"
    " no se edita a mano.\n"
)

# Archivo de `docs/thesis/` y nombre del .tex que produce.
CHAPTERS = {
    "01_introduccion.md": "01_introduccion",
    "02_antecedentes.md": "02_antecedentes",
    "03_analisis/01_metodologia.md": "03_1_metodologia",
    "03_analisis/02_resultados.md": "03_2_resultados",
    "03_analisis/03_discusion.md": "03_3_discusion",
    "03_analisis/04_conclusiones.md": "03_4_conclusiones",
    "04_despliegue/01_extraccion_y_sanitizacion.md": "04_1_extraccion",
    "04_despliegue/02_mlops_y_aiops.md": "04_2_mlops",
    "apendices/a_lecciones_operacion.md": "apendice_a",
    "apendices/b_reproducibilidad.md": "apendice_b",
    "glosario.md": "glosario",
}

# La tesina agrega el apéndice C y no numera las referencias: frases del
# Markdown que cambian (archivo, texto original y texto de la tesina).
CHANGES = (
    (
        "01_introduccion.md",
        "El **capítulo 5** reúne las referencias. Dos apéndices completan",
        "Al final están las referencias. Tres apéndices completan",
    ),
    (
        "01_introduccion.md",
        "respaldan cada cifra.",
        "respaldan cada cifra. El apéndice C reúne los datos de las figuras.",
    ),
)

LEVELS = ("chapter", "section", "subsection", "subsubsection")
DIAGRAM_FILE = "diagrama_3_1"

ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "$": r"\$",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "★": r"$\bigstar$",
}
LINK = r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]\([^()\s]+\)"
LINK_PARTS = re.compile(r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(([^()\s]+)\)")
# Uno o más enlaces entre paréntesis y nada más: «([a](x); [b](y))».
LINK_GROUP = re.compile(rf" ?\(({LINK}(?:(?:; | y | e |, ){LINK})*)\)")
HEADING = re.compile(r"^(#{1,4})\s+(.+)$")
NUMBERED = re.compile(r"^((?:\d+|[A-Z])(?:\.\d+)*)\.?\s+(.+)$")
CAPTION = re.compile(r"^\*\*(Tabla|Figura|Diagrama) ([\d.]+)\.\*\*\s*(.+)$")
FIGURE_MARK = re.compile(r"^<!--\s*figura:\s*([\w.-]+)\s*-->$")
NOTE = re.compile(r"^\*(Nota|Fuente|Cómo leerl[ao]):\*\s*(.*)$")
ITEM = re.compile(r"^(\*|\d+\.)\s+(.*)$")


def slugify(text: str) -> str:
    """El mismo identificador que el portal da a un título."""
    plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    plain = unicodedata.normalize("NFC", re.sub(r"[*_`]", "", plain))
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", plain.lower()).strip())


def escape(text: str) -> str:
    return "".join(ESCAPES.get(ch, ch) for ch in text)


def typeset_numbers(text: str) -> str:
    """Espacio fino en los miles y antes del signo de porcentaje."""
    text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", r"\\,", text)
    return re.sub(r"(?<=\d)[ \u00a0\u202f](?=\\%)", r"\\,", text)


def code(text: str) -> str:
    out = escape(text)
    out = re.sub(r"(\\_|[./,=<>:-])", r"\1\\allowbreak{}", out)
    return rf"\texttt{{{out}}}"


@dataclass
class Context:
    """Lo que hace falta para resolver enlaces y referencias."""

    files: dict[str, str]
    # Versión del repositorio a la que apuntan los enlaces a informes.
    ref: str = "main"
    sections: set[str] = field(default_factory=set)
    captions: set[str] = field(default_factory=set)
    equations: set[str] = field(default_factory=set)
    slugs: set[str] = field(default_factory=set)

    @classmethod
    def build(cls, root: Path) -> "Context":
        meta = json.loads((root / "thesis.json").read_text("utf-8"))
        ctx = cls(
            {f: (root / f).read_text("utf-8") for f in CHAPTERS},
            ref=meta["commit"] or "main",
        )
        for name, old, new in CHANGES:
            if ctx.files[name].count(old) != 1:
                raise ValueError(f"{name}: falta o se repite «{old}»")
            ctx.files[name] = ctx.files[name].replace(old, new)
        for name, text in ctx.files.items():
            ctx.equations |= set(re.findall(r"\\tag\{([\d.]+)\}", text))
            for line in text.splitlines():
                if m := HEADING.match(line):
                    title = m[2]
                    ctx.slugs.add(f"{name}:{slugify(title)}")
                    if n := NUMBERED.match(strip_appendix(title)):
                        ctx.sections.add(n[1])
                elif c := CAPTION.match(line):
                    ctx.captions.add(f"{c[1].lower()}:{c[2]}")
        return ctx


def strip_appendix(title: str) -> str:
    return title.removeprefix("Apéndice ")


class Converter:
    def __init__(self, ctx: Context, name: str) -> None:
        self.ctx = ctx
        self.name = name
        self.figure_data: list[tuple[str, str]] = []

    # --- Texto en línea ---------------------------------------------------

    def inline(
        self,
        text: str,
        *,
        notes: bool = False,
        refs: bool = True,
        saved: list[str] | None = None,
    ) -> str:
        """Convierte el Markdown en línea de un párrafo, celda o leyenda.

        El código, las fórmulas y los enlaces ya convertidos se apartan en
        `saved`, que la etiqueta de un enlace comparte con su párrafo.
        """
        saved = [] if saved is None else saved

        def keep(latex: str) -> str:
            saved.append(latex)
            return f"\x00{len(saved) - 1}\x00"

        text = text.replace("\u00a0", " ")
        text = re.sub(r"`([^`]+)`", lambda m: keep(code(m[1])), text)
        text = re.sub(r"(?<!\\)\$([^$]+)\$", lambda m: keep(f"${m[1]}$"), text)
        if notes:
            text = LINK_GROUP.sub(lambda m: self.footnote(m, saved, keep), text)
        text = LINK_PARTS.sub(
            lambda m: keep(self.link(m[1], m[2], saved)),
            text,
        )
        text = re.sub(
            r"\b([Ee]ste|[Ee]l|[Dd]el|[Aa]l) reporte\b",
            r"\1 trabajo",
            text,
        )
        if refs:
            text = self.references(text, keep)
        text = typeset_numbers(escape(text))
        text = re.sub(r'"([^"]+)"', lambda m: f"\u201c{m[1]}\u201d", text)
        text = re.sub(r"\*\*\*(.+?)\*\*\*", r"\\textbf{\\textit{\1}}", text)
        text = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)
        text = re.sub(r"\*(.+?)\*", r"\\textit{\1}", text)
        return restore(text, saved)

    def footnote(
        self,
        match: re.Match[str],
        saved: list[str],
        keep: Callable[[str], str],
    ) -> str:
        links = LINK_PARTS.findall(match[1])
        if any(self.is_internal(href) for _, href in links):
            return match[0]
        parts = [self.link(label, href, saved) for label, href in links]
        body = "; ".join(parts)
        body = re.sub(
            r"^(\\href\{[^}]*\}\{)([a-záéíóúñ])",
            lambda m: m[1] + m[2].upper(),
            body,
        )
        return keep(rf"\footnote{{\notainforme{{{body}}}}}")

    def resolve(self, href: str) -> tuple[str, str]:
        path, _, anchor = href.partition("#")
        if not path:
            return self.name, anchor
        base = PurePosixPath("docs/thesis") / PurePosixPath(self.name).parent
        parts: list[str] = []
        for piece in (base / path).parts:
            if piece == "..":
                parts.pop()
            elif piece != ".":
                parts.append(piece)
        return "/".join(parts).removeprefix("docs/thesis/"), anchor

    def is_internal(self, href: str) -> bool:
        if re.match(r"[a-z]+:", href):
            return False
        path, _ = self.resolve(href)
        return path in CHAPTERS or path == "05_referencias.md"

    def link(self, label: str, href: str, saved: list[str]) -> str:
        text = self.inline(label, refs=False, saved=saved)
        if re.match(r"[a-z]+:", href):
            return rf"\href{{{escape_url(href)}}}{{{text}}}"
        path, anchor = self.resolve(href)
        if path == "05_referencias.md":
            return rf"\hyperlink{{ref:{anchor}}}{{{text}}}"
        if path in CHAPTERS:
            if f"{path}:{anchor}" in self.ctx.slugs:
                return rf"\hyperref[{heading_label(path, anchor)}]{{{text}}}"
            return rf"\hyperref[archivo:{CHAPTERS[path]}]{{{text}}}"
        url = f"{REPO_URL}/blob/{self.ctx.ref}/{path}" + (
            f"#{anchor}" if anchor else ""
        )
        return rf"\href{{{escape_url(url)}}}{{{text}}}"

    def references(self, text: str, keep: Callable[[str], str]) -> str:
        """Enlaza secciones, figuras, tablas y ecuaciones de la tesina."""

        def caption(m: re.Match[str]) -> str:
            kind = m[1].lower()
            if f"{kind}:{m[2]}" not in self.ctx.captions:
                return m[0]
            return f"{m[1]} " + keep(rf"\hyperref[{kind}:{m[2]}]{{{m[2]}}}")

        def section(m: re.Match[str]) -> str:
            if m[1] not in self.ctx.sections:
                return m[0]
            return keep(rf"\hyperref[sec:{m[1]}]{{{m[1]}}}")

        def equation(m: re.Match[str]) -> str:
            if m[1] not in self.ctx.equations:
                return m[0]
            return keep(rf"\hyperref[eq:{m[1]}]{{({m[1]})}}")

        text = re.sub(
            r"\b([Tt]abla|[Ff]igura|[Dd]iagrama) (\d+\.\d+)(?!\d|\.\d)",
            caption,
            text,
        )
        text = re.sub(r"\((\d+\.\d+)\)", equation, text)
        text = re.sub(r"(?<![\d.])(\d+\.\d+\.\d+)(?!\d|\.\d)", section, text)
        return re.sub(r"(?<=ección )(\d+\.\d+)(?!\d|\.\d)", section, text)

    # --- Bloques ----------------------------------------------------------

    def convert(self, text: str) -> str:
        lines = text.splitlines()
        out = [HEADER.rstrip()]
        i = 0
        while i < len(lines):
            line = lines[i].rstrip()
            if m := FIGURE_MARK.match(line):
                end = next(
                    k
                    for k in range(i, len(lines))
                    if lines[k].startswith("*Fuente:*")
                )
                out.append(self.figure(m[1], lines[i + 1 : end + 1]))
                i = end + 1
            elif not line or line == "---" or line.startswith("<!--"):
                out.append("")
                i += 1
            elif m := HEADING.match(line):
                out.append(self.heading(len(m[1]), m[2]))
                i += 1
            elif line == "$$":
                end = lines.index("$$", i + 1)
                out.append(equation_block(lines[i + 1 : end]))
                i = end + 1
            elif line.startswith("```"):
                end = next(
                    k
                    for k in range(i + 1, len(lines))
                    if lines[k].startswith("```")
                )
                body = "\n".join(lines[i + 1 : end])
                out.append("\\begin{verbatim}\n" + body + "\n\\end{verbatim}")
                i = end + 1
            elif m := CAPTION.match(line):
                if m[1] == "Diagrama":
                    block, i = self.diagram(m, lines, i)
                else:
                    block, i = self.captioned_table(m, lines, i)
                out.append(block)
            elif line.startswith("|"):
                rows, i = take_table(lines, i)
                out.append(self.table(rows))
            elif m := NOTE.match(line):
                out.append(self.note(m))
                i += 1
            elif ITEM.match(line):
                block, i = self.items(lines, i)
                out.append(block)
            else:
                out.append(self.inline(line, notes=True))
                i += 1
        return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"

    def heading(self, depth: int, title: str) -> str:
        labels = rf"\label{{{heading_label(self.name, slugify(title))}}}"
        if depth == 1:
            labels += rf"\label{{archivo:{CHAPTERS[self.name]}}}"
        if m := NUMBERED.match(strip_appendix(title)):
            level = LEVELS[m[1].count(".")]
            labels += rf"\label{{sec:{m[1]}}}"
            return rf"\{level}{{{self.title(m[2])}}}{labels}"
        text = self.title(title)
        if depth == 1:
            return (
                rf"\chapter*{{{text}}}\phantomsection{labels}"
                + "\n"
                + rf"\addcontentsline{{toc}}{{chapter}}{{{text}}}"
                + "\n"
                + rf"\markboth{{{text}}}{{{text}}}"
            )
        # En los capítulos 1 y 2 el «##» ya es una sección; en 3 y 4, una
        # subsección. Un título sin número va un nivel debajo.
        top = self.name.count("/") and not self.name.startswith("apendices")
        level = LEVELS[depth - 1 + (1 if top else 0)]
        out = rf"\{level}*{{{text}}}\phantomsection{labels}"
        if self.name == "apendices/b_reproducibilidad.md":
            # Una tabla larga no impide que su título quede solo al pie.
            out = "\\Needspace{9\\baselineskip}\n" + out
        return out

    def title(self, title: str) -> str:
        return self.inline(title, refs=False).replace("\\textit{", "\\emph{")

    def note(self, m: re.Match[str]) -> str:
        return rf"\nota{{{m[1]}}}{{{self.inline(m[2])}}}"

    def items(self, lines: Sequence[str], i: int) -> tuple[str, int]:
        first = ITEM.match(lines[i])
        env = "itemize" if first and first[1] == "*" else "enumerate"
        out = [rf"\begin{{{env}}}"]
        while i < len(lines) and (m := ITEM.match(lines[i])):
            out.append(rf"\item {self.inline(m[2], notes=True)}")
            i += 1
        out.append(rf"\end{{{env}}}")
        return "\n".join(out), i

    def captioned_table(
        self, m: re.Match[str], lines: Sequence[str], i: int
    ) -> tuple[str, int]:
        i += 1
        while not lines[i].strip():
            i += 1
        rows, i = take_table(lines, i)
        caption = (
            rf"\caption{{{self.inline(m[3])}}}"
            rf"\label{{tabla:{m[2]}}}"
        )
        return self.table(rows, caption), i

    def diagram(
        self, m: re.Match[str], lines: Sequence[str], i: int
    ) -> tuple[str, int]:
        start = next(
            k for k in range(i, len(lines)) if lines[k].startswith("```")
        )
        end = next(
            k
            for k in range(start + 1, len(lines))
            if lines[k].startswith("```")
        )
        k = end + 1
        while not lines[k].strip():
            k += 1
        note = NOTE.match(lines[k])
        out = [
            r"\begin{figure}[!htbp]",
            r"\centering",
            rf"\grafica{{{DIAGRAM_FILE}}}",
            rf"\caption*{{\textbf{{Diagrama {m[2]}.}} {self.inline(m[3])}}}"
            rf"\phantomsection\label{{diagrama:{m[2]}}}",
        ]
        if note:
            out.append(self.note(note))
            end = k
        return "\n".join([*out, r"\end{figure}"]), end + 1

    def figure(self, figure_id: str, lines: Sequence[str]) -> str:
        caption = next(m for ln in lines if (m := CAPTION.match(ln)))
        number = caption[2]
        notes = [m for ln in lines if (m := NOTE.match(ln))]
        is_diagram = any(ln.startswith("```mermaid") for ln in lines)
        out = [
            r"\begin{figure}[!htbp]",
            r"\centering",
            rf"\grafica{{{figure_id}}}",
            rf"\caption{{{self.inline(caption[3])}}}"
            rf"\label{{figura:{number}}}",
        ]
        out += [self.note(m) for m in notes]
        if not is_diagram:
            out.append(
                rf"\nota{{Datos}}{{\hyperref[datos:{number}]"
                rf"{{apéndice C}}.}}"
            )
            body = self.data(lines)
            self.figure_data.append((number, body))
        return "\n".join([*out, r"\end{figure}"])

    def data(self, lines: Sequence[str]) -> str:
        out: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith("|"):
                rows, i = take_table(lines, i)
                out.append(self.table(rows, breakable=False))
                continue
            if line and not CAPTION.match(line) and not NOTE.match(line):
                out.append(self.inline(line) + "\\par\\nopagebreak\n")
            i += 1
        return "\n".join(out)

    def table(
        self, rows: list[str], caption: str = "", *, breakable: bool = True
    ) -> str:
        """Tabla con los anchos según su texto.

        Las de datos son cortas y van enteras (`breakable=False`).
        """
        cells = [split_row(r) for r in rows]
        head, marks, body = cells[0], cells[1], cells[2:]
        widths = column_widths([head, *body])
        n = len(head)
        size = r"\small" if n <= 4 else r"\footnotesize"
        sep = "5pt" if n <= 6 else "3.5pt"
        if n >= 8:
            size = r"\scriptsize"
        spec = []
        for mark, w in zip(marks, widths, strict=True):
            align = r"\raggedright"
            if mark.endswith(":"):
                align = (
                    r"\centering" if mark.startswith(":") else r"\raggedleft"
                )
            spec.append(
                rf">{{{align}\arraybackslash}}"
                rf"p{{\dimexpr {w:.4f}\linewidth-2\tabcolsep\relax}}"
            )

        def row(values: Sequence[str], bold: bool = False) -> str:
            texts = [self.inline(v) for v in values]
            if bold:
                texts = [rf"\textbf{{{t}}}" if t else "" for t in texts]
            return " & ".join(texts) + r" \\"

        header = row(head, bold=True)
        if not breakable:
            return "\n".join(
                [
                    rf"{{{size}\setlength{{\tabcolsep}}{{{sep}}}%",
                    rf"\noindent\begin{{tabular}}{{@{{}}{''.join(spec)}@{{}}}}",
                    r"\toprule",
                    header,
                    r"\midrule",
                    *(row(values) for values in body),
                    r"\bottomrule",
                    r"\end{tabular}\par}",
                ]
            )
        out = [
            rf"\begingroup{size}\setlength{{\tabcolsep}}{{{sep}}}",
            rf"\begin{{longtable}}{{@{{}}{''.join(spec)}@{{}}}}",
        ]
        if caption:
            out.append(caption + r"\\")
        out += [r"\toprule", header, r"\midrule", r"\endfirsthead"]
        if caption:
            out.append(r"\caption[]{(continúa)}\\")
        out += [r"\toprule", header, r"\midrule", r"\endhead"]
        out += [r"\bottomrule", r"\endlastfoot"]
        out += [row(r) for r in body]
        out += [r"\end{longtable}", r"\endgroup"]
        return "\n".join(out)


def restore(text: str, saved: Sequence[str]) -> str:
    """Devuelve a su lugar lo que se apartó antes de escapar el texto."""
    while re.search(r"\x00\d+\x00", text):
        text = re.sub(r"\x00(\d+)\x00", lambda m: saved[int(m[1])], text)
    return text


def escape_url(url: str) -> str:
    return re.sub(r"([%#])", r"\\\1", url)


def heading_label(name: str, slug: str) -> str:
    ascii_slug = (
        unicodedata.normalize("NFKD", slug).encode("ascii", "ignore").decode()
    )
    return f"h:{CHAPTERS[name]}:{ascii_slug}"


def equation_block(lines: Sequence[str]) -> str:
    body = "\n".join(lines)
    m = re.search(r"\\tag\{([\d.]+)\}", body)
    if not m:
        return f"\\begin{{equation*}}\n{body}\n\\end{{equation*}}"
    # LaTeX numera la ecuación; el número del Markdown queda en su etiqueta.
    body = body.replace(m[0], rf"\label{{eq:{m[1]}}}")
    return f"\\begin{{equation}}\n{body}\n\\end{{equation}}"


def take_table(lines: Sequence[str], i: int) -> tuple[list[str], int]:
    rows = []
    while i < len(lines) and lines[i].startswith("|"):
        rows.append(lines[i])
        i += 1
    return rows, i


def split_row(row: str) -> list[str]:
    """Celdas de una fila; respeta `\\|` y las barras dentro de código."""
    cells, cell, in_code = [], "", False
    body = row.strip().removeprefix("|").removesuffix("|")
    k = 0
    while k < len(body):
        ch = body[k]
        if body[k : k + 2] == "\\|":
            cell += "|"
            k += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(cell.strip())
            cell = ""
        else:
            cell += ch
        k += 1
    return [*cells, cell.strip()]


def column_widths(rows: Sequence[Sequence[str]]) -> list[float]:
    """Reparte el ancho según el texto visible de cada columna."""
    weights: list[float] = []
    for col in zip(*rows, strict=True):
        texts = [re.sub(r"[*`]", "", LINK_PARTS.sub(r"\1", c)) for c in col]
        longest_word = max(
            (len(w) for t in texts for w in re.split(r"[\s_./]", t)),
            default=1,
        )
        mean = sum(len(t) for t in texts) / len(texts)
        longest = max(len(t) for t in texts)
        weight = min(max(mean, 0.6 * longest), 60)
        # Una celda corta («Banco Morado») no se parte en dos líneas.
        short = max((len(t) for t in texts[1:] if len(t) <= 16), default=0)
        weights.append(
            max(weight, longest_word * 1.3 + 1.5, short * 1.15 + 1.5, 5)
        )
    total = sum(weights)
    return [w / total for w in weights]


def render_references(root: Path) -> str:
    entries = json.loads((root / "references.json").read_text("utf-8"))
    entries = [e for e in entries if e.get("verified") is True]
    entries.sort(key=lambda e: str(e["apa"]).lower())
    out = [HEADER.rstrip(), r"\begin{referencias}"]
    for entry in entries:
        apa, url = str(entry["apa"]), ""
        if m := re.search(r"(https?://\S+)$", apa):
            url = rf"\url{{{m[1]}}}"
            apa = apa[: m.start()]
        text = escape(apa)
        text = re.sub(r"\*(.+?)\*", r"\\textit{\1}", text)
        out.append(rf"\item\hypertarget{{ref:{entry['id']}}}{{}}{text}{url}")
    return "\n".join([*out, r"\end{referencias}"]) + "\n"


def render_front(root: Path, ctx: Context) -> str:
    """Datos de la portada, resumen y palabras clave."""
    meta = json.loads((root / "thesis.json").read_text("utf-8"))
    cover = (root / "00_portada.md").read_text("utf-8")
    conv = Converter(ctx, "01_introduccion.md")
    title = next(ln[2:] for ln in cover.splitlines() if ln.startswith("# "))
    summary = cover.split("## Resumen", 1)[1].split("\n---", 1)[0].strip()
    paragraphs = [conv.inline(p, notes=True) for p in summary.split("\n\n")]
    values = {
        "TesinaTitulo": conv.title(title),
        "TesinaAutor": escape(meta["autor"]),
        "TesinaInstitucion": escape(meta["institucion"]),
        "TesinaPrograma": escape(meta["programa"]),
        "TesinaProfesor": escape(meta["profesor"]),
        "TesinaFecha": escape(meta["anio"]),
        "TesinaResumen": "\n\n".join(paragraphs),
    }
    lines = [HEADER.rstrip()]
    lines += [
        rf"\newcommand{{\{k}}}{{{v}}}"
        if k != "TesinaResumen"
        else rf"\newcommand{{\{k}}}{{%" + f"\n{v}}}"
        for k, v in values.items()
    ]
    return "\n".join(lines) + "\n"


def build(root: Path = THESIS) -> dict[str, str]:
    """Contenido de cada .tex, por nombre de archivo."""
    ctx = Context.build(root)
    files = {"portada.tex": render_front(root, ctx)}
    data: list[str] = []
    for name, stem in CHAPTERS.items():
        conv = Converter(ctx, name)
        files[f"{stem}.tex"] = conv.convert(ctx.files[name])
        for number, body in conv.figure_data:
            data.append(
                rf"\section*{{Figura {number}}}\phantomsection"
                rf"\label{{datos:{number}}}" + f"\n{body}"
            )
    files["referencias.tex"] = render_references(root)
    files["apendice_c.tex"] = (
        HEADER
        + "\\chapter{Datos de las figuras}\n\n"
        + "Cada tabla contiene los datos de la gráfica del mismo número.\n\n"
        + "\n\n".join(data)
        + "\n"
    )
    return files


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="solo compara; no escribe"
    )
    args = parser.parse_args(argv)
    files = build()
    if args.check:
        stale = [
            name
            for name, text in files.items()
            if not (OUT / name).is_file()
            or (OUT / name).read_text("utf-8") != text
        ]
        for name in stale:
            print(f"desactualizado: docs/tesina/capitulos/{name}")
        return 1 if stale else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
    print(f"{len(files)} archivos en docs/tesina/capitulos/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
