"""Lecturas y escrituras de la cola HITL de BigQuery para la app de Streamlit.

Es la misma lógica que la API del portal (``services/api-backend``, sección
``hitl``), con dos diferencias pensadas para que la app sea fluida:

* las lecturas y escrituras van por lotes (una sentencia para varios casos);
* las filas se validan con los contratos de ``voc-common`` antes de escribir,
  así que tienen el mismo esquema que las del portal.

Las tablas son de solo inserción: el estado de un caso es su último evento en
``hitl_events`` y se lee en la vista ``hitl_queue``.
"""

# ruff: noqa: S608
# Los nombres de tablas salen de ``_table`` (lista cerrada); los valores
# viajan siempre como parámetros.

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Protocol

from pydantic import BaseModel
from voc_common import (
    DisplayMode,
    Guideline,
    HitlEvent,
    HitlItem,
    HitlReason,
    HitlReview,
    HitlStatus,
    HitlTask,
)
from voc_common.bq_schema import bq_schema

SKIP_DAYS = 7
QUEUE_LIMIT = 500
# Un trimestre de muestra de monitoreo cabe en esta ventana de creación.
MONITOR_WINDOW_DAYS = 200
# Filas por sentencia ``INSERT``: cada una lleva un parámetro por columna.
INSERT_CHUNK = 100
TABLES = frozenset(
    {
        "hitl_items",
        "hitl_events",
        "hitl_reviews",
        "hitl_queue",
        "guidelines",
        "sanitized_reviews_tds",
    }
)
WRITABLE = {"hitl_events": HitlEvent, "hitl_reviews": HitlReview}


@dataclass(frozen=True)
class QueueEntry:
    """Un caso con su último estado."""

    item: HitlItem
    status: HitlStatus | None  # ``None``: aún sin eventos
    actor_hash: str | None
    status_at: datetime | None
    skipped_by: frozenset[str]  # quienes lo saltaron en los últimos 7 días
    reviewers: tuple[str, ...]  # ``reviewer_hash`` por ronda


@dataclass(frozen=True)
class MonitorProgress:
    quarter: str | None
    target: int
    done: int


class HitlStore(Protocol):
    def entries(self, task: HitlTask, now: datetime) -> list[QueueEntry]:
        """Casos abiertos de la tarea, por prioridad (sin cerrados)."""

    def entries_for(
        self, item_ids: Sequence[str], now: datetime
    ) -> dict[str, QueueEntry]:
        """El estado actual de esos casos, en una sola consulta."""

    def texts(
        self, pairs: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], str]:
        """``texto_sanitizado`` del TDS por (banco, id de reseña)."""

    def guidelines(self, task: HitlTask) -> list[Guideline]:
        """La más reciente primero."""

    def add_events(self, events: Sequence[HitlEvent]) -> int: ...

    def add_reviews(self, reviews: Sequence[HitlReview]) -> int: ...

    def existing_reviews(self, review_ids: Sequence[str]) -> set[str]: ...

    def reviews_by(self, reviewer_hash: str) -> int:
        """Cuántas revisiones hay con ese hash (para comprobar la sal)."""

    def monitor_progress(self, now: datetime) -> MonitorProgress: ...


def is_closed(entry: QueueEntry) -> bool:
    """Expirado, o ya revisado (dos veces en la doble revisión)."""
    if entry.status is HitlStatus.EXPIRED:
        return True
    if entry.item.reason is HitlReason.AGREEMENT_SAMPLE:
        return len(entry.reviewers) >= 2  # noqa: PLR2004
    return entry.status is HitlStatus.SUBMITTED


def _quarter(item_id: str) -> str:
    parts = item_id.split(":")
    return parts[1] if len(parts) > 1 else ""


# -- BigQuery ----------------------------------------------------------------


