"""Verifica el reporte de `docs/thesis/` y genera sus referencias (solo stdlib).

Comprobaciones:

1. Ningún nombre real de banco fuera de la declaración de patrocinio, que va
   entre `<!-- patrocinio -->` y `<!-- /patrocinio -->`, ni fuera de los
   metadatos de `thesis.json` (el nombre oficial del programa).
2. Ningún archivo de `data/` trae columnas o claves de reseña individual
   (`id_resena`, `texto*`, `text_key`).
3. Cada cita (`05_referencias.md#<id>`) existe en `references.json` y está
   verificada.
4. Los enlaces relativos de los capítulos apuntan a archivos que existen.
5. Cada figura marcada con `<!-- figura: <id> -->` está en `figuras.json`, y
   cada fuente de `figuras.json` existe.
6. Sin códigos del backlog (lenguaje común).
7. Ningún enlace ni fuente de figura apunta a `docs/backlog/`, ninguna
   palabra de la gestión del proyecto («épica», «backlog») y el documento
   se llama a sí mismo «reporte», no «tesis».
8. Los enlaces a artefactos (JSON, código, configuración) solo van en el
   apéndice de reproducibilidad; los capítulos enlazan informes (`.md`).
9. `05_referencias.md` está al día con `references.json`.

    uv run python tools/check_thesis.py                       # verifica
    uv run python tools/check_thesis.py --write-references    # regenera
"""

import argparse
import csv
import json
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

THESIS_DIR = Path(__file__).resolve().parent.parent / "docs" / "thesis"
REFERENCES_MD = "05_referencias.md"
METADATA = "thesis.json"

BANK_NAMES = re.compile(
    r"\b(?:bbva|bancomer|azteca|santander|nubank|nu\s+m[eé]xico|banorte)\b"
    r"|\bNu\b",
    re.IGNORECASE,
)
# `\bNu\b` sin IGNORECASE: «nu» en minúsculas no es un banco.
NU_EXACT = re.compile(r"\bNu\b")
SPONSOR_START = "<!-- patrocinio -->"
SPONSOR_END = "<!-- /patrocinio -->"

FORBIDDEN_COLUMN = re.compile(r"^(?:id_resena|text_key|texto.*)$", re.I)

CITATION = re.compile(r"05_referencias\.md#([A-Za-z0-9_-]+)")
LINK = re.compile(r"\]\(([^)\s]+)\)")
FIGURE_MARK = re.compile(r"<!--\s*figura:\s*([A-Za-z0-9_.-]+)\s*-->")

# Códigos del backlog: modelos (M4), decisiones (P8-9, D12), filas de la
# FMEA (F-01) y épicas (EPIC-6). «D3» es la biblioteca de gráficas.
BACKLOG_CODE = re.compile(
    r"\bM\d\b|\bP\d+-\d+\b|\bD(?:[0-24-9]|\d{2,})\b|\bF-\d{2}\b|\bEPIC-\d\b"
)

BACKLOG_LINK = re.compile(r"(?:^|/)backlog/")
PROJECT_WORDS = re.compile(
    r"\b(?:[ée]picas?|backlog)\b|\b(?:esta|la)\s+tesis\b", re.IGNORECASE
)
NOT_REPORT = {REFERENCES_MD}
REPRODUCIBILITY = "apendices/b_reproducibilidad.md"
ARTIFACT_LINK = re.compile(
    r"\.(?:json|py|ya?ml|toml|tsx?|csv|parquet)(?:#.*)?$"
)


@dataclass(frozen=True)
class Problem:
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _text_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in {".md", ".mdx", ".json", ".csv"}:
            yield path


def _chapters(root: Path) -> Iterator[Path]:
    for path in _text_files(root):
        if path.suffix in {".md", ".mdx"}:
            yield path


def _strip_code(line: str) -> str:
    """Quita el código en línea y los destinos de los enlaces."""
    line = re.sub(r"`[^`]*`", "", line)
    return re.sub(r"\]\([^)]*\)", "]", line)


def check_bank_names(root: Path) -> list[Problem]:
    problems: list[Problem] = []
    for path in _text_files(root):
        # Los metadatos de la portada llevan el nombre oficial del programa.
        if path.name == METADATA:
            continue
        in_sponsor = False
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            if SPONSOR_START in line:
                in_sponsor = True
            if not in_sponsor:
                for match in BANK_NAMES.finditer(line):
                    word = match.group(0)
                    if word.lower() == "nu" and not NU_EXACT.fullmatch(word):
                        continue
                    problems.append(
                        Problem(
                            _rel(path, root),
                            number,
                            f"nombre real de banco: {word!r}",
                        )
                    )
            if SPONSOR_END in line:
                in_sponsor = False
    return problems


