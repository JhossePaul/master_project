"""Respalda en el bucket protegido las tablas con trabajo humano y su config.

Copia a `gs://voc-archive-<proyecto>` las tablas de BigQuery que no se pueden
volver a calcular: revisiones, eventos y colas de revisión, etiquetas y
versiones de oro, guías, curadurías, políticas, alertas, curvas de cobertura,
versiones de modelo, chequeos de promoción y calidad de modelo. El bucket tiene
retención: **lo que se sube no se puede borrar ni reemplazar** durante un año.
Por eso la herramienta solo escribe en una carpeta nueva por corrida y solo
publica el manifiesto cuando todo se verificó.

1. Comprueba, sin escribir, que el bucket tenga retención activa y acceso
   público bloqueado y que la carpeta de la corrida esté vacía.
2. Toma del servidor un solo instante (unos segundos atrás) para todas las
   tablas: el export usa `tabla@<ms>` y los conteos `FOR SYSTEM_TIME AS OF`.
3. Exporta cada tabla a `bigquery/human/<AAAAMMDDTHHMMSSZ>/<tabla>/`. Las que
   tienen una columna JSON, también anidada, van en NEWLINE_DELIMITED_JSON con
   GZIP, porque Avro no admite JSON; las demás, en AVRO con SNAPPY.
4. Verifica: carga cada export con su esquema en un dataset temporal propio
   (misma ubicación, tablas con caducidad de 1 día) y compara con el original en
   ese instante el conteo y la huella `SUM(FARM_FINGERPRINT(TO_JSON_STRING))`.
   El dataset temporal se borra siempre, pero solo si lo creó esta corrida. La
   herramienta nunca borra objetos de GCS ni toca el dataset de origen.
5. Al final, y solo si todo coincidió, sube `manifest.json` con
   `if_generation_match=0`: instante, proyecto, dataset y, por tabla, filas,
   huella, formato, URI, esquema, partición y agrupación. Nunca textos ni filas.

**Una carpeta sin `manifest.json` es un respaldo incompleto:** no se usa para
restaurar. Cualquier diferencia o error termina con código distinto de 0 y sin
manifiesto; los objetos ya subidos se quedan (no se pueden borrar) y la
siguiente corrida usa otra carpeta.

Las tablas contienen texto de reseñas y etiquetas individuales: el destino es
un bucket del mismo proyecto y la salida en pantalla solo lleva nombres,
conteos y estado.

    uv run --package ml-inference python tools/backup_human_tables.py \\
        --project P            # solo el plan
    uv run --package ml-inference python tools/backup_human_tables.py \\
        --project P --apply    # respalda y verifica
"""

import argparse
import json
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

DEFAULT_DATASET = "bbva_voc_tds"
PREFIX = "bigquery/human"
TABLES = (
    "hitl_reviews",
    "hitl_events",
    "hitl_items",
    "hitl_boosts",
    "gold_labels",
    "gold_versions",
    "guidelines",
    "curation_topics",
    "risk_policy",
    "drift_policy",
    "drift_policy_template",
    "drift_alerts",
    "drift_alert_events",
    "hitl_coverage_curves",
    "model_versions",
    "promotion_checks",
    "model_quality",
)
SNAPSHOT_LAG_SECONDS = 15
MAX_BYTES_BILLED = 5 * 1024**3
TEMP_EXPIRATION_MS = 24 * 3600 * 1000
TEMP_PREFIX = "voc_backup_verify_"
MANIFEST_VERSION = 1

PROJECT_RE = re.compile(r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$")
DATASET_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,254}$")
BUCKET_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,220}[a-z0-9]$")
TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,254}$")
COLUMN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,299}$")

# Literales mínimos para un filtro de partición que no excluya filas.
_MIN_LITERAL = {
    "DATE": "DATE '0001-01-01'",
    "DATETIME": "DATETIME '0001-01-01 00:00:00'",
    "TIMESTAMP": "TIMESTAMP '0001-01-01 00:00:00+00'",
    "INT64": "-9223372036854775808",
    "INTEGER": "-9223372036854775808",
}