def _param_value(kind: str, mode: str, value: Any) -> Any:
    """Valor de un campo en JSON, listo para ser parámetro de BigQuery."""
    if value is None:
        return None
    if mode == "REPEATED":
        return [_param_value(kind, "NULLABLE", item) for item in value]
    if kind == "JSON":
        return json.dumps(value, ensure_ascii=False)
    if kind == "TIMESTAMP":
        return datetime.fromisoformat(value)
    if kind == "DATE":
        return date.fromisoformat(value)
    return value


def _expression(name: str, kind: str, mode: str, suffix: str) -> str:
    ref = f"@{name}{suffix}"
    if kind != "JSON":
        return ref
    if mode == "REPEATED":
        return f"ARRAY(SELECT PARSE_JSON(v) FROM UNNEST({ref}) AS v)"
    return f"PARSE_JSON({ref})"


def insert_statement(
    target: str,
    columns: Sequence[tuple[str, str, str]],
    key: str,
    rows: int,
) -> str:
    """``INSERT … SELECT … WHERE NOT EXISTS``, como el escritor de la API.

    La clave (``event_id`` o ``review_id``) hace idempotente el reintento:
    una fila que ya está no se vuelve a insertar.
    """
    if key not in {name for name, _, _ in columns}:
        raise ValueError("la clave debe ser una columna de la tabla")
    names = ", ".join(f"`{name}`" for name, _, _ in columns)
    selects = []
    for i in range(rows):
        suffix = f"__{i}"
        values = ", ".join(
            _expression(name, kind, mode, suffix)
            for name, kind, mode in columns
        )
        selects.append(
            f"SELECT {values} FROM (SELECT 1) "  # nosec B608
            f"WHERE NOT EXISTS (SELECT 1 FROM {target} "
            f"WHERE `{key}` = @{key}{suffix})"
        )
    return f"INSERT INTO {target} ({names}) " + " UNION ALL ".join(selects)  # nosec B608


