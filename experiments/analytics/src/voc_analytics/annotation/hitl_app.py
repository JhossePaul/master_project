"""Pantalla de Streamlit para etiquetar sentimiento sobre la cola HITL.

Uso (desde experiments/analytics; ver la guía `hitl_streamlit.md`):
    uv run streamlit run src/voc_analytics/annotation/app.py -- --hitl

Atajos: 1 NEG, 2 NEU, 3 POS, 0 no evaluable, F falla, D duda, N nombre propio,
S saltar, Z corregir la anterior, U subir.

La pantalla no espera a BigQuery entre casos: toma casos por adelantado en
segundo plano y guarda cada respuesta en una caché local sin texto; la subida
es con el botón o al terminar la sesión.
"""

import functools
import hashlib
import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Concatenate, ParamSpec, TypeVar

import streamlit as st
from voc_common import HitlTask, ReviewFlag

from voc_analytics.annotation.hitl_session import (
    Case,
    HitlConfig,
    LocalCache,
    UploadResult,
    build_review,
    claim,
    current_guideline,
    load_config,
    release,
    renew,
    skip_event,
    upload,
    utcnow,
)
from voc_analytics.annotation.hitl_store import (
    BigQueryHitlStore,
    HitlStore,
    MonitorProgress,
)
from voc_analytics.paths import LABELS, ROOT

CACHE_DIR = LABELS / "hitl_cache"
LABEL_BUTTONS = (("NEG", "1"), ("NEU", "2"), ("POS", "3"))
FLAG_BUTTONS = (
    (ReviewFlag.MENCIONA_FALLA, "Menciona falla", "F"),
    (ReviewFlag.DUDA, "Duda", "D"),
    (ReviewFlag.NOMBRE_PERSONA, "Nombre propio", "N"),
)

_P = ParamSpec("_P")
_R = TypeVar("_R")


def _serialized(
    method: Callable[Concatenate["Controller", _P], _R],
) -> Callable[Concatenate["Controller", _P], _R]:
    """Una acción a la vez por sesión.

    Si llega una tecla mientras se espera a BigQuery, Streamlit arranca otra
    ejecución del script antes de que termine la anterior; sin el candado, las
    dos tomarían el caso actual a la vez y una lo pisaría.
    """

    @functools.wraps(method)
    def wrapper(self: "Controller", *args: _P.args, **kwargs: _P.kwargs) -> _R:
        with self.lock:
            return method(self, *args, **kwargs)

    return wrapper


