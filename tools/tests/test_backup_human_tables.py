"""Pruebas del respaldo de tablas humanas (clientes falsos, sin GCP)."""

import json
import sys
import types
from datetime import UTC, datetime
from typing import Any

import pytest

from tools import backup_human_tables as bk

PROJECT = "proyecto-prueba"
BUCKET = f"voc-archive-{PROJECT}"
NOW = datetime(2026, 11, 30, 10, 15, 0, tzinfo=UTC)
FOLDER = "bigquery/human/20261130T101500Z"
SNAPSHOT = 1_700_000_000_000

PLAIN = [{"name": "a", "type": "STRING", "mode": "NULLABLE"}]
NESTED_JSON = [
    {
        "name": "r",
        "type": "RECORD",
        "mode": "REPEATED",
        "fields": [{"name": "j", "type": "JSON", "mode": "NULLABLE"}],
    }
]


class FakeBq:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.infos: dict[str, bk.TableInfo] = {
            t: bk.TableInfo(num_rows=3, schema=PLAIN) for t in bk.TABLES
        }
        self.source: dict[str, bk.Stats] = {}
        self.loaded: dict[str, bk.Stats] = {}
        self.fail_load: str | None = None
        self.exists = False
        self.deleted: list[str] = []

    def table_info(self, dataset: str, table: str) -> bk.TableInfo:
        self.calls.append(("info", dataset, table))
        return self.infos[table]

    def dataset_location(self, dataset: str) -> str:
        self.calls.append(("location", dataset))
        return "us-central1"

    def server_time_ms(self, lag_seconds: int) -> int:
        self.calls.append(("time", lag_seconds))
        return SNAPSHOT

    def stats(self, dataset, table, snapshot_ms, predicate) -> bk.Stats:
        self.calls.append(("stats", dataset, table, snapshot_ms, predicate))
        if snapshot_ms is None:
            return self.loaded.get(table, self.source_for(table))
        return self.source_for(table)

    def source_for(self, table: str) -> bk.Stats:
        return self.source.get(table, bk.Stats(3, "123"))

    def extract(self, dataset, table, snapshot_ms, uri, fmt) -> None:
        self.calls.append(("extract", table, snapshot_ms, uri, fmt))

    def create_temp_dataset(self, name: str, location: str) -> None:
        self.calls.append(("create", name, location))
        if self.exists:
            raise RuntimeError("ya existe")

    def load(self, temp_dataset, table, uri, fmt, schema) -> None:
        self.calls.append(("load", temp_dataset, table, uri, fmt))
        if self.fail_load == table:
            raise RuntimeError("carga fallida")

    def delete_temp_dataset(self, name: str) -> None:
        self.calls.append(("delete", name))
        self.deleted.append(name)

    def names(self, kind: str) -> list[tuple[Any, ...]]:
        return [c for c in self.calls if c[0] == kind]


class FakeGcs:
    def __init__(
        self,
        retention: int | None = 31_536_000,
        pap: str | None = "enforced",
        existing: list[str] | None = None,
    ) -> None:
        self.state = bk.BucketState(retention, pap)
        self.existing = existing or []
        self.uploads: list[tuple[str, str, bytes]] = []
        self.no_objects: set[str] = set()

    def bucket_state(self, bucket: str) -> bk.BucketState:
        return self.state

    def list_names(self, bucket, prefix, limit) -> list[str]:
        found = [n for n in self.existing if n.startswith(prefix)]
        if not found and limit is None:
            table = prefix.rstrip("/").split("/")[-1]
            if table in self.no_objects:
                return []
            return [f"{prefix}000000000000.avro"]
        return found[:limit] if limit else found

    def upload_new(self, bucket: str, name: str, data: bytes) -> None:
        self.uploads.append((bucket, name, data))


def run(bq, gcs, apply=True, out=None) -> int:
    lines: list[str] = [] if out is None else out
    return bk.backup(
        project=PROJECT,
        dataset="bbva_voc_tds",
        bucket=BUCKET,
        apply=apply,
        bq=bq,  # type: ignore[arg-type]
        gcs=gcs,  # type: ignore[arg-type]
        now=lambda: NOW,
        out=lines.append,
    )


def test_tables_exist_in_contract() -> None:
    schema = pytest.importorskip("voc_common.bq_schema")
    assert set(bk.TABLES) <= set(schema.ANALYTICS_V3_TABLES)


