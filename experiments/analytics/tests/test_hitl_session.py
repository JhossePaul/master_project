"""Pruebas del etiquetado en Streamlit sobre la cola HITL (con memoria)."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from voc_common import (
    DisplayMode,
    Guideline,
    HitlEvent,
    HitlItem,
    HitlReason,
    HitlStatus,
    HitlTask,
    ReviewFlag,
    ReviewOutcome,
)
from voc_common.bq_schema import bq_schema
from voc_common.text_utils import actor_hash, text_key

from voc_analytics.annotation.hitl_session import (
    LocalCache,
    build_review,
    claim,
    current_guideline,
    load_config,
    proposal,
    release,
    renew,
    skip_event,
    upload,
)
from voc_analytics.annotation.hitl_store import (
    MemoryHitlStore,
    insert_statement,
)

NOW = datetime(2026, 11, 28, 12, tzinfo=UTC)
SALT = "test-only-salt-1234567890"
ME = actor_hash("autor@example.com", SALT)
OTHER = actor_hash("otra@example.com", SALT)
GUIDE = Guideline(
    guideline_version="v2.2",
    task=HitlTask.SENTIMENT,
    content_uri="docs/analytics/labeling/annotation_guideline.md",
    valid_from=NOW - timedelta(days=30),
    published_by_hash=OTHER,
)
PREDICTED = {"label": "NEG", "p_neg": 0.7, "p_neu": 0.2, "p_pos": 0.1}


def _text(n: int) -> str:
    return f"Texto sintético número {n}"


def _item(n: int, reason: HitlReason, priority: float) -> HitlItem:
    key = text_key(_text(n))[:16]
    if reason is HitlReason.MONITOR_SAMPLE:
        item_id = f"monitor_sample:2026Q3:r{n}:{key}:robertuito_v1"
    else:
        item_id = f"sentiment:lote:r{n}:{key}:robertuito_v1"
    return HitlItem(
        item_id=item_id,
        id_resena=f"r{n}",
        bank_id="banco",
        task=HitlTask.SENTIMENT,
        reason=reason,
        display_mode=(
            DisplayMode.BLIND
            if reason is HitlReason.MONITOR_SAMPLE
            else DisplayMode.ASSISTED
        ),
        model_version="robertuito_v1",
        risk_policy_version="policy_v1",
        predicted=PREDICTED,
        priority=priority,
        created_at=NOW - timedelta(days=3),
    )


@pytest.fixture
def store() -> MemoryHitlStore:
    items = [_item(n, HitlReason.LOW_CONFIDENCE, 0.1 * n) for n in range(1, 4)]
    items += [_item(n, HitlReason.MONITOR_SAMPLE, 1.0) for n in range(4, 7)]
    texts = {("banco", i.id_resena): _text(int(i.id_resena[1:])) for i in items}
    return MemoryHitlStore(items, texts, [GUIDE])


def test_claim_takes_monitor_sample_first_in_one_write(store):
    cases = claim(store, ME, NOW, size=4)
    reasons = [c.entry.item.reason for c in cases]
    assert reasons[:3] == [HitlReason.MONITOR_SAMPLE] * 3
    assert reasons[3] is HitlReason.LOW_CONFIDENCE
    # Una escritura de eventos, una relectura y una consulta de textos.
    assert store.calls == [
        "entries",
        "add_events",
        "entries_for",
        "texts",
        "add_events",
    ]
    assert {e.status for e in store.events} == {HitlStatus.IN_REVIEW}
    assert all(e.actor_hash == ME for e in store.events)


def test_monitor_sample_never_shows_prediction(store):
    cases = claim(store, ME, NOW, size=6)
    for case in cases:
        if case.entry.item.reason is HitlReason.MONITOR_SAMPLE:
            assert case.blind and case.proposal is None
        else:
            assert case.proposal == PREDICTED


def test_proposal_hidden_for_blind_low_confidence():
    item = _item(1, HitlReason.LOW_CONFIDENCE, 0.5).model_copy(
        update={"display_mode": DisplayMode.BLIND}
    )
    store = MemoryHitlStore([item])
    entry = store.entries(HitlTask.SENTIMENT, NOW)[0]
    assert proposal(entry) is None


def test_claim_skips_cases_locked_by_others_or_skipped(store):
    first, second = store.items[3], store.items[4]
    store.add_events(
        [
            HitlEvent(
                event_id="lock",
                item_id=first.item_id,
                status=HitlStatus.IN_REVIEW,
                actor_hash=OTHER,
                at=NOW - timedelta(minutes=5),
            ),
            HitlEvent(
                event_id="skip",
                item_id=second.item_id,
                status=HitlStatus.SKIPPED,
                actor_hash=ME,
                at=NOW - timedelta(days=1),
            ),
        ]
    )
    taken = {c.item_id for c in claim(store, ME, NOW, size=10)}
    assert first.item_id not in taken
    assert second.item_id not in taken
    assert len(taken) == 4


def test_expired_lock_of_another_reviewer_is_available(store):
    item = store.items[3]
    store.add_events(
        [
            HitlEvent(
                event_id="old",
                item_id=item.item_id,
                status=HitlStatus.IN_REVIEW,
                actor_hash=OTHER,
                at=NOW - timedelta(minutes=20),
            )
        ]
    )
    taken = {c.item_id for c in claim(store, ME, NOW, size=10)}
    assert item.item_id in taken


def test_claim_expires_cases_whose_text_changed(store):
    store._texts[("banco", "r4")] = "otro texto"
    cases = claim(store, ME, NOW, size=10)
    assert "r4" not in {c.entry.item.id_resena for c in cases}
    expired = [e for e in store.events if e.status is HitlStatus.EXPIRED]
    assert [e.item_id for e in expired] == [store.items[3].item_id]


def test_claim_respects_exclude(store):
    excluded = store.items[3].item_id
    cases = claim(store, ME, NOW, size=10, exclude={excluded})
    assert excluded not in {c.item_id for c in cases}


def _answer(store, cache, label="POS", flags=(), size=1):
    cases = claim(store, ME, NOW, size=size)
    for case in cases:
        case.shown_at = NOW + timedelta(seconds=5)
        review = build_review(
            case, ME, "v2.2", label, flags, NOW + timedelta(seconds=25)
        )
        cache.add_review(review)
    return cases


def test_review_row_follows_the_contract(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    (case,) = _answer(store, cache, label="POS", flags=[ReviewFlag.DUDA])
    (review,), _ = cache.load()
    assert review.item_id == case.item_id
    assert review.predicted_label == "NEG"
    assert review.validated_label == "POS"
    assert review.outcome is ReviewOutcome.CORRECTED
    assert review.display_mode is DisplayMode.BLIND
    assert review.review_round == 1
    assert review.reviewer_hash == ME
    assert review.guideline_version == "v2.2"
    assert review.model_version == "robertuito_v1"
    assert review.flags == [ReviewFlag.DUDA]
    assert review.seconds_spent == 20  # noqa: PLR2004
    assert review.comment is None


def test_no_evaluable_has_no_label(store):
    (case,) = claim(store, ME, NOW, size=1)
    review = build_review(case, ME, "v2.2", None, [], NOW)
    assert review.validated_label is None
    assert ReviewFlag.NO_EVALUABLE in review.flags
    assert review.outcome is ReviewOutcome.CORRECTED


def test_confirmed_when_label_matches(store):
    (case,) = claim(store, ME, NOW, size=1)
    review = build_review(case, ME, "v2.2", "NEG", [], NOW)
    assert review.outcome is ReviewOutcome.CONFIRMED


def test_cache_has_no_review_text(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    cases = _answer(store, cache, size=3)
    content = cache.path.read_text(encoding="utf-8")
    for case in cases:
        assert case.text not in content
    assert "texto_sanitizado" not in content


def test_upload_writes_reviews_and_submitted_events(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    cases = _answer(store, cache, size=3)
    result = upload(store, cache, ME, NOW + timedelta(minutes=1))
    assert (result.reviews, result.rejected) == (3, 0)
    assert not cache.path.exists()
    assert {r.item_id for r in store.reviews} == {c.item_id for c in cases}
    submitted = [e for e in store.events if e.status is HitlStatus.SUBMITTED]
    assert {e.event_id for e in submitted} == {
        f"{r.review_id}:submitted" for r in store.reviews
    }
    # Ya no están en la cola.
    open_ids = {e.item.item_id for e in store.entries(HitlTask.SENTIMENT, NOW)}
    assert not open_ids & {c.item_id for c in cases}


def test_upload_is_idempotent(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    _answer(store, cache, size=2)
    saved = cache.path.read_text(encoding="utf-8")
    upload(store, cache, ME, NOW)
    cache.path.write_text(saved, encoding="utf-8")  # reintento
    result = upload(store, cache, ME, NOW)
    assert (result.reviews, result.retried) == (0, 2)
    assert len(store.reviews) == 2  # noqa: PLR2004
    submitted = [e for e in store.events if e.status is HitlStatus.SUBMITTED]
    assert len(submitted) == 2  # noqa: PLR2004


def test_upload_sets_aside_cases_taken_by_someone_else(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    (case,) = _answer(store, cache)
    store.add_events(
        [
            HitlEvent(
                event_id="steal",
                item_id=case.item_id,
                status=HitlStatus.IN_REVIEW,
                actor_hash=OTHER,
                at=NOW + timedelta(minutes=20),
            )
        ]
    )
    result = upload(store, cache, ME, NOW + timedelta(minutes=21))
    assert (result.reviews, result.rejected) == (0, 1)
    assert store.reviews == []
    assert result.aside is not None and result.aside.exists()


def test_upload_writes_skips(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    (case,) = claim(store, ME, NOW, size=1)
    cache.add_skip(skip_event(case, ME, NOW + timedelta(seconds=3)))
    result = upload(store, cache, ME, NOW + timedelta(seconds=10))
    assert result.skips == 1
    later = NOW + timedelta(minutes=1)
    taken = {c.item_id for c in claim(store, ME, later, size=10)}
    assert case.item_id not in taken


def test_release_returns_unanswered_cases(store):
    cases = claim(store, ME, NOW, size=2)
    assert release(store, ME, cases, NOW + timedelta(minutes=1)) == 2  # noqa: PLR2004
    entries = store.entries_for([c.item_id for c in cases], NOW)
    assert {e.status for e in entries.values()} == {HitlStatus.QUEUED}


def test_renew_only_touches_old_claims(store):
    cases = claim(store, ME, NOW, size=2)
    cases[1].claimed_at = NOW + timedelta(minutes=10)
    before = len(store.events)
    renew(store, ME, cases, NOW + timedelta(minutes=13))
    assert len(store.events) == before + 1
    assert cases[0].claimed_at == NOW + timedelta(minutes=13)


def test_monitor_progress_counts_uploaded_round_one(store, tmp_path):
    cache = LocalCache(tmp_path / "c.jsonl")
    _answer(store, cache, size=2)
    upload(store, cache, ME, NOW)
    progress = store.monitor_progress(NOW)
    assert (progress.quarter, progress.done, progress.target) == (
        "2026Q3",
        2,
        3,
    )


def test_current_guideline_skips_future_versions():
    future = GUIDE.model_copy(
        update={"guideline_version": "v3", "valid_from": NOW + timedelta(1)}
    )
    assert current_guideline([future, GUIDE], NOW).guideline_version == "v2.2"
    with pytest.raises(LookupError):
        current_guideline([future], NOW)


def test_load_config(tmp_path: Path):
    env = {"HITL_REVIEWER_EMAIL": "Autor@Example.com ", "USER_HASH_SALT": SALT}
    config = load_config(tmp_path, tmp_path, env, lambda _: "proyecto")
    assert config.actor == ME  # misma regla que la API
    assert config.dataset == "bbva_voc_tds"
    assert config.cache_path == tmp_path / "bbva_voc_tds.jsonl"
    assert SALT not in repr(config)
    with pytest.raises(ValueError, match="USER_HASH_SALT"):
        load_config(tmp_path, tmp_path, {"HITL_REVIEWER_EMAIL": "a"})
    with pytest.raises(ValueError, match="16"):
        load_config(
            tmp_path,
            tmp_path,
            {"HITL_REVIEWER_EMAIL": "a", "USER_HASH_SALT": "corta"},
        )


def test_insert_statement_is_idempotent_by_key():
    from voc_common import HitlReview

    columns = bq_schema(HitlReview)
    sql = insert_statement("`p.d.hitl_reviews`", columns, "review_id", 2)
    assert sql.count("WHERE NOT EXISTS") == 2  # noqa: PLR2004
    assert "@review_id__1" in sql
    with pytest.raises(ValueError, match="clave"):
        insert_statement("`p.d.t`", columns, "no_existe", 1)
