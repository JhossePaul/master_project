"""Pruebas del conversor de `docs/thesis/` a LaTeX."""

import re

import pytest

from tools.build_thesis_latex import (
    OUT,
    Context,
    Converter,
    build,
    column_widths,
    split_row,
)


@pytest.fixture
def converter() -> Converter:
    ctx = Context(
        files={},
        sections={"3.1.1"},
        captions={"figura:3.2"},
        equations={"3.1"},
    )
    return Converter(ctx, "03_analisis/02_resultados.md")


def test_inline_escapes_text_but_not_math_or_code(
    converter: Converter,
) -> None:
    out = converter.inline("El 5 % de `a_b` con **$x_i$** y *gap*")
    assert r"5\,\%" in out
    assert r"\texttt{a\_\allowbreak{}b}" in out
    assert r"\textbf{$x_i$}" in out
    assert r"\textit{gap}" in out


def test_thousands_use_a_thin_space(converter: Converter) -> None:
    assert converter.inline("2 649 047 filas") == r"2\,649\,047 filas"


def test_known_references_are_linked(converter: Converter) -> None:
    out = converter.inline("La sección 3.1.1, la figura 3.2 y (3.1); 9.9.9")
    assert r"\hyperref[sec:3.1.1]{3.1.1}" in out
    assert r"\hyperref[figura:3.2]{3.2}" in out
    assert r"\hyperref[eq:3.1]{(3.1)}" in out
    assert out.endswith("9.9.9")


def test_report_links_become_footnotes_and_citations_do_not(
    converter: Converter,
) -> None:
    report = "Dato ([informe, sección 1](../../analytics/x.md#a))."
    out = converter.inline(report, notes=True)
    assert out.startswith(r"Dato\footnote{\notainforme{\href{")
    assert "/blob/main/docs/analytics/x.md" in out
    assert "{Informe, sección 1}" in out
    cite = "Dato ([Cohen, 1960](../05_referencias.md#cohen1960))."
    out = converter.inline(cite, notes=True)
    assert out == r"Dato (\hyperlink{ref:cohen1960}{Cohen, 1960})."


def test_report_links_use_the_published_commit() -> None:
    ctx = Context(files={}, ref="abc123")
    converter = Converter(ctx, "03_analisis/02_resultados.md")
    out = converter.inline("[informe](../../analytics/x.md)")
    assert "/blob/abc123/docs/analytics/x.md" in out


def test_equation_uses_the_automatic_number(converter: Converter) -> None:
    out = converter.convert("$$\nx = 1\n\\tag{3.1}\n$$")
    assert r"\label{eq:3.1}" in out
    assert r"\tag" not in out


def test_split_row_keeps_escaped_bars_and_code() -> None:
    assert split_row(r"| P(a \| b) | `x|y` |") == ["P(a | b)", "`x|y`"]


def test_column_widths_add_up_to_one() -> None:
    widths = column_widths([["a", "Texto largo"], ["1", "otra celda"]])
    assert sum(widths) == pytest.approx(1)


def test_generated_chapters_are_up_to_date() -> None:
    for name, text in build().items():
        assert (OUT / name).read_text("utf-8") == text, name


def test_every_internal_reference_has_a_target() -> None:
    text = "\n".join(build().values())
    labels = set(re.findall(r"\\label\{([^}]+)\}", text))
    targets = set(re.findall(r"\\hyperref\[([^\]]+)\]", text))
    assert targets - labels == set()
    anchors = set(re.findall(r"\\hypertarget\{([^}]+)\}", text))
    cites = set(re.findall(r"\\hyperlink\{([^}]+)\}", text))
    assert cites - anchors == set()