def test_plan_does_not_write() -> None:
    bq, gcs, lines = FakeBq(), FakeGcs(), []
    assert run(bq, gcs, apply=False, out=lines) == 0
    assert not gcs.uploads
    assert not bq.names("create") and not bq.names("extract")
    assert not bq.names("stats") and not bq.names("time")
    text = "\n".join(lines)
    assert f"gs://{BUCKET}/{FOLDER}/" in text
    assert "hitl_reviews: 3 filas, AVRO" in text


def test_format_choice_with_nested_json() -> None:
    assert bk.choose_format(PLAIN) == "AVRO"
    assert bk.choose_format(NESTED_JSON) == "NEWLINE_DELIMITED_JSON"
    assert bk.extension("AVRO") == "avro"
    assert bk.extension("NEWLINE_DELIMITED_JSON") == "json.gz"


def test_success_single_instant_and_manifest() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    bq.infos["gold_labels"] = bk.TableInfo(
        num_rows=3, schema=NESTED_JSON, partition={"type": "DAY"}
    )
    assert run(bq, gcs) == 0
    assert len(bq.names("time")) == 1
    assert {c[2] for c in bq.names("extract")} == {SNAPSHOT}
    stats_at = [c[3] for c in bq.names("stats") if c[3] is not None]
    assert set(stats_at) == {SNAPSHOT}
    uris = {c[1]: (c[3], c[4]) for c in bq.names("extract")}
    assert uris["gold_labels"] == (
        f"gs://{BUCKET}/{FOLDER}/gold_labels/*.json.gz",
        "NEWLINE_DELIMITED_JSON",
    )
    assert uris["hitl_reviews"][1] == "AVRO"
    assert len(gcs.uploads) == 1
    bucket, name, data = gcs.uploads[0]
    assert (bucket, name) == (BUCKET, f"{FOLDER}/manifest.json")
    manifest = json.loads(data)
    assert manifest["snapshot_ms"] == SNAPSHOT
    assert manifest["project"] == PROJECT
    assert manifest["dataset"] == "bbva_voc_tds"
    assert set(manifest["tables"]) == set(bk.TABLES)
    entry = manifest["tables"]["gold_labels"]
    assert entry["rows"] == 3 and entry["fingerprint"] == "123"
    assert entry["partition"] == {"type": "DAY"}
    assert set(entry) == {
        "rows",
        "fingerprint",
        "format",
        "uri",
        "schema",
        "partition",
        "clustering",
    }
    assert bq.deleted == [f"voc_backup_verify_{'20261130t101500z'}"]


@pytest.mark.parametrize(
    ("gcs", "fragment"),
    [
        (FakeGcs(retention=None), "retención"),
        (FakeGcs(retention=0), "retención"),
        (FakeGcs(pap="inherited"), "acceso público"),
        (FakeGcs(existing=[f"{FOLDER}/x"]), "no está vacía"),
    ],
)
def test_bucket_preconditions_block_everything(gcs, fragment) -> None:
    bq, lines = FakeBq(), []
    with pytest.raises(bk.BackupError, match="no se escribió nada"):
        run(bq, gcs, out=lines)
    assert fragment in "\n".join(lines)
    assert not bq.names("create") and not bq.names("extract")
    assert not gcs.uploads and not bq.deleted


def test_plan_reports_failed_preconditions() -> None:
    assert run(FakeBq(), FakeGcs(retention=None), apply=False) == 1


def test_empty_table_has_null_fingerprint() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    bq.source["risk_policy"] = bk.Stats(0, None)
    bq.loaded["risk_policy"] = bk.Stats(0, None)
    assert run(bq, gcs) == 0
    manifest = json.loads(gcs.uploads[0][2])
    assert manifest["tables"]["risk_policy"]["fingerprint"] is None
    assert manifest["tables"]["risk_policy"]["rows"] == 0


def test_empty_table_without_objects_is_counted_only() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    bq.source["risk_policy"] = bk.Stats(0, None)
    gcs.no_objects.add("risk_policy")
    assert run(bq, gcs) == 0
    assert not [c for c in bq.names("load") if c[2] == "risk_policy"]


def test_rows_without_objects_fail() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    gcs.no_objects.add("risk_policy")
    with pytest.raises(bk.BackupError, match="risk_policy.*no generó"):
        run(bq, gcs)
    assert not gcs.uploads


@pytest.mark.parametrize(
    ("loaded", "fragment"),
    [(bk.Stats(2, "123"), "filas distintas"), (bk.Stats(3, "999"), "huella")],
)
def test_difference_means_no_manifest(loaded, fragment) -> None:
    bq, gcs = FakeBq(), FakeGcs()
    bq.loaded["gold_labels"] = loaded
    with pytest.raises(bk.BackupError, match=fragment):
        run(bq, gcs)
    assert not gcs.uploads
    assert len(bq.deleted) == 1