def _json_keys(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from _json_keys(item)
    elif isinstance(value, list):
        for item in value:
            yield from _json_keys(item)


def check_data_columns(root: Path) -> list[Problem]:
    data_dir = root / "data"
    if not data_dir.is_dir():
        return []
    problems: list[Problem] = []
    for path in sorted(data_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix == ".json":
            keys = set(_json_keys(json.loads(path.read_text("utf-8"))))
        elif path.suffix == ".csv":
            with path.open(encoding="utf-8", newline="") as handle:
                keys = set(next(csv.reader(handle), []))
        else:
            problems.append(
                Problem(_rel(path, root), 1, "formato no permitido en data/")
            )
            continue
        for key in sorted(k for k in keys if FORBIDDEN_COLUMN.match(k)):
            problems.append(
                Problem(_rel(path, root), 1, f"columna prohibida: {key!r}")
            )
    return problems


def load_references(root: Path) -> list[dict[str, Any]]:
    path = root / "references.json"
    if not path.is_file():
        return []
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("references.json debe ser una lista")
    return entries


def check_citations(root: Path) -> list[Problem]:
    by_id = {str(e.get("id")): e for e in load_references(root)}
    problems: list[Problem] = []
    for path in _chapters(root):
        if path.name == REFERENCES_MD:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            for ref_id in CITATION.findall(line):
                entry = by_id.get(ref_id)
                if entry is None:
                    message = f"cita sin entrada: {ref_id!r}"
                elif entry.get("verified") is not True:
                    message = f"cita sin verificar: {ref_id!r}"
                else:
                    continue
                problems.append(Problem(_rel(path, root), number, message))
    return problems


def check_links(root: Path) -> list[Problem]:
    problems: list[Problem] = []
    for path in _chapters(root):
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            for target in LINK.findall(line):
                if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                    continue
                file_part = target.split("#", 1)[0]
                if file_part and not (path.parent / file_part).exists():
                    problems.append(
                        Problem(
                            _rel(path, root),
                            number,
                            f"enlace roto: {target}",
                        )
                    )
    return problems


def check_figures(root: Path) -> list[Problem]:
    registry_path = root / "figuras.json"
    registry: dict[str, Any] = {}
    problems: list[Problem] = []
    if registry_path.is_file():
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        for fig_id, spec in registry.items():
            for source in spec.get("source", []):
                if not (root / source).exists():
                    problems.append(
                        Problem(
                            "figuras.json",
                            1,
                            f"{fig_id}: fuente inexistente {source}",
                        )
                    )
    marked: set[str] = set()
    for path in _chapters(root):
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            for fig_id in FIGURE_MARK.findall(line):
                marked.add(fig_id)
                if fig_id not in registry:
                    problems.append(
                        Problem(
                            _rel(path, root),
                            number,
                            f"figura sin registro: {fig_id!r}",
                        )
                    )
    for fig_id in sorted(set(registry) - marked):
        problems.append(
            Problem("figuras.json", 1, f"figura sin usar: {fig_id!r}")
        )
    return problems


def check_backlog_codes(root: Path) -> list[Problem]:
    problems: list[Problem] = []
    for path in _chapters(root):
        if path.name in NOT_REPORT:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            for code in BACKLOG_CODE.findall(_strip_code(line)):
                problems.append(
                    Problem(
                        _rel(path, root), number, f"código del backlog: {code}"
                    )
                )
    return problems


def check_artifact_links(root: Path) -> list[Problem]:
    problems: list[Problem] = []
    for path in _chapters(root):
        rel = _rel(path, root)
        if path.name in NOT_REPORT or rel == REPRODUCIBILITY:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            for target in LINK.findall(line):
                if re.match(r"^[a-z]+:", target):
                    continue
                if ARTIFACT_LINK.search(target):
                    problems.append(
                        Problem(
                            rel,
                            number,
                            f"enlace a artefacto fuera del apéndice: {target}",
                        )
                    )
    return problems


def check_project_language(root: Path) -> list[Problem]:
    problems: list[Problem] = []
    for path in _chapters(root):
        if path.name in NOT_REPORT:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            rel = _rel(path, root)
            for target in LINK.findall(line):
                if BACKLOG_LINK.search(target):
                    problems.append(
                        Problem(rel, number, f"enlace al backlog: {target}")
                    )
            for word in PROJECT_WORDS.findall(_strip_code(line)):
                problems.append(
                    Problem(rel, number, f"lenguaje del proyecto: {word!r}")
                )
    registry_path = root / "figuras.json"
    if registry_path.is_file():
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        for fig_id, spec in registry.items():
            for source in spec.get("source", []):
                if BACKLOG_LINK.search(source):
                    problems.append(
                        Problem(
                            "figuras.json",
                            1,
                            f"{fig_id}: fuente en el backlog {source}",
                        )
                    )
    return problems


def render_references(entries: Sequence[dict[str, Any]]) -> str:
    verified = [e for e in entries if e.get("verified") is True]
    verified.sort(key=lambda e: str(e.get("apa", "")).lower())
    lines = [
        "# 5. Referencias",
        "",
        "<!-- Generado por tools/check_thesis.py --write-references desde"
        " references.json; no se edita a mano. -->",
        "",
        "Formato APA 7. Solo entradas verificadas en la fuente primaria"
        " (ver `references.json` y `docs/governance/references.md`).",
        "",
    ]
    for entry in verified:
        lines.append(f'<a id="{entry["id"]}"></a>')
        lines.append("")
        lines.append(str(entry["apa"]))
        lines.append("")
    return "\n".join(lines)


def check_references_file(root: Path) -> list[Problem]:
    entries = load_references(root)
    if not entries:
        return []
    path = root / REFERENCES_MD
    current = path.read_text(encoding="utf-8") if path.is_file() else ""
    if current != render_references(entries):
        return [
            Problem(
                REFERENCES_MD,
                1,
                "desactualizado; correr --write-references",
            )
        ]
    return []


def run_checks(root: Path) -> list[Problem]:
    return [
        *check_bank_names(root),
        *check_data_columns(root),
        *check_citations(root),
        *check_links(root),
        *check_figures(root),
        *check_backlog_codes(root),
        *check_project_language(root),
        *check_artifact_links(root),
        *check_references_file(root),
    ]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=THESIS_DIR)
    parser.add_argument("--write-references", action="store_true")
    args = parser.parse_args(argv)
    root: Path = args.root
    if not root.is_dir():
        print(f"no existe {root}", file=sys.stderr)
        return 2
    if args.write_references:
        text = render_references(load_references(root))
        (root / REFERENCES_MD).write_text(text, encoding="utf-8")
    problems = run_checks(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f"{len(problems)} problemas", file=sys.stderr)
        return 1
    print("reporte sin problemas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
