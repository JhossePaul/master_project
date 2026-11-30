"""Pruebas del controlador de la pantalla (sin servidor de Streamlit)."""

from voc_common import HitlReason, HitlStatus

from tests.test_hitl_session import SALT
from voc_analytics.annotation.hitl_app import Controller
from voc_analytics.annotation.hitl_session import HitlConfig, LocalCache


def _controller(store, tmp_path, batch=2):
    config = HitlConfig(
        project="p",
        dataset="d",
        reviewer_email="autor@example.com",
        salt=SALT,
        max_bytes_billed=1,
        cache_path=tmp_path / "d.jsonl",
        batch_size=batch,
    )
    return Controller(
        config=config,
        store=store,
        cache=LocalCache(config.cache_path),
        guideline_version="v2.2",
        guideline_uri="x.md",
        known_reviews=0,
    )


def test_answers_flow_without_waiting_and_upload(store, tmp_path):
    c = _controller(store, tmp_path)
    seen = []
    while (case := c.next_case()) is not None:
        seen.append(case.entry.item.reason)
        c.answer(case.item_id, "NEU")
    assert seen[:3] == [HitlReason.MONITOR_SAMPLE] * 3
    assert len(seen) == 6  # noqa: PLR2004
    assert store.reviews == []  # nada sube hasta pedirlo
    result = c.upload()
    assert result.reviews == 6  # noqa: PLR2004
    assert c.progress is not None and c.progress.done == 3  # noqa: PLR2004


def test_undo_puts_the_case_back(store, tmp_path):
    c = _controller(store, tmp_path)
    first = c.next_case()
    c.answer(first.item_id, "POS")
    second = c.next_case()
    c.undo()
    assert c.current is first
    assert len(c.cache) == 0
    assert c.buffer[0] is second


def test_finish_releases_unanswered(store, tmp_path):
    c = _controller(store, tmp_path, batch=4)
    case = c.next_case()
    c.answer(case.item_id, "NEG")
    c.next_case()
    result, released = c.finish()
    assert result.reviews == 1
    assert released >= 1
    statuses = {e.status for e in store.events}
    assert HitlStatus.QUEUED in statuses


def test_answer_for_another_case_is_ignored(store, tmp_path):
    c = _controller(store, tmp_path)
    shown = c.next_case()
    c.answer("otro-caso", "POS")
    assert c.current is shown
    assert len(c.cache) == 0
    c.skip("otro-caso")
    assert c.current is shown


def test_concurrent_reruns_show_the_same_case(store, tmp_path):
    """Dos ejecuciones del script a la vez no pierden ni pisan casos."""
    import threading
    import time

    slow_entries = store.entries

    def slow(*args):
        time.sleep(0.2)
        return slow_entries(*args)

    store.entries = slow
    c = _controller(store, tmp_path, batch=3)
    shown = []
    runs = [
        threading.Thread(target=lambda: shown.append(c.next_case()))
        for _ in range(2)
    ]
    for run in runs:
        run.start()
    for run in runs:
        run.join()
    assert shown[0] is shown[1]
    assert shown[0].entry.item.reason is HitlReason.MONITOR_SAMPLE
