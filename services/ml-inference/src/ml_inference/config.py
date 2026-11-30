"""Configuración del servicio desde variables de entorno.

Usa los mismos nombres que el resto de las cargas de Cloud Run (``infra``):
``GCP_PROJECT_ID``, ``BQ_DATASET_ID``, ``GCS_RAW_DATALAKE_BUCKET``…
"""

from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Final, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Tarifa de Gemini 3.6 Flash en el endpoint global, en USD por millón de
# tokens (entrada, salida; los *thoughts* se cobran como salida):
# https://cloud.google.com/vertex-ai/generative-ai/pricing
# (consultada el 2026-11-30). El cambio se aplica a las 00:00 UTC, unas horas
# antes que en América: si acaso, los topes cuentan de más y no de menos.
INTRODUCTORY_PRICE: Final = (0.75, 3.75)
STANDARD_PRICE: Final = (1.50, 7.50)
STANDARD_PRICE_FROM: Final = datetime(2027, 1, 1, tzinfo=UTC)


class InferenceSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", frozen=True)

    gcp_project_id: str = Field(min_length=1)
    gcp_region: str = "us-central1"
    bq_dataset_id: str = "bbva_voc_tds"
    bq_sanitized_tds_table: str = "sanitized_reviews_tds"
    gcs_raw_datalake_bucket: str = Field(min_length=1)
    # Pesos de RoBERTuito, modelo de tópicos y MiniLM.
    ml_artifacts_prefix: str = "ml_artifacts"
    artifacts_dir: Path = Path("/tmp/ml_artifacts")  # noqa: S108  # nosec B108
    # Tope de reseñas por corrida del delta; lo que sobra entra al siguiente.
    max_reviews_per_run: int = Field(default=20_000, ge=1)
    sentiment_batch_size: int = Field(default=64, ge=1)
    aspects_batch_size: int = Field(default=100, ge=1)
    gemini_model: str = "gemini-3.6-flash"
    gemini_location: str = "global"
    # Precio de Gemini en USD por millón de tokens. Vacíos, siguen la tarifa
    # publicada según la fecha. Si cambia la tarifa o el modelo, se fijan los
    # dos (GEMINI_PRICE_IN y GEMINI_PRICE_OUT) y los topes siguen valiendo.
    gemini_price_in: float | None = Field(default=None, gt=0)
    gemini_price_out: float | None = Field(default=None, gt=0)
    # Oro con que se miden la regla de promoción, la curva y la calibración.
    gold_version: str = "gold_epic5_v1"
    # Costo medido de Gemini por 1 000 textos en el backfill de los
    # experimentos ($60.61 por 659 316), para estimar aspects-backfill. Es con
    # la tarifa introductoria; ``gemini_estimate`` lo ajusta a la vigente.
    gemini_usd_per_1000: float = Field(default=0.092, gt=0)
    torch_threads: int = Field(default=1, ge=1)
    # Tópico de las alertas de deriva (conserva su nombre original).
    drift_topic: str = "voc-incident-alerts-topic"
    # Avisos de model_quality, que llegan por correo.
    quality_topic: str = "voc-model-quality-topic"
    # Tiempo máximo del kernel de Kaggle del re-scoring (el Job tiene 3 h).
    rescore_kernel_timeout_sec: int = Field(default=9000, ge=60)
    # Job que re-asigna el histórico al activarse una versión de tópicos.
    topics_backfill_job: str = "voc-ml-topics-backfill"
    # Tiempo máximo de ese Job (infra): una fila running más vieja es de
    # una corrida muerta.
    topics_backfill_timeout_sec: int = Field(default=7200, ge=60)
    # Job de reentrenamiento que lanza el monitor en modo auto.
    training_job: str = "voc-ml-training"
    # Job del re-scoring, que el entrenamiento lanza en modo auto.
    rescoring_job: str = "voc-ml-rescoring"
    # Tiempo máximo del kernel de entrenamiento (el Job tiene 4 h).
    training_kernel_timeout_sec: int = Field(default=10800, ge=60)
    # Imagen de ml-inference (la exige el registro de modelos de Vertex).
    serving_image: str | None = None
    # Plata reciente de cada reentrenamiento: textos posteriores a la plata
    # de los experimentos (su partición de entrenamiento termina antes del
    # 2026-04-01), etiquetados con el prompt de la plata y con tope de costo.
    recent_silver_texts: int = Field(default=20_000, ge=0)
    # Ventana: los últimos ``recent_silver_months`` meses, nunca antes del
    # corte de la plata.
    recent_silver_months: int = Field(default=12, ge=1)
    recent_silver_since: date = date(2026, 4, 1)
    recent_silver_max_usd: float = Field(default=3.0, ge=0)
    # Costo medido del prompt de la plata por 1 000 textos, también con la
    # tarifa introductoria.
    recent_silver_usd_per_1000: float = Field(default=0.048, gt=0)

    @model_validator(mode="after")
    def _both_prices(self) -> Self:
        if (self.gemini_price_in is None) != (self.gemini_price_out is None):
            raise ValueError(
                "GEMINI_PRICE_IN and GEMINI_PRICE_OUT must be set together"
            )
        return self

    def gemini_prices(self, now: datetime) -> tuple[float, float]:
        """Precio de entrada y de salida: el configurado o el de la fecha."""
        if (
            self.gemini_price_in is not None
            and self.gemini_price_out is not None
        ):
            return self.gemini_price_in, self.gemini_price_out
        if now >= STANDARD_PRICE_FROM:
            return STANDARD_PRICE
        return INTRODUCTORY_PRICE

    def gemini_estimate(self, usd_per_1000: float, now: datetime) -> float:
        """Costo por 1 000 textos con el precio vigente.

        ``usd_per_1000`` se midió con la tarifa introductoria. Si la entrada y
        la salida cambian distinto, usa la razón mayor: es un tope previo.
        """
        prices = zip(self.gemini_prices(now), INTRODUCTORY_PRICE, strict=True)
        return usd_per_1000 * max(current / base for current, base in prices)

    def gemini_usage(self, now: datetime) -> Any:
        """Contador de tokens y costo de Gemini con el precio vigente."""
        from voc_nlp.aspects import Usage

        price_in, price_out = self.gemini_prices(now)
        return Usage(price_in=price_in, price_out=price_out)

    @property
    def dataset(self) -> str:
        return f"{self.gcp_project_id}.{self.bq_dataset_id}"

    @property
    def tds_table(self) -> str:
        return f"{self.dataset}.{self.bq_sanitized_tds_table}"
