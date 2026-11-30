"""Avisos por correo de deriva, calidad del modelo y fallas de ejecución.

Cloud Monitoring no lee el contenido de Pub/Sub, así que las dos primeras
políticas vigilan las publicaciones de un tópico y mandan un correo cuando
hay alguna. El mensaje (sin texto de reseñas) queda en la suscripción del
tópico y en BigQuery (``drift_alerts`` y ``model_quality``).

Otras tres políticas avisan por el mismo canal cuando algo falla: una
ejecución fallida de cualquier Cloud Run Job (el correo trae el nombre del
job), una respuesta 5xx del servicio de ingesta y una reseña enviada a la
cola de fallidos. Cada condición filtra una sola métrica y un solo tipo de
recurso. Los avisos se repiten mientras haya fallas en la ventana y se
cierran solos tras ``AUTO_CLOSE`` sin ellas.
"""

from dataclasses import dataclass

import pulumi
import pulumi_gcp as gcp

# Publicaciones sumadas por ventana; el correo sale con una o más.
ALIGNMENT_PERIOD = "300s"
AUTO_CLOSE = "1800s"


@dataclass(frozen=True)
class AlertTopic:
    """Tópico vigilado y lo que dice su correo."""

    key: str
    topic_id: str
    subscription_id: str
    title: str
    detail: str
    # Comandos de respaldo para actuar sin el portal (Markdown).
    commands: str = ""


@dataclass(frozen=True)
class FailureAlert:
    """Métrica de falla vigilada y lo que dice su correo."""

    key: str
    title: str
    condition_name: str
    filter: str
    documentation: str
    # Campos por los que se agrupa, para que el correo diga cuál falló.
    group_by: tuple[str, ...] = ()


@dataclass
class AlertingResources:
    channel: gcp.monitoring.NotificationChannel
    policies: dict[str, gcp.monitoring.AlertPolicy]


ALERT_TOPICS = (
    AlertTopic(
        "drift",
        "voc-incident-alerts-topic",
        "voc-incident-alerts-sub",
        "Alerta de deriva",
        "Una serie de un banco superó el umbral de su drift_policy. El "
        "detalle está en drift_alerts y, si la risk_policy lo configura, "
        "abrió una subida de revisión humana.",
    ),
    AlertTopic(
        "model-quality",
        "voc-model-quality-topic",
        "voc-model-quality-sub",
        "Aviso de calidad del modelo",
        "El monitor registró un warning, retrain o rejected en "
        "model_quality. Con retrain_trigger en manual no dispara nada solo: "
        "lo revisa quien opera los modelos.",
        "Ante un retrain, el reentrenamiento se lanza con:\n\n"
        "`gcloud run jobs execute voc-ml-training`\n\n"
        "y, con el re-scoring del candidato verificado, se promueve con:\n\n"
        "`gcloud run jobs execute voc-ml-promote "
        "--args=promote,--model-version=<versión>,--actor-hash=<hash>,"
        "--reason=<motivo>`",
    ),
)