class BigQueryHitlStore:
    """Cola HITL de un dataset: el real (``bbva_voc_tds``) o uno de prueba."""

    def __init__(
        self,
        client: Any,
        project: str,
        dataset: str,
        max_bytes_billed: int,
    ) -> None:
        self._client = client
        self._project = project
        self._dataset = dataset
        self._max_bytes = max_bytes_billed

    def _table(self, name: str) -> str:
        if name not in TABLES:
            raise ValueError(f"tabla fuera de la lista: {name}")
        return f"`{self._project}.{self._dataset}.{name}`"

    def _config(self, params: Sequence[Any]) -> Any:
        from google.cloud import bigquery

        return bigquery.QueryJobConfig(
            query_parameters=list(params),
            maximum_bytes_billed=self._max_bytes,
        )

    def _rows(self, sql: str, params: Sequence[Any]) -> list[dict[str, Any]]:
        job = self._client.query(sql, job_config=self._config(params))
        return [dict(row.items()) for row in job.result()]

    @staticmethod
    def _scalar(name: str, kind: str, value: Any) -> Any:
        from google.cloud import bigquery

        return bigquery.ScalarQueryParameter(name, kind, value)

    @staticmethod
    def _array(name: str, kind: str, values: Sequence[Any]) -> Any:
        from google.cloud import bigquery

        return bigquery.ArrayQueryParameter(name, kind, list(values))

    def _entries_sql(self, where: str) -> str:
        # ``WHERE TRUE``: las tablas de eventos y revisiones exigen filtro de
        # partición, y el de los casos cerrados no es una fecha.
        return (
            "WITH skips AS ("  # nosec B608
            "SELECT item_id, ARRAY_AGG(DISTINCT actor_hash IGNORE NULLS) "
            "AS skipped_by "
            f"FROM {self._table('hitl_events')} "
            "WHERE TRUE AND status = 'skipped' "
            "AND `at` >= TIMESTAMP_SUB(@now, INTERVAL @skip_days DAY) "
            "GROUP BY item_id), "
            "revs AS (SELECT item_id, "
            "ARRAY_AGG(reviewer_hash ORDER BY review_round) AS reviewers "
            f"FROM {self._table('hitl_reviews')} "
            "WHERE TRUE GROUP BY item_id) "
            "SELECT q.item_id, q.id_resena, q.bank_id, q.task, q.reason, "
            "q.boost_id, q.display_mode, q.model_version, "
            "q.risk_policy_version, TO_JSON_STRING(q.predicted) AS predicted, "
            "q.priority, q.created_at, q.status, q.actor_hash, q.status_at, "
            "COALESCE(s.skipped_by, []) AS skipped_by, "
            "COALESCE(r.reviewers, []) AS reviewers "
            f"FROM {self._table('hitl_queue')} AS q "
            "LEFT JOIN skips AS s USING (item_id) "
            "LEFT JOIN revs AS r USING (item_id) "
            f"WHERE {where}"
        )

    def _now_params(self, now: datetime) -> list[Any]:
        return [
            self._scalar("now", "TIMESTAMP", now),
            self._scalar("skip_days", "INT64", SKIP_DAYS),
        ]

    def entries(self, task: HitlTask, now: datetime) -> list[QueueEntry]:
        sql = (
            self._entries_sql(
                "q.task = @task AND COALESCE(q.status, 'queued') != 'expired' "
                "AND (COALESCE(q.status, 'queued') != 'submitted' "
                "OR q.reason = 'agreement_sample') "
                "AND NOT (q.reason = 'agreement_sample' "
                "AND ARRAY_LENGTH(r.reviewers) >= 2)"
            )
            + f" ORDER BY q.priority DESC, q.created_at LIMIT {QUEUE_LIMIT}"
        )
        params = [
            *self._now_params(now),
            self._scalar("task", "STRING", task.value),
        ]
        return [_entry(row) for row in self._rows(sql, params)]

    def entries_for(
        self, item_ids: Sequence[str], now: datetime
    ) -> dict[str, QueueEntry]:
        if not item_ids:
            return {}
        sql = self._entries_sql("q.item_id IN UNNEST(@ids)")
        params = [
            *self._now_params(now),
            self._array("ids", "STRING", sorted(set(item_ids))),
        ]
        found = [_entry(row) for row in self._rows(sql, params)]
        return {e.item.item_id: e for e in found}

    def texts(
        self, pairs: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], str]:
        if not pairs:
            return {}
        # Banco e id filtran por separado para aprovechar la agrupación; la
        # pareja exacta se escoge después.
        sql = (
            "SELECT bank_id, id_resena, texto_sanitizado FROM "  # nosec B608
            f"{self._table('sanitized_reviews_tds')} "
            "WHERE bank_id IN UNNEST(@banks) AND id_resena IN UNNEST(@ids)"
        )
        params = [
            self._array("banks", "STRING", sorted({b for b, _ in pairs})),
            self._array("ids", "STRING", sorted({i for _, i in pairs})),
        ]
        wanted = set(pairs)
        found = {
            (str(r["bank_id"]), str(r["id_resena"])): str(r["texto_sanitizado"])
            for r in self._rows(sql, params)
        }
        return {pair: text for pair, text in found.items() if pair in wanted}

    def guidelines(self, task: HitlTask) -> list[Guideline]:
        sql = (
            "SELECT guideline_version, task, content_uri, valid_from, "  # nosec B608
            f"published_by_hash FROM {self._table('guidelines')} "
            "WHERE task = @task ORDER BY valid_from DESC"
        )
        rows = self._rows(sql, [self._scalar("task", "STRING", task.value)])
        return [Guideline.model_validate(row) for row in rows]

    def _insert(self, table: str, rows: Sequence[BaseModel], key: str) -> int:
        model = WRITABLE[table]
        if any(not isinstance(row, model) for row in rows):
            raise TypeError(f"la fila no es de la tabla {table!r}")
        columns = bq_schema(model)
        added = 0
        for start in range(0, len(rows), INSERT_CHUNK):
            chunk = rows[start : start + INSERT_CHUNK]
            params = []
            for n, row in enumerate(chunk):
                data = row.model_dump(mode="json")
                for name, kind, mode in columns:
                    value = _param_value(kind, mode, data[name])
                    kind_ = "STRING" if kind == "JSON" else kind
                    params.append(
                        self._array(f"{name}__{n}", kind_, value or [])
                        if mode == "REPEATED"
                        else self._scalar(f"{name}__{n}", kind_, value)
                    )
            sql = insert_statement(self._table(table), columns, key, len(chunk))
            job = self._client.query(sql, job_config=self._config(params))
            job.result()
            added += int(job.num_dml_affected_rows or 0)
        return added

    def add_events(self, events: Sequence[HitlEvent]) -> int:
        return self._insert("hitl_events", events, "event_id") if events else 0

    def add_reviews(self, reviews: Sequence[HitlReview]) -> int:
        if not reviews:
            return 0
        return self._insert("hitl_reviews", reviews, "review_id")

    def existing_reviews(self, review_ids: Sequence[str]) -> set[str]:
        if not review_ids:
            return set()
        sql = (
            "SELECT review_id FROM "  # nosec B608
            f"{self._table('hitl_reviews')} "
            "WHERE TRUE AND review_id IN UNNEST(@ids)"
        )
        rows = self._rows(sql, [self._array("ids", "STRING", review_ids)])
        return {str(r["review_id"]) for r in rows}

    def reviews_by(self, reviewer_hash: str) -> int:
        sql = (
            "SELECT COUNT(*) AS n FROM "  # nosec B608
            f"{self._table('hitl_reviews')} "
            "WHERE TRUE AND reviewer_hash = @actor"
        )
        rows = self._rows(sql, [self._scalar("actor", "STRING", reviewer_hash)])
        return int(rows[0]["n"]) if rows else 0

    def monitor_progress(self, now: datetime) -> MonitorProgress:
        """Avance de la muestra de monitoreo más reciente (ronda 1)."""
        sql = (
            "WITH s AS (SELECT item_id, SPLIT(item_id, ':')[SAFE_OFFSET(1)] "  # nosec B608
            f"AS quarter FROM {self._table('hitl_items')} "
            "WHERE task = 'sentiment' AND reason = 'monitor_sample' "
            "AND created_at >= @since), "
            "last AS (SELECT MAX(quarter) AS quarter FROM s), "
            "done AS (SELECT DISTINCT item_id FROM "
            f"{self._table('hitl_reviews')} "
            "WHERE task = 'sentiment' AND review_round = 1 "
            "AND submitted_at >= @since) "
            "SELECT ANY_VALUE(last.quarter) AS quarter, COUNT(*) AS target, "
            "COUNTIF(d.item_id IS NOT NULL) AS done "
            "FROM s JOIN last USING (quarter) "
            "LEFT JOIN done AS d USING (item_id)"
        )
        since = now - timedelta(days=MONITOR_WINDOW_DAYS)
        rows = self._rows(sql, [self._scalar("since", "TIMESTAMP", since)])
        row = rows[0] if rows else {}
        return MonitorProgress(
            quarter=row.get("quarter"),
            target=int(row.get("target") or 0),
            done=int(row.get("done") or 0),
        )