class BackupError(RuntimeError):
    """Condición que obliga a detenerse sin publicar el manifiesto."""


@dataclass(frozen=True)
class TableInfo:
    """Metadatos de una tabla de origen (sin filas)."""

    num_rows: int
    schema: list[dict[str, Any]]
    partition: dict[str, Any] | None = None
    partition_field: str | None = None
    clustering: list[str] = field(default_factory=list)
    require_partition_filter: bool = False


@dataclass(frozen=True)
class BucketState:
    """Lo que importa de la protección del bucket."""

    retention_seconds: int | None
    public_access_prevention: str | None


@dataclass(frozen=True)
class Stats:
    """Conteo y huella de una tabla; la huella es None si está vacía."""

    rows: int
    fingerprint: str | None


def check_identifier(kind: str, value: str, pattern: re.Pattern[str]) -> str:
    if not pattern.fullmatch(value):
        raise BackupError(f"{kind} no válido: {value!r}")
    return value


def has_json(schema: Sequence[dict[str, Any]]) -> bool:
    """True si alguna columna, incluso anidada, es JSON."""
    for column in schema:
        if str(column.get("type", "")).upper() == "JSON":
            return True
        if has_json(column.get("fields") or []):
            return True
    return False


def choose_format(schema: Sequence[dict[str, Any]]) -> str:
    return "NEWLINE_DELIMITED_JSON" if has_json(schema) else "AVRO"


def extension(fmt: str) -> str:
    return "json.gz" if fmt == "NEWLINE_DELIMITED_JSON" else "avro"


def partition_predicate(info: TableInfo) -> str | None:
    """Filtro que cubre todas las filas, para tablas que exigen uno."""
    if not info.require_partition_filter:
        return None
    column = info.partition_field
    if column is None:
        return (
            "_PARTITIONTIME IS NULL OR "
            f"_PARTITIONTIME >= {_MIN_LITERAL['TIMESTAMP']}"
        )
    check_identifier("columna de partición", column, COLUMN_RE)
    kind = next(
        (
            str(c.get("type", "")).upper()
            for c in info.schema
            if c["name"] == column
        ),
        "",
    )
    if kind not in _MIN_LITERAL:
        raise BackupError(f"tipo de partición sin filtro conocido: {kind!r}")
    return f"`{column}` IS NULL OR `{column}` >= {_MIN_LITERAL[kind]}"


def stats_sql(
    project: str,
    dataset: str,
    table: str,
    snapshot_ms: int | None,
    predicate: str | None,
) -> str:
    """Conteo y huella; con `snapshot_ms`, la tabla en ese instante."""
    check_identifier("proyecto", project, PROJECT_RE)
    check_identifier("dataset", dataset, DATASET_RE)
    check_identifier("tabla", table, TABLE_RE)
    travel = (
        f" FOR SYSTEM_TIME AS OF TIMESTAMP_MILLIS({int(snapshot_ms)})"
        if snapshot_ms is not None
        else ""
    )
    where = f" WHERE {predicate}" if predicate else ""
    # Identificadores validados arriba; el instante es un entero.
    return (
        "SELECT COUNT(*) AS n, "  # noqa: S608  # nosec B608
        "SUM(CAST(FARM_FINGERPRINT(TO_JSON_STRING(t)) AS BIGNUMERIC)) AS fp "
        f"FROM `{project}.{dataset}.{table}` AS t{travel}{where}"
    )


