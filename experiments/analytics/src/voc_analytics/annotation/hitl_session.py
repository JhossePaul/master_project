"""Sesión de etiquetado sobre la cola HITL: tomar, contestar y subir.

Sigue las reglas de la API del portal (bloqueo de 15 minutos, tomar un caso
escribiendo el evento y releyéndolo, idempotencia por ``review_id``, guía
vigente), con un flujo pensado para que la pantalla no espere a BigQuery:

1. **Tomar por adelantado.** Se toma un lote de casos en una sola escritura
   de eventos ``in_review`` y se relee para quedarse con los que de verdad son
   del revisor. Sus textos se traen en una consulta y viven solo en memoria.
2. **Contestar en local.** Cada respuesta se agrega al instante a una caché
   en disco (``data/``, fuera de git) con la fila de ``hitl_reviews`` ya
   validada. La caché no lleva texto de reseñas ni comentarios.
3. **Subir.** Con el botón, o al terminar la sesión, se escriben todas las
   respuestas en dos sentencias (revisiones y eventos ``submitted``). Una
   respuesta solo sube si el caso sigue en revisión por el mismo revisor, como
   en el portal; si no, queda aparte para revisarla a mano.

La muestra a ciegas nunca trae la predicción a la pantalla y ningún caso trae
la explicación.
"""

import json
import os
import uuid
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from voc_common import (
    DisplayMode,
    Guideline,
    HitlEvent,
    HitlReview,
    HitlStatus,
    HitlTask,
    ReviewFlag,
    ReviewOutcome,
)
from voc_common.hitl_v3 import BLIND_REASONS
from voc_common.text_utils import actor_hash, text_key

from voc_analytics.annotation.hitl_store import HitlStore, QueueEntry, is_closed

LOCK = timedelta(minutes=15)
# Antes de que venza el bloqueo, se renueva el de los casos sin contestar.
RENEW_AFTER = timedelta(minutes=12)
MIN_SALT_LENGTH = 16
LABELS = ("NEG", "NEU", "POS")
PROPOSAL_KEYS = ("label", "p_neg", "p_neu", "p_pos")


# -- Reglas de la cola (las mismas de la API) --------------------------------


def predicted_label(entry: QueueEntry) -> str | None:
    label = (entry.item.predicted or {}).get("label")
    return label if label in LABELS else None


def proposal(entry: QueueEntry) -> dict[str, Any] | None:
    """La predicción que se muestra: solo en casos asistidos fuera del oro."""
    item = entry.item
    if (
        item.task is not HitlTask.SENTIMENT
        or item.display_mode is not DisplayMode.ASSISTED
        or item.reason in BLIND_REASONS
    ):
        return None
    predicted = item.predicted or {}
    return {key: predicted.get(key) for key in PROPOSAL_KEYS}


def text_matches(item_id: str, text: str) -> bool:
    """El ``item_id`` de sentimiento lleva el inicio del ``text_key``.

    Si el texto del TDS cambió desde que se creó el caso, el caso expira.
    """
    parts = item_id.split(":")
    return len(parts) >= 2 and text_key(text).startswith(parts[-2])  # noqa: PLR2004


def is_available(entry: QueueEntry, actor: str, now: datetime) -> bool:
    if is_closed(entry) or actor in entry.reviewers:
        return False
    if actor in entry.skipped_by or predicted_label(entry) is None:
        return False
    locked = (
        entry.status is HitlStatus.IN_REVIEW
        and entry.status_at is not None
        and now - entry.status_at < LOCK
    )
    return not locked or entry.actor_hash == actor


def holds(entry: QueueEntry | None, actor: str) -> bool:
    """El caso sigue en revisión por ``actor`` (la regla del portal)."""
    return (
        entry is not None
        and entry.status is HitlStatus.IN_REVIEW
        and entry.actor_hash == actor
    )


def current_guideline(
    guidelines: Sequence[Guideline], now: datetime
) -> Guideline:
    for guideline in guidelines:  # la más reciente primero
        if guideline.valid_from <= now:
            return guideline
    raise LookupError("No hay guía vigente para la tarea")