def _entry(row: Mapping[str, Any]) -> QueueEntry:
    predicted = row.get("predicted")
    item = HitlItem(
        item_id=row["item_id"],
        id_resena=row["id_resena"],
        bank_id=row["bank_id"],
        task=HitlTask(row["task"]),
        reason=HitlReason(row["reason"]),
        boost_id=row.get("boost_id"),
        display_mode=DisplayMode(row["display_mode"]),
        model_version=row.get("model_version"),
        risk_policy_version=row.get("risk_policy_version"),
        predicted=json.loads(predicted) if predicted else None,
        priority=row["priority"],
        created_at=row["created_at"],
    )
    status = row.get("status")
    return QueueEntry(
        item=item,
        status=HitlStatus(status) if status else None,
        actor_hash=row.get("actor_hash"),
        status_at=row.get("status_at"),
        skipped_by=frozenset(row.get("skipped_by") or ()),
        reviewers=tuple(row.get("reviewers") or ()),
    )


# -- Memoria (pruebas) -------------------------------------------------------


class MemoryHitlStore:
    """Doble de pruebas con la misma semántica que BigQuery."""

    def __init__(
        self,
        items: Sequence[HitlItem] = (),
        texts: Mapping[tuple[str, str], str] | None = None,
        guidelines: Sequence[Guideline] = (),
    ) -> None:
        self.items = list(items)
        self._texts = dict(texts or {})
        self._guidelines = list(guidelines)
        self.events: list[HitlEvent] = []
        self.reviews: list[HitlReview] = []
        self.calls: list[str] = []

    def _entry(self, item: HitlItem, now: datetime) -> QueueEntry:
        events = sorted(
            (e for e in self.events if e.item_id == item.item_id),
            key=lambda e: e.at,
        )
        last = events[-1] if events else None
        since = now - timedelta(days=SKIP_DAYS)
        reviews = sorted(
            (r for r in self.reviews if r.item_id == item.item_id),
            key=lambda r: r.review_round,
        )
        return QueueEntry(
            item=item,
            status=last.status if last else None,
            actor_hash=last.actor_hash if last else None,
            status_at=last.at if last else None,
            skipped_by=frozenset(
                e.actor_hash
                for e in events
                if e.status is HitlStatus.SKIPPED
                and e.at >= since
                and e.actor_hash
            ),
            reviewers=tuple(r.reviewer_hash for r in reviews),
        )

    def entries(self, task: HitlTask, now: datetime) -> list[QueueEntry]:
        self.calls.append("entries")
        found = [
            e
            for e in (self._entry(i, now) for i in self.items if i.task is task)
            if not is_closed(e)
        ]
        found.sort(key=lambda e: (-e.item.priority, e.item.created_at))
        return found[:QUEUE_LIMIT]

    def entries_for(
        self, item_ids: Sequence[str], now: datetime
    ) -> dict[str, QueueEntry]:
        self.calls.append("entries_for")
        wanted = set(item_ids)
        return {
            i.item_id: self._entry(i, now)
            for i in self.items
            if i.item_id in wanted
        }

    def texts(
        self, pairs: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], str]:
        self.calls.append("texts")
        return {p: self._texts[p] for p in pairs if p in self._texts}

    def guidelines(self, task: HitlTask) -> list[Guideline]:
        return sorted(
            (g for g in self._guidelines if g.task is task),
            key=lambda g: g.valid_from,
            reverse=True,
        )

    def add_events(self, events: Sequence[HitlEvent]) -> int:
        self.calls.append("add_events")
        known = {e.event_id for e in self.events}
        new = [e for e in events if e.event_id not in known]
        self.events.extend(new)
        return len(new)

    def add_reviews(self, reviews: Sequence[HitlReview]) -> int:
        self.calls.append("add_reviews")
        known = {r.review_id for r in self.reviews}
        new = [r for r in reviews if r.review_id not in known]
        self.reviews.extend(new)
        return len(new)

    def existing_reviews(self, review_ids: Sequence[str]) -> set[str]:
        return {r.review_id for r in self.reviews} & set(review_ids)

    def reviews_by(self, reviewer_hash: str) -> int:
        return sum(r.reviewer_hash == reviewer_hash for r in self.reviews)

    def monitor_progress(self, now: datetime) -> MonitorProgress:
        samples = [
            i
            for i in self.items
            if i.task is HitlTask.SENTIMENT
            and i.reason is HitlReason.MONITOR_SAMPLE
        ]
        quarter = max((_quarter(i.item_id) for i in samples), default=None)
        latest = [i for i in samples if _quarter(i.item_id) == quarter]
        done = {r.item_id for r in self.reviews if r.review_round == 1}
        return MonitorProgress(
            quarter=quarter,
            target=len(latest),
            done=sum(i.item_id in done for i in latest),
        )