class BigQueryOps:
    """BigQuery real; la biblioteca se importa al usarla."""

    def __init__(
        self, project: str, max_bytes: int, client: Any = None
    ) -> None:
        self.project = project
        self.max_bytes = max_bytes
        self._client_obj = client
        self.location: str | None = None

    def _client(self) -> Any:
        if self._client_obj is None:
            from google.cloud import bigquery

            self._client_obj = bigquery.Client(project=self.project)
        return self._client_obj

    def _query(self, sql: str) -> list[Any]:
        from google.cloud import bigquery

        config = bigquery.QueryJobConfig(maximum_bytes_billed=self.max_bytes)
        job = self._client().query(sql, job_config=config)
        return list(job.result())

    def server_time_ms(self, lag_seconds: int) -> int:
        rows = self._query(
            "SELECT UNIX_MILLIS(TIMESTAMP_SUB(CURRENT_TIMESTAMP(), "
            f"INTERVAL {int(lag_seconds)} SECOND)) AS ms"
        )
        return int(rows[0]["ms"])

    def dataset_location(self, dataset: str) -> str:
        found = self._client().get_dataset(f"{self.project}.{dataset}")
        self.location = str(found.location)
        return self.location

    def table_info(self, dataset: str, table: str) -> TableInfo:
        found = self._client().get_table(f"{self.project}.{dataset}.{table}")
        if found.table_type != "TABLE":
            raise BackupError(f"{table} no es una tabla ({found.table_type})")
        partition: dict[str, Any] | None = None
        column: str | None = None
        if found.time_partitioning is not None:
            column = found.time_partitioning.field
            partition = {
                "type": str(found.time_partitioning.type_),
                "field": column,
            }
        elif found.range_partitioning is not None:
            column = found.range_partitioning.field
            partition = {"type": "RANGE", "field": column}
        return TableInfo(
            num_rows=int(found.num_rows or 0),
            schema=[f.to_api_repr() for f in found.schema],
            partition=partition,
            partition_field=column,
            clustering=list(found.clustering_fields or []),
            require_partition_filter=bool(found.require_partition_filter),
        )

    def stats(
        self,
        dataset: str,
        table: str,
        snapshot_ms: int | None,
        predicate: str | None,
    ) -> Stats:
        sql = stats_sql(self.project, dataset, table, snapshot_ms, predicate)
        row = self._query(sql)[0]
        fingerprint = row["fp"]
        return Stats(
            int(row["n"]), None if fingerprint is None else str(fingerprint)
        )

    def extract(
        self, dataset: str, table: str, snapshot_ms: int, uri: str, fmt: str
    ) -> None:
        from google.cloud import bigquery

        ref = bigquery.TableReference(
            bigquery.DatasetReference(self.project, dataset),
            f"{table}@{int(snapshot_ms)}",
        )
        config = bigquery.ExtractJobConfig()
        if fmt == "NEWLINE_DELIMITED_JSON":
            config.destination_format = (
                bigquery.DestinationFormat.NEWLINE_DELIMITED_JSON
            )
            config.compression = bigquery.Compression.GZIP
        else:
            config.destination_format = bigquery.DestinationFormat.AVRO
            config.compression = bigquery.Compression.SNAPPY
            config.use_avro_logical_types = True
        job = self._client().extract_table(
            ref, uri, job_config=config, location=self.location
        )
        job.result()

    def create_temp_dataset(self, name: str, location: str) -> None:
        from google.cloud import bigquery

        created = bigquery.Dataset(f"{self.project}.{name}")
        created.location = location
        created.default_table_expiration_ms = TEMP_EXPIRATION_MS
        # exists_ok=False: si el nombre ya existe no es de esta corrida.
        self._client().create_dataset(created, exists_ok=False)

    def load(
        self,
        temp_dataset: str,
        table: str,
        uri: str,
        fmt: str,
        schema: Sequence[dict[str, Any]],
    ) -> None:
        from google.cloud import bigquery

        config = bigquery.LoadJobConfig(
            source_format=getattr(bigquery.SourceFormat, fmt),
            schema=[bigquery.SchemaField.from_api_repr(c) for c in schema],
            write_disposition=bigquery.WriteDisposition.WRITE_EMPTY,
        )
        if fmt == "AVRO":
            config.use_avro_logical_types = True
        job = self._client().load_table_from_uri(
            uri,
            f"{self.project}.{temp_dataset}.{table}",
            job_config=config,
            location=self.location,
        )
        job.result()

    def delete_temp_dataset(self, name: str) -> None:
        if not name.startswith(TEMP_PREFIX):
            raise BackupError(f"no se borra un dataset ajeno: {name}")
        self._client().delete_dataset(
            f"{self.project}.{name}", delete_contents=True, not_found_ok=True
        )