def _event(
    item_id: str,
    status: HitlStatus,
    actor: str | None,
    at: datetime,
    event_id: str | None = None,
) -> HitlEvent:
    return HitlEvent(
        event_id=event_id or str(uuid.uuid4()),
        item_id=item_id,
        status=status,
        actor_hash=actor,
        at=at,
    )


# -- Casos tomados -----------------------------------------------------------


@dataclass
class Case:
    """Un caso tomado. El texto vive solo aquí, en memoria."""

    entry: QueueEntry
    text: str
    claimed_at: datetime
    review_round: int
    shown_at: datetime | None = None

    @property
    def item_id(self) -> str:
        return self.entry.item.item_id

    @property
    def blind(self) -> bool:
        return proposal(self.entry) is None

    @property
    def proposal(self) -> dict[str, Any] | None:
        return proposal(self.entry)


def claim(
    store: HitlStore,
    actor: str,
    now: datetime,
    size: int,
    exclude: Collection[str] = (),
) -> list[Case]:
    """Toma hasta ``size`` casos de sentimiento en el orden del portal.

    Una escritura de eventos ``in_review``, una relectura y una consulta de
    textos, sin importar el tamaño del lote.
    """
    candidates = sorted(
        (
            e
            for e in store.entries(HitlTask.SENTIMENT, now)
            if e.item.item_id not in exclude and is_available(e, actor, now)
        ),
        key=lambda e: (-e.item.priority, e.item.created_at, e.item.item_id),
    )[:size]
    if not candidates:
        return []
    store.add_events(
        [
            _event(e.item.item_id, HitlStatus.IN_REVIEW, actor, now)
            for e in candidates
        ]
    )
    fresh = store.entries_for([e.item.item_id for e in candidates], now)
    mine = [
        entry
        for e in candidates
        if holds(entry := fresh.get(e.item.item_id), actor)
        and entry is not None
    ]
    closing: list[HitlEvent] = []
    kept: list[QueueEntry] = []
    for entry in mine:
        if entry.reviewers:
            # La lista iba atrasada: ya lo habían revisado. Se cierra de nuevo
            # para que el bloqueo vencido no lo devuelva a la cola.
            closing.append(
                _event(entry.item.item_id, HitlStatus.SUBMITTED, None, now)
            )
        else:
            kept.append(entry)
    texts = store.texts([(e.item.bank_id, e.item.id_resena) for e in kept])
    cases = []
    for entry in kept:
        text = texts.get((entry.item.bank_id, entry.item.id_resena))
        if text is None or not text_matches(entry.item.item_id, text):
            closing.append(
                _event(entry.item.item_id, HitlStatus.EXPIRED, None, now)
            )
            continue
        cases.append(
            Case(
                entry=entry,
                text=text,
                claimed_at=now,
                review_round=min(len(entry.reviewers) + 1, 2),
            )
        )
    store.add_events(closing)
    return cases


def skip_event(case: Case, actor: str, at: datetime) -> HitlEvent:
    """El salto del revisor; se guarda en la caché y sube con lo demás."""
    return _event(case.item_id, HitlStatus.SKIPPED, actor, at)


def renew(
    store: HitlStore, actor: str, cases: Sequence[Case], now: datetime
) -> None:
    """Renueva el bloqueo de los casos tomados hace más de 12 minutos."""
    due = [c for c in cases if now - c.claimed_at >= RENEW_AFTER]
    store.add_events(
        [_event(c.item_id, HitlStatus.IN_REVIEW, actor, now) for c in due]
    )
    for case in due:
        case.claimed_at = now


def release(
    store: HitlStore, actor: str, cases: Sequence[Case], now: datetime
) -> int:
    """Devuelve a la cola los casos tomados y sin contestar que siguen suyos."""
    if not cases:
        return 0
    fresh = store.entries_for([c.item_id for c in cases], now)
    return store.add_events(
        [
            _event(c.item_id, HitlStatus.QUEUED, None, now)
            for c in cases
            if holds(fresh.get(c.item_id), actor)
        ]
    )