def test_error_still_deletes_only_own_dataset() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    bq.fail_load = "hitl_events"
    with pytest.raises(bk.BackupError, match="hitl_events"):
        run(bq, gcs)
    assert not gcs.uploads
    assert bq.deleted == ["voc_backup_verify_20261130t101500z"]
    assert all(
        name != "bbva_voc_tds" and name.startswith(bk.TEMP_PREFIX)
        for name in bq.deleted
    )


def test_existing_temp_dataset_is_not_deleted() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    bq.exists = True
    with pytest.raises(bk.BackupError, match="sin manifiesto"):
        run(bq, gcs)
    assert not bq.deleted and not gcs.uploads
    assert not bq.names("extract")


def test_partition_filter_predicate() -> None:
    schema = [{"name": "d", "type": "DATE", "mode": "NULLABLE"}]
    info = bk.TableInfo(
        3, schema, {"type": "DAY"}, "d", require_partition_filter=True
    )
    assert bk.partition_predicate(info) == (
        "`d` IS NULL OR `d` >= DATE '0001-01-01'"
    )
    assert bk.partition_predicate(bk.TableInfo(1, schema)) is None
    bad = bk.TableInfo(
        1, schema, None, "d; DROP", require_partition_filter=True
    )
    with pytest.raises(bk.BackupError):
        bk.partition_predicate(bad)


def test_filter_reaches_source_query() -> None:
    bq, gcs = FakeBq(), FakeGcs()
    schema = [{"name": "d", "type": "TIMESTAMP", "mode": "NULLABLE"}]
    bq.infos["hitl_events"] = bk.TableInfo(
        3, schema, {"type": "DAY"}, "d", require_partition_filter=True
    )
    assert run(bq, gcs) == 0
    sources = [c for c in bq.names("stats") if c[2] == "hitl_events" and c[3]]
    assert "`d` >= TIMESTAMP" in sources[0][4]
    loaded = [
        c for c in bq.names("stats") if c[2] == "hitl_events" and not c[3]
    ]
    assert loaded[0][4] is None


def test_sql_and_identifiers() -> None:
    sql = bk.stats_sql(PROJECT, "ds", "t", SNAPSHOT, None)
    assert "FOR SYSTEM_TIME AS OF TIMESTAMP_MILLIS(1700000000000)" in sql
    assert "FARM_FINGERPRINT(TO_JSON_STRING(t))" in sql
    assert "AS BIGNUMERIC" in sql
    assert "SYSTEM_TIME" not in bk.stats_sql(PROJECT, "ds", "t", None, None)
    for args in [
        ("p`; DROP", "ds", "t"),
        (PROJECT, "d s", "t"),
        (PROJECT, "ds", "t`x"),
    ]:
        with pytest.raises(bk.BackupError):
            bk.stats_sql(*args, None, None)
    with pytest.raises(bk.BackupError):
        bk.backup(
            project=PROJECT,
            dataset="bbva_voc_tds",
            bucket="Bad Bucket",
            apply=False,
            bq=FakeBq(),  # type: ignore[arg-type]
            gcs=FakeGcs(),  # type: ignore[arg-type]
        )


def test_output_has_no_row_content() -> None:
    lines: list[str] = []
    run(FakeBq(), FakeGcs(), out=lines)
    assert all("123" not in line for line in lines)


def test_cli_requires_project_and_reports_stop(capsys) -> None:
    with pytest.raises(SystemExit):
        bk.parse_args([])
    assert bk.main(["--project", "Bad Project"]) == 1
    assert "DETENIDO" in capsys.readouterr().err


# --- Adaptadores reales con módulos google falsos -------------------------


class _Cfg:
    def __init__(self, **kw: Any) -> None:
        self.__dict__.update(kw)


def install_fake_google(monkeypatch, **attrs: Any) -> None:
    root = types.ModuleType("google")
    cloud = types.ModuleType("google.cloud")
    root.cloud = cloud  # type: ignore[attr-defined]
    for name, module in attrs.items():
        setattr(cloud, name, module)
        monkeypatch.setitem(sys.modules, f"google.cloud.{name}", module)
    monkeypatch.setitem(sys.modules, "google", root)
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)