class StorageOps:
    """Cloud Storage real; la biblioteca se importa al usarla."""

    def __init__(self, project: str, client: Any = None) -> None:
        self.project = project
        self._client_obj = client

    def _client(self) -> Any:
        if self._client_obj is None:
            from google.cloud import storage

            self._client_obj = storage.Client(project=self.project)
        return self._client_obj

    def bucket_state(self, bucket: str) -> BucketState:
        found = self._client().get_bucket(bucket)
        return BucketState(
            retention_seconds=found.retention_period,
            public_access_prevention=(
                found.iam_configuration.public_access_prevention
            ),
        )

    def list_names(
        self, bucket: str, prefix: str, limit: int | None
    ) -> list[str]:
        blobs = self._client().list_blobs(
            bucket, prefix=prefix, max_results=limit
        )
        return [b.name for b in blobs]

    def upload_new(self, bucket: str, name: str, data: bytes) -> None:
        blob = self._client().bucket(bucket).blob(name)
        # Falla si el objeto ya existe: nunca reemplaza.
        blob.upload_from_string(
            data, content_type="application/json", if_generation_match=0
        )


Clock = Callable[[], datetime]


def make_stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def _short(error: BaseException) -> str:
    return f"{type(error).__name__}: {str(error)[:300]}"


def check_bucket(gcs: StorageOps, bucket: str, folder: str) -> list[str]:
    """Problemas de las precondiciones; vacío si se puede escribir."""
    problems: list[str] = []
    try:
        state = gcs.bucket_state(bucket)
    except Exception as error:
        return [f"no se pudo leer el bucket: {_short(error)}"]
    if not state.retention_seconds or state.retention_seconds <= 0:
        problems.append("el bucket no tiene retención activa")
    if state.public_access_prevention != "enforced":
        problems.append("el bucket no bloquea el acceso público")
    try:
        if gcs.list_names(bucket, folder + "/", 1):
            problems.append(f"la carpeta {folder} no está vacía")
    except Exception as error:
        problems.append(f"no se pudo revisar la carpeta: {_short(error)}")
    return problems