FAILURE_ALERTS = (
    FailureAlert(
        "job-failed",
        "Falló un Cloud Run Job",
        "Ejecución fallida de un job",
        'resource.type = "cloud_run_job" AND metric.type = '
        '"run.googleapis.com/job/completed_execution_count" AND '
        'metric.labels.result = "failed"',
        "Una ejecución de un Cloud Run Job terminó con error. El nombre del "
        "job va en la etiqueta job_name del incidente.\n\n"
        "Los registros recientes con error se leen (solo lectura) con:\n\n"
        '`gcloud logging read \'resource.type="cloud_run_job" AND '
        'resource.labels.job_name="<job_name>" AND severity>=ERROR\' '
        "--limit=20 --freshness=1d`",
        group_by=("resource.label.job_name",),
    ),
    FailureAlert(
        "ingestion-5xx",
        "Errores 5xx en la ingesta",
        "Respuestas 5xx de voc-ingestion-worker",
        'resource.type = "cloud_run_revision" AND '
        'resource.labels.service_name = "voc-ingestion-worker" AND '
        'metric.type = "run.googleapis.com/request_count" AND '
        'metric.labels.response_code_class = "5xx"',
        "El servicio de ingesta voc-ingestion-worker respondió con un error "
        "5xx. Puede dejar una ingesta del día sin completar.\n\n"
        "Los registros recientes con error se leen (solo lectura) con:\n\n"
        '`gcloud logging read \'resource.type="cloud_run_revision" AND '
        'resource.labels.service_name="voc-ingestion-worker" AND '
        "severity>=ERROR' --limit=20 --freshness=1d`",
    ),
    FailureAlert(
        "dead-letter",
        "Reseñas en la cola de fallidos",
        "Mensajes enviados a la cola de fallidos",
        'resource.type = "pubsub_subscription" AND '
        'resource.labels.subscription_id = "voc-raw-reviews-sub" AND '
        'metric.type = "pubsub.googleapis.com/subscription/'
        'dead_letter_message_count"',
        "La suscripción voc-raw-reviews-sub envió reseñas a la cola de "
        "fallidos tras agotar sus reintentos. Revisa la causa antes de "
        "reintentar nada: reenviarlas sin corregirla las devuelve a la "
        "cola.\n\n"
        "El contexto se lee (solo lectura) en los registros, sin abrir los "
        "mensajes:\n\n"
        '`gcloud logging read \'resource.type="cloud_run_job" AND '
        "severity>=ERROR' --limit=20 --freshness=1d`",
    ),
)


def _documentation(alert: AlertTopic) -> str:
    return (
        f"{alert.detail}\n\n"
        "El mensaje, sin texto de reseñas, se lee con:\n\n"
        f"`gcloud pubsub subscriptions pull {alert.subscription_id} "
        "--limit=10`" + (f"\n\n{alert.commands}" if alert.commands else "")
    )


def _condition(
    name: str, metric_filter: str, group_by: tuple[str, ...] = ()
) -> dict:
    aggregation: dict = {
        "alignment_period": ALIGNMENT_PERIOD,
        "per_series_aligner": "ALIGN_SUM",
    }
    if group_by:
        aggregation["cross_series_reducer"] = "REDUCE_SUM"
        aggregation["group_by_fields"] = list(group_by)
    return {
        "display_name": name,
        "condition_threshold": {
            "filter": metric_filter,
            "comparison": "COMPARISON_GT",
            "threshold_value": 0,
            "duration": "0s",
            "aggregations": [aggregation],
        },
    }


def _policy(
    key: str,
    project_id: str,
    title: str,
    condition: dict,
    channel: gcp.monitoring.NotificationChannel,
    documentation: str,
    opts: pulumi.ResourceOptions,
) -> gcp.monitoring.AlertPolicy:
    return gcp.monitoring.AlertPolicy(
        f"voc-{key}-email-policy",
        project=project_id,
        display_name=title,
        combiner="OR",
        conditions=[condition],
        notification_channels=[channel.name],
        alert_strategy={"auto_close": AUTO_CLOSE},
        documentation={"content": documentation, "mime_type": "text/markdown"},
        opts=opts,
    )


def create_alerting_resources(
    project_id: str,
    email: pulumi.Input[str],
    api_deps: list[pulumi.Resource],
) -> AlertingResources:
    """Crea el canal de correo y una política por tópico y por falla."""
    opts = pulumi.ResourceOptions(depends_on=api_deps)
    channel = gcp.monitoring.NotificationChannel(
        "voc-alerts-email",
        project=project_id,
        display_name="Avisos de VoC por correo",
        type="email",
        labels={"email_address": email},
        opts=opts,
    )
    policies = {
        alert.key: _policy(
            alert.key,
            project_id,
            alert.title,
            _condition(
                f"Publicación en {alert.topic_id}",
                'resource.type = "pubsub_topic" AND '
                f'resource.labels.topic_id = "{alert.topic_id}" '
                'AND metric.type = "pubsub.googleapis.com/'
                'topic/send_request_count"',
            ),
            channel,
            _documentation(alert),
            opts,
        )
        for alert in ALERT_TOPICS
    }
    policies |= {
        failure.key: _policy(
            failure.key,
            project_id,
            failure.title,
            _condition(
                failure.condition_name, failure.filter, failure.group_by
            ),
            channel,
            failure.documentation,
            opts,
        )
        for failure in FAILURE_ALERTS
    }
    return AlertingResources(channel, policies)