@dataclass
class Controller:
    """Estado de la sesión de Streamlit (uno por pestaña del navegador)."""

    config: HitlConfig
    store: HitlStore
    cache: LocalCache
    guideline_version: str
    guideline_uri: str
    known_reviews: int
    buffer: list[Case] = field(default_factory=list)
    current: Case | None = None
    last: tuple[Case, str] | None = None  # caso y ``review_id`` de la anterior
    flags: set[ReviewFlag] = field(default_factory=set)
    pool: ThreadPoolExecutor = field(
        default_factory=lambda: ThreadPoolExecutor(max_workers=1)
    )
    pending: Future[list[Case]] | None = None
    error: str | None = None
    exhausted: bool = False
    answered: int = 0
    progress: MonitorProgress | None = None
    message: str | None = None
    lock: threading.RLock = field(default_factory=threading.RLock)

    @property
    def actor(self) -> str:
        return self.config.actor

    # -- toma por adelantado ------------------------------------------------

    def _taken(self) -> set[str]:
        ids = {c.item_id for c in self.buffer} | self.cache.item_ids()
        if self.current is not None:
            ids.add(self.current.item_id)
        return ids

    def _claim(self, waiting: list[Case], exclude: set[str]) -> list[Case]:
        now = utcnow()
        renew(self.store, self.actor, waiting, now)
        return claim(
            self.store, self.actor, now, self.config.batch_size, exclude
        )

    def _merge(self, wait: bool) -> None:
        if self.pending is None or (not wait and not self.pending.done()):
            return
        future, self.pending = self.pending, None
        try:
            cases = future.result()
        except Exception as exc:  # noqa: BLE001  # se muestra en pantalla
            self.error = f"No se pudieron tomar casos: {exc}"
            return
        self.error = None
        self.exhausted = not cases
        known = self._taken()
        self.buffer.extend(c for c in cases if c.item_id not in known)

    @_serialized
    def refill(self) -> None:
        """Pide más casos en segundo plano cuando quedan pocos."""
        self._merge(wait=False)
        low = max(1, self.config.batch_size // 2)
        if (
            self.pending is None
            and not self.exhausted
            and len(self.buffer) < low
        ):
            self.pending = self.pool.submit(
                self._claim, list(self.buffer), self._taken()
            )

    @_serialized
    def next_case(self) -> Case | None:
        if self.current is not None:
            return self.current
        if not self.buffer:
            self.refill()
            self._merge(wait=True)
        if not self.buffer:
            return None
        self.current = self.buffer.pop(0)
        self.current.shown_at = utcnow()
        self.flags = set()
        self.refill()
        return self.current

    # -- respuestas ---------------------------------------------------------

    @_serialized
    def answer(self, item_id: str, label: str | None) -> None:
        """Guarda la respuesta si ``item_id`` es el caso en pantalla."""
        case = self.current
        if case is None or case.item_id != item_id:
            return
        flags = set(self.flags)
        if label is None:
            flags.add(ReviewFlag.NO_EVALUABLE)
        review = build_review(
            case, self.actor, self.guideline_version, label, flags, utcnow()
        )
        self.cache.add_review(review)
        self.last = (case, review.review_id)
        self.answered += 1
        self.current = None

    @_serialized
    def skip(self, item_id: str) -> None:
        case = self.current
        if case is None or case.item_id != item_id:
            return
        self.cache.add_skip(skip_event(case, self.actor, utcnow()))
        self.last = None
        self.current = None

    @_serialized
    def undo(self) -> None:
        """Quita la respuesta anterior de la caché y vuelve a mostrarla."""
        if self.last is None:
            return
        case, review_id = self.last
        reviews, skips = self.cache.load()
        if not any(r.review_id == review_id for r in reviews):
            self.message = "La anterior ya se subió; no se puede corregir aquí"
            self.last = None
            return
        self.cache.replace(
            [r for r in reviews if r.review_id != review_id], skips
        )
        if self.current is not None:
            self.buffer.insert(0, self.current)
        case.shown_at = utcnow()
        self.current = case
        self.flags = set()
        self.answered -= 1
        self.last = None

    @_serialized
    def upload(self) -> UploadResult:
        result = upload(self.store, self.cache, self.actor, utcnow())
        self.last = None
        self.progress = self.store.monitor_progress(utcnow())
        return result

    @_serialized
    def finish(self) -> tuple[UploadResult, int]:
        """Sube la caché y devuelve a la cola los casos sin contestar."""
        self._merge(wait=True)
        result = self.upload()
        unanswered = list(self.buffer)
        if self.current is not None:
            unanswered.append(self.current)
        released = release(self.store, self.actor, unanswered, utcnow())
        self.buffer, self.current, self.exhausted = [], None, True
        return result, released


def _bigquery_store(config: HitlConfig) -> BigQueryHitlStore:
    from google.cloud import bigquery

    client = bigquery.Client(project=config.project)
    return BigQueryHitlStore(
        client, config.project, config.dataset, config.max_bytes_billed
    )


def _start() -> Controller:
    config = load_config(ROOT, CACHE_DIR)
    store = _bigquery_store(config)
    now = utcnow()
    guideline = current_guideline(store.guidelines(HitlTask.SENTIMENT), now)
    controller = Controller(
        config=config,
        store=store,
        cache=LocalCache(config.cache_path),
        guideline_version=guideline.guideline_version,
        guideline_uri=guideline.content_uri,
        known_reviews=store.reviews_by(config.actor),
    )
    if len(controller.cache):
        # Respuestas de una sesión anterior que no se subieron.
        result = controller.upload()
        controller.message = _describe(result, "de la sesión anterior")
    else:
        controller.progress = store.monitor_progress(now)
    controller.refill()
    return controller


def _describe(result: UploadResult, where: str = "") -> str:
    text = (
        f"Subidas {result.reviews} revisiones y {result.skips} saltos {where}"
    ).strip()
    if result.retried:
        text += f"; {result.retried} ya estaban"
    if result.rejected:
        text += (
            f". {result.rejected} no subieron porque el caso cambió "
            f"(quedan en {result.aside})"
        )
    return text


def _sidebar(c: Controller) -> None:
    with st.sidebar:
        st.caption(f"Dataset `{c.config.project}.{c.config.dataset}`")
        st.caption(
            f"Revisor `{c.actor[:12]}…` · {c.known_reviews} revisiones previas"
        )
        if c.known_reviews == 0 and c.config.dataset == "bbva_voc_tds":
            st.warning(
                "Tu hash no tiene revisiones en el portal: revisa "
                "HITL_REVIEWER_EMAIL y USER_HASH_SALT."
            )
        if c.progress and c.progress.quarter:
            st.metric(
                f"Muestra trimestral a ciegas ({c.progress.quarter})",
                f"{c.progress.done} / {c.progress.target}",
                help="Revisiones de ronda 1 ya subidas a BigQuery.",
            )
            st.caption(
                "No cuenta los casos de baja confianza. "
                "El modo del caso aparece arriba de la reseña."
            )
        st.metric("Contestadas en esta sesión", c.answered)
        st.metric("Por subir (caché local)", len(c.cache))
        st.caption(f"Casos tomados por adelantado: {len(c.buffer)}")
        if st.button("Subir ahora", shortcut="U", type="primary"):
            with st.spinner("Subiendo a BigQuery…"):
                c.message = _describe(c.upload())
            st.rerun()
        if st.button("Terminar sesión"):
            with st.spinner("Subiendo y devolviendo casos a la cola…"):
                result, released = c.finish()
            c.message = (
                _describe(result) + f". {released} casos volvieron a la cola."
            )
            st.rerun()
        with st.expander(f"Guía {c.guideline_version}"):
            path = (ROOT / c.guideline_uri).resolve()
            if path.is_relative_to(ROOT) and path.is_file():
                st.markdown(path.read_text(encoding="utf-8"))
            else:
                st.write(f"No se encontró `{c.guideline_uri}`")


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br>")
    )