def backup(
    *,
    project: str,
    dataset: str,
    bucket: str,
    apply: bool,
    bq: BigQueryOps,
    gcs: StorageOps,
    now: Clock = lambda: datetime.now(UTC),
    out: Callable[[str], None] = print,
    lag_seconds: int = SNAPSHOT_LAG_SECONDS,
) -> int:
    """Muestra el plan o, con `apply`, respalda y verifica. Código de salida."""
    check_identifier("proyecto", project, PROJECT_RE)
    check_identifier("dataset", dataset, DATASET_RE)
    check_identifier("bucket", bucket, BUCKET_RE)
    for table in TABLES:
        check_identifier("tabla", table, TABLE_RE)
    stamp = make_stamp(now())
    folder = f"{PREFIX}/{stamp}"
    destination = f"gs://{bucket}/{folder}/"

    infos: dict[str, TableInfo] = {}
    for table in TABLES:
        try:
            infos[table] = bq.table_info(dataset, table)
        except Exception as error:
            raise BackupError(f"{table}: {_short(error)}") from error

    out(f"Destino: {destination}")
    for table, info in infos.items():
        out(f"  {table}: {info.num_rows} filas, {choose_format(info.schema)}")
    problems = check_bucket(gcs, bucket, folder)
    for problem in problems:
        out(f"  PRECONDICIÓN: {problem}")
    if not apply:
        out(
            "Plan terminado, sin escribir; corrige las precondiciones."
            if problems
            else "Plan terminado, sin escribir. Repite con --apply."
        )
        return 1 if problems else 0
    if problems:
        raise BackupError("precondiciones sin cumplir; no se escribió nada")

    location = bq.dataset_location(dataset)
    snapshot_ms = bq.server_time_ms(lag_seconds)
    out(f"Instante: {snapshot_ms} ms (servidor, hace {lag_seconds} s)")
    temp = f"{TEMP_PREFIX}{stamp.lower()}"
    created = False
    results: dict[str, dict[str, Any]] = {}
    failures: list[str] = []
    try:
        bq.create_temp_dataset(temp, location)
        created = True
        for table, info in infos.items():
            try:
                results[table] = _backup_table(
                    bq,
                    gcs,
                    table,
                    info,
                    dataset,
                    bucket,
                    folder,
                    temp,
                    snapshot_ms,
                )
                out(
                    f"  {table}: OK, {results[table]['rows']} filas "
                    f"({results[table]['format']})"
                )
            except Exception as error:
                failures.append(f"{table}: {_short(error)}")
                out(f"  {table}: FALLÓ")
    except Exception as error:
        failures.append(f"verificación: {_short(error)}")
    finally:
        if created:
            try:
                bq.delete_temp_dataset(temp)
            except Exception as error:
                out(f"AVISO: no se borró el dataset {temp}: {_short(error)}")
    if failures:
        raise BackupError(
            "sin manifiesto; la carpeta queda incompleta ("
            + "; ".join(failures)
            + ")"
        )
    manifest = {
        "version": MANIFEST_VERSION,
        "snapshot_ms": snapshot_ms,
        "snapshot_utc": datetime.fromtimestamp(
            snapshot_ms / 1000, UTC
        ).isoformat(),
        "project": project,
        "dataset": dataset,
        "bucket": bucket,
        "stamp": stamp,
        "tables": results,
    }
    data = json.dumps(manifest, indent=2, sort_keys=True).encode()
    gcs.upload_new(bucket, f"{folder}/manifest.json", data)
    out(f"Manifiesto: {destination}manifest.json ({len(results)} tablas)")
    return 0


def _backup_table(
    bq: BigQueryOps,
    gcs: StorageOps,
    table: str,
    info: TableInfo,
    dataset: str,
    bucket: str,
    folder: str,
    temp: str,
    snapshot_ms: int,
) -> dict[str, Any]:
    fmt = choose_format(info.schema)
    pattern = f"gs://{bucket}/{folder}/{table}/*.{extension(fmt)}"
    expected = bq.stats(dataset, table, snapshot_ms, partition_predicate(info))
    bq.extract(dataset, table, snapshot_ms, pattern, fmt)
    objects = gcs.list_names(bucket, f"{folder}/{table}/", None)
    if objects:
        bq.load(temp, table, pattern, fmt, info.schema)
        actual = bq.stats(temp, table, None, None)
    elif expected.rows == 0:
        actual = Stats(0, None)  # export vacío sin objetos: solo el conteo
    else:
        raise BackupError("el export no generó objetos")
    if actual.rows != expected.rows:
        raise BackupError(f"filas distintas: {expected.rows} vs {actual.rows}")
    if actual.fingerprint != expected.fingerprint:
        raise BackupError("la huella no coincide")
    return {
        "rows": expected.rows,
        "fingerprint": expected.fingerprint,
        "format": fmt,
        "uri": pattern,
        "schema": info.schema,
        "partition": info.partition,
        "clustering": info.clustering,
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", required=True)
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--bucket", help="por defecto, voc-archive-<proyecto>")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="exporta, verifica y publica el manifiesto (sin esto, el plan)",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        check_identifier("proyecto", args.project, PROJECT_RE)
        bucket = args.bucket or f"voc-archive-{args.project}"
        return backup(
            project=args.project,
            dataset=args.dataset,
            bucket=bucket,
            apply=args.apply,
            bq=BigQueryOps(args.project, MAX_BYTES_BILLED),
            gcs=StorageOps(args.project),
        )
    except BackupError as error:
        print(f"DETENIDO: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
