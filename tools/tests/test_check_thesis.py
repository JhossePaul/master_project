"""Pruebas del verificador del reporte (sin red)."""

import json
from pathlib import Path

import pytest

from tools import check_thesis as ct

REF = {
    "id": "guo2017",
    "verified": True,
    "apa": "Guo, C., Pleiss, G., Sun, Y. y Weinberger, K. Q. (2017). Título.",
}


def _thesis(tmp_path: Path, text: str, refs: list[dict] | None = None) -> Path:
    root = tmp_path / "thesis"
    root.mkdir()
    (root / "01_cap.md").write_text(text, encoding="utf-8")
    entries = [REF] if refs is None else refs
    (root / "references.json").write_text(json.dumps(entries), "utf-8")
    (root / "05_referencias.md").write_text(
        ct.render_references(entries), encoding="utf-8"
    )
    return root


def test_tesis_limpia(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path,
        "El Banco Azul ([Guo et al., 2017](05_referencias.md#guo2017)).\n"
        "Uso D3 y una GPU T4; la nueva regla no aplica.\n",
    )
    assert ct.run_checks(root) == []


def test_nombre_de_banco_fuera_del_patrocinio(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path,
        "<!-- patrocinio -->\nLa patrocinó BBVA.\n<!-- /patrocinio -->\n"
        "Santander y Nu aparecen aquí.\n",
    )
    problems = ct.check_bank_names(root)
    assert [p.line for p in problems] == [4, 4]
    assert "Santander" in problems[0].message


def test_nu_en_mayusculas_no_es_banco(tmp_path: Path) -> None:
    root = _thesis(tmp_path, "La sigla NU no cuenta.\n")
    assert ct.check_bank_names(root) == []


def test_columnas_prohibidas_en_data(tmp_path: Path) -> None:
    root = _thesis(tmp_path, "x\n")
    data = root / "data"
    data.mkdir()
    (data / "ok.json").write_text(json.dumps([{"banco": "azul"}]), "utf-8")
    (data / "mal.json").write_text(
        json.dumps({"filas": [{"texto_limpio": "x"}]}), "utf-8"
    )
    (data / "mal.csv").write_text("id_resena,valor\n1,2\n", "utf-8")
    (data / "nota.txt").write_text("x", "utf-8")
    messages = sorted(str(p) for p in ct.check_data_columns(root))
    assert len(messages) == 3
    assert any("texto_limpio" in m for m in messages)
    assert any("id_resena" in m for m in messages)
    assert any("formato" in m for m in messages)


def test_citas_sin_entrada_o_sin_verificar(tmp_path: Path) -> None:
    refs = [REF, {"id": "chow1970", "verified": False, "apa": "Chow."}]
    root = _thesis(
        tmp_path,
        "[a](05_referencias.md#chow1970) [b](05_referencias.md#nadie2020)\n",
        refs,
    )
    messages = [p.message for p in ct.check_citations(root)]
    assert messages == [
        "cita sin verificar: 'chow1970'",
        "cita sin entrada: 'nadie2020'",
    ]


def test_enlaces_rotos(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path,
        "[ok](05_referencias.md) [web](https://x.org) [ancla](#a) "
        "[roto](../no_existe.md#x)\n",
    )
    problems = ct.check_links(root)
    assert [p.message for p in problems] == ["enlace roto: ../no_existe.md#x"]


def test_figuras(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path, "<!-- figura: f1 -->\n<!-- figura: sin_registro -->\n"
    )
    (root / "metrics.json").write_text("{}", "utf-8")
    registry = {
        "f1": {"source": ["metrics.json"]},
        "f2": {"source": ["no_existe.json"]},
    }
    (root / "figuras.json").write_text(json.dumps(registry), "utf-8")
    messages = sorted(p.message for p in ct.check_figures(root))
    assert messages == [
        "f2: fuente inexistente no_existe.json",
        "figura sin registro: 'sin_registro'",
        "figura sin usar: 'f2'",
    ]


def test_codigos_del_backlog(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path,
        "M4 y P8-9, D12, F-01 y EPIC-6.\n`M4` en código y [x](a_M4.md) no.\n",
    )
    codes = [p.message.split(": ")[1] for p in ct.check_backlog_codes(root)]
    assert codes == ["M4", "P8-9", "D12", "F-01", "EPIC-6"]


def test_lenguaje_del_proyecto(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path,
        "Ver [plan](../backlog/epic_6.md) y [otro](../operations/x.md).\n"
        "La épica de despliegue y esta tesis.\n"
        "Las tesis de otros autores y `backlog` en código no cuentan.\n",
    )
    (root / "figuras.json").write_text(
        json.dumps({"f": {"source": ["../backlog/epic_7.md"]}}), "utf-8"
    )
    problems = ct.check_project_language(root)
    assert [(p.path, p.line) for p in problems] == [
        ("01_cap.md", 1),
        ("01_cap.md", 2),
        ("01_cap.md", 2),
        ("figuras.json", 1),
    ]
    assert "backlog" in problems[0].message


def test_artefactos_solo_en_el_apendice(tmp_path: Path) -> None:
    root = _thesis(
        tmp_path,
        "[informe](../a/informe.md) y [métricas](../a/m.json#k)\n"
        "[código](../s/delta.py) y [web](https://x.org/a.json)\n",
    )
    apendices = root / "apendices"
    apendices.mkdir()
    (apendices / "b_reproducibilidad.md").write_text(
        "[métricas](../../a/m.json)\n", "utf-8"
    )
    problems = ct.check_artifact_links(root)
    assert [(p.path, p.line) for p in problems] == [
        ("01_cap.md", 1),
        ("01_cap.md", 2),
    ]


def test_referencias_desactualizadas(tmp_path: Path) -> None:
    root = _thesis(tmp_path, "x\n")
    (root / "05_referencias.md").write_text("viejo", "utf-8")
    assert len(ct.check_references_file(root)) == 1
    assert ct.main(["--root", str(root), "--write-references"]) == 0
    assert ct.check_references_file(root) == []


def test_render_solo_verificadas_y_ordenadas() -> None:
    text = ct.render_references(
        [
            {"id": "z", "verified": True, "apa": "Zeiler, M. (2014)."},
            {"id": "x", "verified": False, "apa": "Nadie, A. (2000)."},
            REF,
        ]
    )
    assert text.index("Guo") < text.index("Zeiler")
    assert "Nadie" not in text
    assert '<a id="guo2017"></a>' in text


def test_main_codigos_de_salida(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert ct.main(["--root", str(tmp_path / "no")]) == 2
    root = _thesis(tmp_path, "Banorte\n")
    assert ct.main(["--root", str(root)]) == 1
    assert "1 problemas" in capsys.readouterr().err
    (root / "01_cap.md").write_text("Banco Gris\n", "utf-8")
    assert ct.main(["--root", str(root)]) == 0


def test_sin_referencias_ni_data(tmp_path: Path) -> None:
    root = tmp_path / "vacia"
    root.mkdir()
    assert ct.load_references(root) == []
    assert ct.check_data_columns(root) == []
    assert ct.check_references_file(root) == []
    (root / "references.json").write_text("{}", "utf-8")
    with pytest.raises(ValueError):
        ct.load_references(root)


def test_la_tesis_del_repo_pasa() -> None:
    if not ct.THESIS_DIR.is_dir():
        pytest.skip("docs/thesis/ no existe")
    assert [str(p) for p in ct.run_checks(ct.THESIS_DIR)] == []