def _proposal_caption(proposal: dict[str, Any]) -> str:
    probs = " · ".join(
        f"{key.removeprefix('p_').upper()} {float(proposal[key]):.2f}"
        for key in ("p_neg", "p_neu", "p_pos")
        if proposal.get(key) is not None
    )
    return f"Propuesta del modelo: **{proposal['label']}** ({probs})"


def _case(c: Controller, case: Case) -> None:
    mode = "a ciegas" if case.blind else "asistido"
    st.caption(f"Modo **{mode}** · ronda {case.review_round}")
    st.markdown(
        "<div style='font-size:1.25rem;line-height:1.5;padding:1rem;"
        "border-radius:0.5rem;border:1px solid rgba(128,128,128,0.4)'>"
        f"{_escape(case.text)}</div>",
        unsafe_allow_html=True,
    )
    proposal = case.proposal  # nunca en la muestra a ciegas
    if proposal is not None:
        st.caption(_proposal_caption(proposal))
    st.write("")
    # Cada botón lleva la clave del caso: una tecla pulsada mientras se
    # cargaba el siguiente caso no se aplica a uno que no se ha visto.
    ref = hashlib.sha256(case.item_id.encode()).hexdigest()[:16]
    columns = st.columns(4)
    for column, (label, key) in zip(columns, LABEL_BUTTONS, strict=False):
        if column.button(
            label,
            key=f"{label}-{ref}",
            shortcut=key,
            use_container_width=True,
            type="primary"
            if proposal and proposal["label"] == label
            else "secondary",
        ):
            c.answer(case.item_id, label)
            st.rerun()
    if columns[3].button(
        "No evaluable",
        key=f"na-{ref}",
        shortcut="0",
        use_container_width=True,
    ):
        c.answer(case.item_id, None)
        st.rerun()
    marks = st.columns(3)
    for column, (flag, text, key) in zip(marks, FLAG_BUTTONS, strict=True):
        on = flag in c.flags
        if column.button(
            f"{'☑' if on else '☐'} {text}",
            key=f"{flag.value}-{ref}",
            shortcut=key,
            use_container_width=True,
        ):
            c.flags.symmetric_difference_update({flag})
            st.rerun()
    left, right = st.columns(2)
    if left.button(
        "← Corregir la anterior",
        key=f"undo-{ref}",
        shortcut="Z",
        disabled=c.last is None,
    ):
        c.undo()
        st.rerun()
    if right.button("Saltar", key=f"skip-{ref}", shortcut="S"):
        c.skip(case.item_id)
        st.rerun()


def main() -> None:
    st.set_page_config(page_title="Revisión HITL", layout="centered")
    state = st.session_state
    if "hitl" not in state:
        try:
            with st.spinner("Conectando con BigQuery y tomando casos…"):
                state.hitl = _start()
        except (ValueError, LookupError) as exc:
            st.error(str(exc))
            st.stop()
    c: Controller = state.hitl
    if c.message:
        st.info(c.message)
        c.message = None
    if c.error:
        st.error(c.error)
    with st.spinner("Tomando casos…"):
        case = c.next_case()
    _sidebar(c)
    if case is None:
        st.success(
            "No quedan casos disponibles. Sube lo pendiente con «Subir ahora»."
        )
        if st.button("Buscar de nuevo"):
            c.exhausted = False
            c.refill()
            st.rerun()
        return
    _case(c, case)