def build_review(  # noqa: PLR0913
    case: Case,
    actor: str,
    guideline_version: str,
    label: str | None,
    flags: Collection[ReviewFlag],
    submitted_at: datetime,
) -> HitlReview:
    """La fila de ``hitl_reviews``; ``label=None`` es "no evaluable".

    ``opened_at`` es cuando el caso apareció en pantalla: con los casos
    tomados por adelantado, el evento ``in_review`` es anterior a la lectura.
    """
    entry = case.entry
    predicted = predicted_label(entry)
    if predicted is None:
        raise ValueError("El caso no trae predicción")
    marks = [f for f in ReviewFlag if f in set(flags)]
    if label is None and ReviewFlag.NO_EVALUABLE not in marks:
        marks.append(ReviewFlag.NO_EVALUABLE)
    if label is not None and ReviewFlag.NO_EVALUABLE in marks:
        raise ValueError("Una revisión con etiqueta no es no evaluable")
    opened = case.shown_at or case.claimed_at
    opened = min(opened, submitted_at)
    item = entry.item
    return HitlReview(
        review_id=str(uuid.uuid4()),
        item_id=item.item_id,
        id_resena=item.id_resena,
        task=HitlTask.SENTIMENT,
        predicted_label=predicted,
        validated_label=label,
        outcome=(
            ReviewOutcome.CONFIRMED
            if label == predicted
            else ReviewOutcome.CORRECTED
        ),
        display_mode=item.display_mode,
        review_round=case.review_round,  # type: ignore[arg-type]
        flags=marks,
        guideline_version=guideline_version,
        model_version=item.model_version,
        risk_policy_version=item.risk_policy_version,
        reviewer_hash=actor,
        opened_at=opened,
        submitted_at=submitted_at,
        seconds_spent=max(0, int((submitted_at - opened).total_seconds())),
        comment=None,
    )


# -- Caché local (sin texto) -------------------------------------------------


