"""Pruebas del extractor de datos de las figuras del reporte."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tools import build_thesis_figures as figs

ROOT = Path(__file__).resolve().parents[2]

THESIS = ROOT / "docs" / "thesis"


def _data(fig_id: str) -> Any:
    return json.loads(figs.render(fig_id))["datos"]


def _figure_table(fig_id: str) -> str:
    """El bloque de la figura en el texto, de la marca a la fuente."""
    for path in THESIS.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        start = text.find(f"<!-- figura: {fig_id} -->")
        if start >= 0:
            end = text.find("*Fuente:*", start)
            return text[start:end]
    raise AssertionError(f"figura {fig_id} no aparece en el texto")


def test_los_datos_versionados_estan_al_dia() -> None:
    assert figs.main(["--check"]) == 0


def test_cada_figura_con_json_tiene_extractor() -> None:
    registry = json.loads((THESIS / "figuras.json").read_text("utf-8"))
    with_json = {
        fid
        for fid, spec in registry.items()
        if any(s.endswith(".json") for s in spec["source"])
    }
    assert set(figs.FIGURES) == with_json


@pytest.mark.parametrize("fig_id", list(figs.FIGURES))
def test_sin_nombres_reales_ni_columnas_de_resena(fig_id: str) -> None:
    text = figs.render(fig_id)
    assert not re.search(
        r"\b(?:bbva|azteca|santander|nubank|banorte)\b", text, re.I
    )
    assert '"id_resena"' not in text
    assert '"texto' not in text


def test_estrellas_contra_oro_coincide_con_el_texto() -> None:
    table = _figure_table("fig3_01_estrellas_vs_oro")
    one_star = next(f for f in _data("fig3_01_estrellas_vs_oro")["filas"])
    assert one_star["oro"] == {"NEG": 129, "NEU": 5, "POS": 1}
    assert "| 1★ | 129 | 5 | 1 | 135 | 97.7 % |" in table


def _numbers(row: str) -> list[float]:
    """Las cifras de una fila de tabla, con signo (también el menos −)."""
    return [
        float(n.replace("−", "-"))
        for n in re.findall(r"[−+-]?\d+(?:\.\d+)?", row)
    ]


def _row(table: str, label: str) -> str:
    return next(line for line in table.splitlines() if label in line)


def _close(a: float, b: float, digits: int) -> bool:
    """Iguales al redondear a `digits` decimales hacia arriba."""
    return abs(a - b) <= 0.5 * 10**-digits + 1e-9


def test_cobertura_elegida_coincide_con_el_texto() -> None:
    rows = _data("fig3_05_cobertura_riesgo")["filas"]
    chosen = next(r for r in rows if r["objetivo"] == 0.9)
    row = _numbers(_row(_figure_table("fig3_05_cobertura_riesgo"), "**90 %**"))
    # | 90 % | 0.901 | 0.42 % [0.03, 1.06] | 0.974 | ...
    assert _close(chosen["cobertura"], row[1], 3)
    assert _close(chosen["riesgo"] * 100, row[2], 2)
    assert _close(chosen["umbral"], row[5], 3)


def test_gap_por_banco_coincide_con_el_texto() -> None:
    table = _figure_table("fig3_07_gap_banco")
    for data in _data("fig3_07_gap_banco")["filas"]:
        label = (
            f"**{data['ambito']}**"
            if data["ambito"] == "Corpus"
            else data["ambito"]
        )
        nums = _numbers(_row(table, f"| {label} |"))
        # | Banco | estrellas | puntaje | gap PPI [lo, hi] | ...
        gap = data["gap_ppi"]
        expected = [gap["estimacion"], *gap["ic"]]
        assert all(
            _close(a, b, 3) for a, b in zip(expected, nums[2:5], strict=True)
        )


def test_ancho_ppi_coincide_con_el_texto() -> None:
    table = _figure_table("fig3_06_ancho_ppi")
    neg = _data("fig3_06_ancho_ppi")["medidas"][0]["filas"]
    corpus = next(r for r in neg if r["ambito"] == "Corpus")
    assert f"| 6.5 | {corpus['ppi_gemini'] * 100:.1f} (4.1×)" in table


def test_ventanas_coinciden_con_el_texto() -> None:
    table = _figure_table("fig3_12_ventanas")
    for serie in _data("fig3_12_ventanas")["series"]:
        first = serie["puntos"][0]
        assert f"{first['recall'] * 100:.1f} % ({first['detectados']})" in table
