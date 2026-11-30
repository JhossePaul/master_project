"""Extrae los datos de las figuras del reporte desde las métricas del proyecto.

Las gráficas del reporte (sección `/reporte` del portal) no se transcriben:
salen de los JSON de métricas de `docs/analytics/`. Este script toma de cada
fuente solo lo que dibuja una figura y lo escribe en
`docs/thesis/data/<figura>.json`, con los bancos ya con su seudónimo, para
que el portal no cargue los JSON completos (más de 1 MB) ni vea nombres
reales.

Uso, desde la raíz del repo:

    uv run python tools/build_thesis_figures.py           # escribe
    uv run python tools/build_thesis_figures.py --check   # falla si difiere

Las figuras 4.1 a 4.4 son diagramas Mermaid dentro del texto y no tienen
archivo de datos.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ANALYTICS = ROOT / "docs" / "analytics"
OUT = ROOT / "docs" / "thesis" / "data"

# Seudónimo por color de cada banco (el mismo del portal y del reporte).
PSEUDONYM: dict[str, str] = {
    "BBVA": "Banco Azul",
    "AZTECA": "Banco Verde",
    "SANTANDER": "Banco Rojo",
    "NUBANK": "Banco Morado",
    "BANORTE": "Banco Gris",
}
BANK_ORDER = ["BBVA", "SANTANDER", "AZTECA", "BANORTE", "NUBANK"]

FAMILIES: dict[str, str] = {
    "FA": "Falla general de la app",
    "AC": "Acceso y autenticación",
    "TR": "Transferencias y pagos",
    "PR": "Productos y cuentas",
    "LE": "Lentitud general",
    "UX": "Usabilidad y recorrido",
    "AT": "Atención",
    "CO": "Compatibilidad, instalación y actualización",
    "DI": "Dinero y cargos",
    "DV": "Diseño visual",
    "OT": "Otro problema (último recurso)",
}

Json = dict[str, Any]


def _load(rel: str) -> Any:
    return json.loads((ANALYTICS / rel).read_text(encoding="utf-8"))


def _r(value: float | None, digits: int = 4) -> float | None:
    return None if value is None else round(float(value), digits)


def _interval(block: Json) -> Json:
    return {
        "estimacion": _r(block["estimacion"]),
        "ic": [_r(block["ic"][0]), _r(block["ic"][1])],
        "ancho": _r(block["ancho"]),
    }


# --- Figura 3.1 -------------------------------------------------------------


def fig3_01() -> tuple[list[str], Json]:
    sources = [
        "labeling/gold_v1_metrics.json",
        "labeling/silver_v0_metrics.json",
    ]
    gold = _load(sources[0])["poblacion_dev_aleatorio"]["confusion_estrellas"]
    silver = _load(sources[1])["plata_por_estrellas"]
    rows = []
    for g in sorted(gold, key=lambda r: r["estrellas"]):
        s = next(x for x in silver if x["estrellas"] == g["estrellas"])
        rows.append(
            {
                "estrellas": g["estrellas"],
                "oro": {c: g[c] for c in ("NEG", "NEU", "POS")},
                "plata": {
                    "NEG": _r(s["neg"]),
                    "NEU": _r(s["neu"]),
                    "POS": _r(s["pos"]),
                },
                "plata_filas": s["filas"],
            }
        )
    return sources, {"filas": rows}


# --- Figura 3.2 -------------------------------------------------------------

LADDER: list[tuple[str, list[str]]] = [
    ("Las estrellas como clasificador", ["M0"]),
    ("TextBlob (léxico en inglés)", ["T0_textblob"]),
    ("RoBERTuito sin ajuste", ["M2_robertuito"]),
    ("BETO sin ajuste", ["M2_beto"]),
    ("TF-IDF, estrellas", ["M3"]),
    ("TF-IDF, estrellas + confident learning", ["M7"]),
    ("TF-IDF, estrellas + corrección forward", ["M6"]),
    ("TF-IDF + regresión logística, plata", ["M1"]),
    ("Delora (limpias y RCE)", [f"M8_robertuito_s{i}" for i in (1, 2, 3)]),
    (
        "Delora (solo limpias)",
        [f"M8_robertuito_solo_limpias_s{i}" for i in (1, 2, 3)],
    ),
    (
        "RoBERTuito, label smoothing 0.1",
        [f"M5_robertuito_ls0.1_s{i}" for i in (1, 2, 3)],
    ),
    ("BETO ajustado, plata", [f"M4_beto_s{i}" for i in (1, 2, 3)]),
    (
        "RoBERTuito ajustado, plata",
        [f"M4_robertuito_s{i}" for i in (1, 2, 3)],
    ),
    ("Gemini, clasificador directo", ["M9_gemini"]),
]
DEPLOYED = "RoBERTuito ajustado, plata"


def fig3_02() -> tuple[list[str], Json]:
    sources = ["sentiment/sentiment_models_gold_v1_metrics.json"]
    data = _load(sources[0])
    models = []
    for label, keys in LADDER:
        runs = []
        for key in keys:
            rnd = data["oro_dev"][key]["muestra"]
            tgt = data["oro_dev_dirigido"][key]["muestra"]
            runs.append(
                {
                    "kappa": _r(rnd["kappa"]),
                    "kappa_ic": [_r(v) for v in rnd["kappa_ic95"]],
                    "kappa_dirigido": _r(tgt["kappa"]),
                    "kappa_dirigido_ic": [_r(v) for v in tgt["kappa_ic95"]],
                    "macro_f1": _r(rnd["macro_f1"]),
                    "f1_neu": _r(rnd["f1_por_clase"]["NEU"]),
                }
            )
        models.append(
            {"modelo": label, "desplegado": label == DEPLOYED, "corridas": runs}
        )
    return sources, {"modelos": models}


# --- Figura 3.3 -------------------------------------------------------------


def fig3_03() -> tuple[list[str], Json]:
    sources = [
        "sentiment/sentiment_models_gold_v1_metrics.json",
        "sentiment/sentiment_models_test_metrics.json",
    ]
    dev = _load(sources[0])["oro_dev_confusion"]
    test = _load(sources[1])

    def matrix(key: str) -> list[Json]:
        return [
            {"oro": r["oro"], **{c: r[c] for c in ("NEG", "NEU", "POS")}}
            for r in dev[key]
        ]

    metrics = [
        ("κ", "kappa", lambda m: m["kappa"]),
        ("F1 NEG", "f1_NEG", lambda m: m["f1_por_clase"]["NEG"]),
        ("F1 NEU", "f1_NEU", lambda m: m["f1_por_clase"]["NEU"]),
        ("F1 POS", "f1_POS", lambda m: m["f1_por_clase"]["POS"]),
        ("Recall NEG", "neg_recall", lambda m: m["neg_recall"]),
        ("Precisión NEG", "neg_precision", lambda m: m["neg_precision"]),
    ]
    columns = [
        ("RoBERTuito, semilla 1", "M4_robertuito_s1_ppi"),
        ("Semilla 2", "M4_robertuito_s2_ppi"),
        ("Semilla 3", "M4_robertuito_s3_ppi"),
        ("Gemini", "M9_gemini"),
    ]
    diff = test["m9_menos_m4_regla"]["M4_robertuito_s1_ppi"]
    rows = []
    for label, diff_key, getter in metrics:
        rows.append(
            {
                "metrica": label,
                "valores": {
                    col: _r(getter(test["modelos"][key]["muestra"]))
                    for col, key in columns
                },
                "gemini_menos_s1": {
                    "diferencia": _r(diff[diff_key]["diferencia"]),
                    "ic": [_r(v) for v in diff[diff_key]["ic95"]],
                },
            }
        )
    return sources, {
        "confusion_dev": {
            "RoBERTuito ajustado (semilla 1)": matrix("M4_robertuito_s1"),
            "Gemini": matrix("M9_gemini"),
        },
        "test": {"columnas": [c for c, _ in columns], "filas": rows},
    }


# --- Figura 3.4 -------------------------------------------------------------


def fig3_04() -> tuple[list[str], Json]:
    sources = ["calibration/calibration_v0_metrics.json"]
    model = _load(sources[0])["modelos"]["M4_robertuito_s1_ppi"]
    temp = model["temperature"]["dev_fuera_de_particion"]

    def bins(rows: list[Json]) -> list[Json]:
        return [
            {
                "bin": r["bin"],
                "n": r["n"],
                "peso": _r(r["peso"]),
                "confianza": _r(r["confianza"]),
                "acierto": _r(r["acierto"]),
            }
            for r in rows
        ]

    return sources, {
        "series": [
            {
                "serie": "Sin calibrar",
                "ece": _r(model["sin_calibrar"]["ece"]),
                "intervalos": bins(model["sin_calibrar"]["fiabilidad"]),
            },
            {
                "serie": "Con temperatura",
                "temperatura": _r(model["temperature"]["temperatura"]),
                "ece": _r(temp["ece"]),
                "intervalos": bins(temp["fiabilidad"]),
            },
        ]
    }


# --- Figura 3.5 -------------------------------------------------------------


def fig3_05() -> tuple[list[str], Json]:
    sources = ["calibration/selective_v0_metrics.json"]
    data = _load(sources[0])
    model = data["modelos"]["M4_robertuito_s1_ppi"]
    weekly = data["volumen"]["textos_unicos_por_semana"]
    rows = []
    for target, row in model["por_cobertura"].items():
        directed = model["dirigido"]["por_cobertura"][target]
        ic = row.get("ic_riesgo")
        rows.append(
            {
                "objetivo": float(target),
                "cobertura": _r(row["cobertura"]),
                "riesgo": _r(row["riesgo"]),
                "riesgo_ic": [_r(v) for v in ic] if ic else None,
                "umbral": _r(row["umbral"]),
                "errores_a_revision": _r(row["errores_atrapados"]),
                "riesgo_dirigido": _r(directed["riesgo"]),
                "revisiones_semana": round((1 - float(target)) * weekly),
            }
        )
    rows.sort(key=lambda r: -r["objetivo"])
    return sources, {"filas": rows, "cobertura_elegida": 0.9}


# --- Figuras 3.6 y 3.7 -------------------------------------------------------


def _by_bank(block: Json, pick: Callable[[Json], Json]) -> list[Json]:
    rows = [
        {"ambito": PSEUDONYM[b], **pick(block["por_banco"][b])}
        for b in BANK_ORDER
    ]
    rows.append({"ambito": "Corpus", **pick(block["corpus"])})
    return rows


def fig3_06() -> tuple[list[str], Json]:
    sources = [
        "calibration/ppi_v0_gemini_metrics.json",
        "calibration/ppi_v0_m4_metrics.json",
    ]
    gemini = _load(sources[0])["objetivos"]
    roberta = _load(sources[1])["objetivos"]
    measures = []
    for key, label in (
        ("neg", "Texto NEG"),
        ("estrellas_difiere", "Estrellas distintas del texto"),
    ):
        rows = []
        for bank in [*BANK_ORDER, None]:
            g = gemini[key]["corpus" if bank is None else "por_banco"]
            m = roberta[key]["corpus" if bank is None else "por_banco"]
            if bank is not None:
                g, m = g[bank], m[bank]
            rows.append(
                {
                    "ambito": "Corpus" if bank is None else PSEUDONYM[bank],
                    "oro_solo": _r(m["solo_oro"]["ancho"]),
                    "ppi_gemini": _r(g["ppi"]["ancho"]),
                    "ppi_robertuito": _r(m["ppi"]["ancho"]),
                }
            )
        measures.append({"medida": label, "filas": rows})
    return sources, {"medidas": measures}


def fig3_07() -> tuple[list[str], Json]:
    sources = [
        "calibration/tnss_score_v0_metrics.json",
        "calibration/ppi_v0_m4_metrics.json",
    ]
    est = _load(sources[0])["estimaciones"]

    def pick_bank(scope: str | None) -> Json:
        def get(name: str) -> Json:
            block = est[name]
            if scope is None:
                return block["corpus"]
            return block["por_banco"][scope]

        return {
            "estrellas": _r(get("estrellas")["ppi"]["estimacion"], 3),
            "puntaje_texto": _r(get("score_clase")["ppi"]["estimacion"], 3),
            "gap_ppi": _interval(get("gap_clase")["ppi"]),
            "gap_oro": _interval(get("gap_clase")["solo_oro"]),
            "brecha_neta": _interval(get("brecha_neta")["ppi"]),
        }

    rows = [{"ambito": PSEUDONYM[b], **pick_bank(b)} for b in BANK_ORDER]
    rows.append({"ambito": "Corpus", **pick_bank(None)})
    return sources, {"filas": rows}


# --- Figura 3.8 -------------------------------------------------------------


def fig3_08() -> tuple[list[str], Json]:
    sources = ["eda/eligibility_v1_counts.json"]
    data = _load(sources[0])

    def row(tnss: Json, topics: Json) -> Json:
        reasons = tnss["por_motivo"]
        model = reasons["ELEGIBLE_MODEL"]["filas"]
        rule = reasons["ELEGIBLE_RULE_BASED"]["filas"]
        total = tnss["filas"]
        return {
            "filas": total,
            "modelo": _r(model / total),
            "lexico": _r(rule / total),
            "excluidas": _r((total - model - rule) / total),
            "familias_filas": topics["por_motivo"]["ELEGIBLE"]["filas"],
            "familias": _r(topics["por_motivo"]["ELEGIBLE"]["proporcion"]),
        }

    rows = [
        {
            "ambito": PSEUDONYM[b],
            **row(data["tnss_por_banco"][b], data["topicos_por_banco"][b]),
        }
        for b in BANK_ORDER
    ]
    rows.append({"ambito": "Corpus", **row(data["tnss"], data["topicos"])})
    return sources, {"filas": rows}


# --- Figura 3.9 -------------------------------------------------------------


def fig3_09() -> tuple[list[str], Json]:
    sources = [
        "eda/aspects_v2_1_metrics.json",
        "scale/model_monitor_v0_metrics.json",
        "incidents/backfill_aspects_v0_metrics.json",
    ]
    aspects = _load(sources[0])
    monitor = _load(sources[1])["familias_gemini_muestra_v21"]["por_familia"]
    history = _load(sources[2])["prevalencia_por_texto"]
    pop = aspects["poblacion_filas_neg"]
    by_code = {r["codigo"]: r for r in pop["por_codigo"]}
    validation = aspects["validacion_autor"]["muestra"]
    rows = []
    for code, label in FAMILIES.items():
        rows.append(
            {
                "familia": label,
                "codigo": code,
                "prevalencia": _r(by_code[code]["p"]),
                "prevalencia_ic": [_r(v) for v in by_code[code]["ic95"]],
                "prevalencia_historico": _r(history["familias"][code]),
                "kappa": _r(monitor[code]["kappa"], 3),
                "kappa_ic": [_r(v, 3) for v in monitor[code]["ic95"]],
            }
        )
    rows.sort(key=lambda r: -r["prevalencia"])
    flags = [
        {
            "familia": "Marca de actualización (u)",
            "codigo": "u",
            "prevalencia": _r(pop["actualizacion_u"]["p"]),
            "prevalencia_ic": [_r(v) for v in pop["actualizacion_u"]["ic95"]],
            "prevalencia_historico": _r(history["u"]),
            "kappa": _r(validation["kappa_u"], 3),
            "kappa_ic": None,
        },
        {
            "familia": "Marca de seguridad (s)",
            "codigo": "s",
            "prevalencia": _r(pop["seguridad_s"]["p"]),
            "prevalencia_ic": [_r(v) for v in pop["seguridad_s"]["ic95"]],
            "prevalencia_historico": _r(history["s"]),
            "kappa": _r(validation["kappa_s"], 3),
            "kappa_ic": None,
        },
    ]
    return sources, {
        "familias": rows,
        "marcas": flags,
        "kappa_referencia": 0.6,
    }


# --- Figura 3.10 ------------------------------------------------------------

EMBEDDINGS = {"minilm": "MiniLM", "robertuito": "RoBERTuito base"}


def fig3_10() -> tuple[list[str], Json]:
    sources = ["topics/topics_pilot_v0_metrics.json"]
    grid = _load(sources[0])["grid"]["results"]
    rows = [
        {
            "embeddings": EMBEDDINGS.get(r["emb"], r["emb"]),
            "min_cluster_size": r["min_cluster_size"],
            "min_samples": r["min_samples"],
            "topicos": r["topicos"],
            "ruido_semillas": [_r(v) for v in r["ruido_semillas"]],
            "ari": _r(r["ari_semillas"], 3),
        }
        for r in grid
    ]
    return sources, {"configuraciones": rows, "umbral_colapso_topicos": 10}


# --- Figura 3.11 ------------------------------------------------------------

BENCHMARKS = [
    ("Apple Silicon", "scale/benchmark_mac.json"),
    ("Cloud Run, 1 vCPU, 2 GiB", "scale/benchmark_cloudrun-1cpu-2gi.json"),
    ("Cloud Run, 2 vCPU, 4 GiB", "scale/benchmark_cloudrun-2cpu-4gi.json"),
]


def _variant(run: Json) -> str:
    precision = "int8" if run["int8"] else "fp32"
    order = "ordenado" if run["orden_por_longitud"] else "sin ordenar"
    return f"{precision} {order}"


def fig3_11() -> tuple[list[str], Json]:
    sources = [path for _, path in BENCHMARKS] + [
        "scale/aspects_cost_v0_metrics.json",
        "topics/topics_aspects_scale_v0_metrics.json",
        "incidents/backfill_aspects_v0_metrics.json",
    ]
    runs = []
    for env, path in BENCHMARKS:
        for r in _load(path)["corridas"]:
            runs.append(
                {
                    "entorno": env,
                    "hilos": r["hilos"],
                    "variante": _variant(r),
                    "por_segundo": _r(r["textos_por_segundo"], 1),
                    "rss_pico_mb": _r(r["rss_pico_mb"], 1),
                }
            )
    silver = _load("topics/topics_aspects_scale_v0_metrics.json")
    ppi = _load("scale/aspects_cost_v0_metrics.json")
    full = _load("incidents/backfill_aspects_v0_metrics.json")
    costs = [
        {
            "corrida": "Familias, negativas de la plata",
            "n": silver["textos"],
            "costo_usd": _r(silver["costo_usd_total"], 2),
        },
        {
            "corrida": "Familias, negativas de la muestra de PPI",
            "n": ppi["textos_neg"],
            "costo_usd": _r(ppi["costo_usd"], 2),
        },
        {
            "corrida": "Familias, histórico completo",
            "n": full["textos"],
            "costo_usd": _r(full["costo_usd"], 2),
        },
    ]
    for c in costs:
        c["por_mil_usd"] = _r(c["costo_usd"] / c["n"] * 1000, 3)
    return sources, {"benchmarks": runs, "costos": costs}


# --- Figura 3.12 ------------------------------------------------------------


def fig3_12() -> tuple[list[str], Json]:
    sources = ["incidents/signal_v0_metrics.json"]
    comp = _load(sources[0])["comparacion"]
    series = []
    for budget, windows in comp.items():
        points = [
            {
                "ventana": w,
                "dias": None if w == "mes" else int(w),
                "recall": _r(v["recall"], 3),
                "detectados": v["detectados"],
            }
            for w, v in windows.items()
        ]
        series.append({"presupuesto": float(budget), "puntos": points})
    return sources, {"series": series, "incidentes": 101}


FIGURES: dict[str, Callable[[], tuple[list[str], Json]]] = {
    "fig3_01_estrellas_vs_oro": fig3_01,
    "fig3_02_escalera": fig3_02,
    "fig3_03_confusion": fig3_03,
    "fig3_04_confiabilidad": fig3_04,
    "fig3_05_cobertura_riesgo": fig3_05,
    "fig3_06_ancho_ppi": fig3_06,
    "fig3_07_gap_banco": fig3_07,
    "fig3_08_elegibilidad_banco": fig3_08,
    "fig3_09_familias": fig3_09,
    "fig3_10_topicos_semillas": fig3_10,
    "fig3_11_costos": fig3_11,
    "fig3_12_ventanas": fig3_12,
}


def render(fig_id: str) -> str:
    sources, data = FIGURES[fig_id]()
    payload = {
        "figura": fig_id,
        "fuentes": [f"docs/analytics/{s}" for s in sources],
        "datos": data,
    }
    return json.dumps(payload, ensure_ascii=False, indent=1) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="no escribe; falla si algún archivo no está al día",
    )
    args = parser.parse_args(argv)
    stale: list[str] = []
    for fig_id in FIGURES:
        path = OUT / f"{fig_id}.json"
        text = render(fig_id)
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(path.relative_to(ROOT).as_posix())
        else:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if stale:
        print("Datos de figuras desactualizados:", *stale, sep="\n  ")
        print("Corre: uv run python tools/build_thesis_figures.py")
        return 1
    if not args.check:
        print(f"{len(FIGURES)} figuras escritas en {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