class LocalCache:
    """Respuestas pendientes de subir, una por línea (JSON).

    Cada línea es una revisión o un salto con el esquema de ``voc-common``;
    nunca lleva el texto de la reseña. Vive en ``data/``, fuera de git.
    """

    def __init__(self, path: Path) -> None:
        self.path = path

    def _append(self, record: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def add_review(self, review: HitlReview) -> None:
        self._append({"review": review.model_dump(mode="json")})

    def add_skip(self, event: HitlEvent) -> None:
        self._append({"skip": event.model_dump(mode="json")})

    def load(self) -> tuple[list[HitlReview], list[HitlEvent]]:
        if not self.path.exists():
            return [], []
        reviews: list[HitlReview] = []
        skips: list[HitlEvent] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if "review" in record:
                reviews.append(HitlReview.model_validate(record["review"]))
            else:
                skips.append(HitlEvent.model_validate(record["skip"]))
        return reviews, skips

    def item_ids(self) -> set[str]:
        reviews, skips = self.load()
        return {r.item_id for r in reviews} | {s.item_id for s in skips}

    def __len__(self) -> int:
        reviews, skips = self.load()
        return len(reviews) + len(skips)

    def replace(
        self, reviews: Sequence[HitlReview], skips: Sequence[HitlEvent]
    ) -> None:
        """Deja en la caché solo lo que no se subió."""
        if not reviews and not skips:
            self.path.unlink(missing_ok=True)
            return
        tmp = self.path.with_suffix(".tmp")
        lines = [
            json.dumps({"review": r.model_dump(mode="json")}) for r in reviews
        ] + [json.dumps({"skip": s.model_dump(mode="json")}) for s in skips]
        tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def set_aside(
        self, reviews: Sequence[HitlReview], skips: Sequence[HitlEvent]
    ) -> Path | None:
        """Guarda aparte lo que ya no se puede subir (el caso cambió)."""
        if not reviews and not skips:
            return None
        aside = self.path.with_name(self.path.stem + ".rechazadas.jsonl")
        with aside.open("a", encoding="utf-8") as handle:
            for r in reviews:
                handle.write(json.dumps({"review": r.model_dump(mode="json")}))
                handle.write("\n")
            for s in skips:
                handle.write(json.dumps({"skip": s.model_dump(mode="json")}))
                handle.write("\n")
        return aside


@dataclass(frozen=True)
class UploadResult:
    reviews: int  # revisiones nuevas en ``hitl_reviews``
    skips: int
    retried: int  # ya estaban (un reintento): no se duplican
    rejected: int  # el caso ya no era del revisor; quedan aparte
    aside: Path | None = None


def upload(
    store: HitlStore, cache: LocalCache, actor: str, now: datetime
) -> UploadResult:
    """Sube la caché en dos sentencias y la vacía.

    Si BigQuery falla, la caché queda intacta y se puede reintentar: las
    claves (``review_id`` y ``<review_id>:submitted``) evitan duplicados.
    """
    reviews, skips = cache.load()
    if not reviews and not skips:
        return UploadResult(0, 0, 0, 0)
    known = store.existing_reviews([r.review_id for r in reviews])
    fresh = store.entries_for(
        [r.item_id for r in reviews] + [s.item_id for s in skips], now
    )
    new = [
        r
        for r in reviews
        if r.review_id not in known and holds(fresh.get(r.item_id), actor)
    ]
    retried = [r for r in reviews if r.review_id in known]
    rejected = [
        r
        for r in reviews
        if r.review_id not in known and not holds(fresh.get(r.item_id), actor)
    ]
    skips_ok = [s for s in skips if holds(fresh.get(s.item_id), actor)]
    skips_bad = [s for s in skips if not holds(fresh.get(s.item_id), actor)]
    added = store.add_reviews(new)
    # Id fijo: el reintento de una subida a medias no duplica el evento.
    events = [
        _event(
            r.item_id,
            HitlStatus.SUBMITTED,
            actor,
            r.submitted_at,
            event_id=f"{r.review_id}:submitted",
        )
        for r in [*new, *retried]
    ] + skips_ok
    store.add_events(events)
    aside = cache.set_aside(rejected, skips_bad)
    cache.replace([], [])
    return UploadResult(
        reviews=added,
        skips=len(skips_ok),
        retried=len(retried),
        rejected=len(rejected) + len(skips_bad),
        aside=aside,
    )


# -- Configuración -----------------------------------------------------------


@dataclass(frozen=True)
class HitlConfig:
    project: str
    dataset: str
    reviewer_email: str = field(repr=False)
    salt: str = field(repr=False)
    max_bytes_billed: int
    cache_path: Path
    batch_size: int

    @property
    def actor(self) -> str:
        return actor_hash(self.reviewer_email, self.salt)


def _pulumi_project(root: Path) -> str:
    stack = root / "infra" / "Pulumi.dev.yaml"
    if not stack.exists():
        return ""
    for line in stack.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("gcp:project:"):
            return line.split(":", 2)[2].strip().strip("\"'")
    return ""


def load_config(
    root: Path,
    cache_dir: Path,
    env: dict[str, str] | None = None,
    pulumi_project: Callable[[Path], str] = _pulumi_project,
) -> HitlConfig:
    """La configuración del modo HITL desde variables de entorno."""
    env = dict(os.environ if env is None else env)
    email = env.get("HITL_REVIEWER_EMAIL", "").strip()
    salt = env.get("USER_HASH_SALT", "")
    missing = [
        name
        for name, value in (
            ("HITL_REVIEWER_EMAIL", email),
            ("USER_HASH_SALT", salt),
        )
        if not value
    ]
    if missing:
        raise ValueError("Faltan variables de entorno: " + ", ".join(missing))
    if len(salt.strip()) < MIN_SALT_LENGTH:
        raise ValueError("USER_HASH_SALT requiere al menos 16 caracteres")
    project = env.get("HITL_PROJECT") or pulumi_project(root)
    if not project:
        raise ValueError("Falta HITL_PROJECT (no se encontró en Pulumi)")
    dataset = env.get("HITL_DATASET", "bbva_voc_tds")
    return HitlConfig(
        project=project,
        dataset=dataset,
        reviewer_email=email,
        salt=salt,
        max_bytes_billed=int(env.get("HITL_MAX_BYTES", "2000000000")),
        cache_path=cache_dir / f"{dataset}.jsonl",
        batch_size=int(env.get("HITL_BATCH", "20")),
    )


def utcnow() -> datetime:
    return datetime.now(UTC)