def test_storage_upload_uses_generation_match_zero(monkeypatch) -> None:
    uploaded: list[tuple[Any, ...]] = []

    class Blob:
        def __init__(self, name: str) -> None:
            self.name = name

        def upload_from_string(self, data, **kwargs) -> None:
            uploaded.append((self.name, data, kwargs))

    class Bucket:
        def blob(self, name: str) -> Blob:
            return Blob(name)

    class Client:
        def __init__(self, project=None) -> None:
            pass

        def bucket(self, name: str) -> Bucket:
            return Bucket()

    install_fake_google(
        monkeypatch, storage=types.SimpleNamespace(Client=Client)
    )
    bk.StorageOps(PROJECT).upload_new(BUCKET, "x/manifest.json", b"{}")
    assert uploaded[0][0] == "x/manifest.json"
    assert uploaded[0][2]["if_generation_match"] == 0


def fake_bigquery() -> types.SimpleNamespace:
    return types.SimpleNamespace(
        QueryJobConfig=_Cfg,
        ExtractJobConfig=_Cfg,
        LoadJobConfig=_Cfg,
        DatasetReference=lambda p, d: (p, d),
        TableReference=lambda d, t: (d, t),
        Dataset=lambda ref: _Cfg(ref=ref),
        DestinationFormat=types.SimpleNamespace(
            AVRO="AVRO", NEWLINE_DELIMITED_JSON="NEWLINE_DELIMITED_JSON"
        ),
        Compression=types.SimpleNamespace(GZIP="GZIP", SNAPPY="SNAPPY"),
        SourceFormat=types.SimpleNamespace(
            AVRO="AVRO", NEWLINE_DELIMITED_JSON="NDJSON"
        ),
        WriteDisposition=types.SimpleNamespace(WRITE_EMPTY="WRITE_EMPTY"),
        SchemaField=types.SimpleNamespace(from_api_repr=lambda d: d),
    )


class _Job:
    def result(self) -> list[dict[str, Any]]:
        return []


class _Client:
    def __init__(self) -> None:
        self.extracts: list[tuple[Any, ...]] = []
        self.created: list[Any] = []
        self.deleted: list[tuple[Any, ...]] = []
        self.queries: list[tuple[str, Any]] = []

    def extract_table(self, ref, uri, job_config, location):
        self.extracts.append((ref, uri, job_config, location))
        return _Job()

    def create_dataset(self, dataset, exists_ok):
        self.created.append((dataset, exists_ok))

    def delete_dataset(self, name, delete_contents, not_found_ok):
        self.deleted.append((name, delete_contents, not_found_ok))

    def query(self, sql, job_config):
        self.queries.append((sql, job_config))
        return _Job()


def test_extract_configuration(monkeypatch) -> None:
    install_fake_google(monkeypatch, bigquery=fake_bigquery())
    client = _Client()
    ops = bk.BigQueryOps(PROJECT, 123, client=client)
    ops.location = "us-central1"
    ops.extract("ds", "t", SNAPSHOT, "gs://b/t/*.avro", "AVRO")
    ops.extract(
        "ds", "u", SNAPSHOT, "gs://b/u/*.json.gz", "NEWLINE_DELIMITED_JSON"
    )
    ref, _, avro, location = client.extracts[0]
    assert (
        ref == ((PROJECT, "ds"), f"t@{SNAPSHOT}") and location == "us-central1"
    )
    assert (avro.destination_format, avro.compression) == ("AVRO", "SNAPPY")
    assert avro.use_avro_logical_types is True
    js = client.extracts[1][2]
    assert (js.destination_format, js.compression) == (
        "NEWLINE_DELIMITED_JSON",
        "GZIP",
    )
    assert not hasattr(js, "use_avro_logical_types")


def test_temp_dataset_creation_and_guarded_delete(monkeypatch) -> None:
    install_fake_google(monkeypatch, bigquery=fake_bigquery())
    client = _Client()
    ops = bk.BigQueryOps(PROJECT, 123, client=client)
    ops.create_temp_dataset("voc_backup_verify_x", "us-central1")
    dataset, exists_ok = client.created[0]
    assert exists_ok is False and dataset.location == "us-central1"
    assert dataset.default_table_expiration_ms == 86_400_000
    ops.delete_temp_dataset("voc_backup_verify_x")
    assert client.deleted == [(f"{PROJECT}.voc_backup_verify_x", True, True)]
    with pytest.raises(bk.BackupError):
        ops.delete_temp_dataset("bbva_voc_tds")
    assert len(client.deleted) == 1


def test_queries_carry_maximum_bytes_billed(monkeypatch) -> None:
    install_fake_google(monkeypatch, bigquery=fake_bigquery())
    client = _Client()
    ops = bk.BigQueryOps(PROJECT, 777, client=client)
    with pytest.raises(IndexError):
        ops.stats("ds", "t", SNAPSHOT, None)
    assert client.queries[0][1].maximum_bytes_billed == 777
