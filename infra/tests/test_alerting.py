"""Comprueba el canal de correo y las políticas de los tópicos de avisos."""

import runpy
from pathlib import Path

import pulumi
from pulumi.runtime import rpc

from infra.tests.conftest import InfrastructureMonitor, unwrap_outputs

_PROJECT = "test-voc-project"
_CHANNEL = f"projects/{_PROJECT}/notificationChannels/voc-alerts-email"


_TOPIC_POLICIES = ("voc-drift-email-policy", "voc-model-quality-email-policy")
_FAILURE_POLICIES = (
    "voc-job-failed-email-policy",
    "voc-ingestion-5xx-email-policy",
    "voc-dead-letter-email-policy",
)


def _deploy(email: str | None) -> None:
    @pulumi.runtime.test
    def deploy() -> None:
        config = {"gcp:project": _PROJECT, "gcp:region": "us-central1"}
        if email is not None:
            config["bbva-voc-infra:alert_email"] = email
        pulumi.runtime.set_all_config(
            config, secret_keys=["bbva-voc-infra:alert_email"]
        )
        runpy.run_path(str(Path(__file__).resolve().parents[1] / "__main__.py"))

    deploy()


def _states(monitor: InfrastructureMonitor, typ: str) -> dict[str, dict]:
    return {
        r.urn.rsplit("::", 1)[-1]: r.state
        for r in monitor.resources.values()
        if f"{typ}::" in r.urn
    }


def test_email_channel_watches_both_alert_topics(
    pulumi_mocks: InfrastructureMonitor,
) -> None:
    _deploy("avisos@example.com")
    channels = _states(
        pulumi_mocks, "gcp:monitoring/notificationChannel:NotificationChannel"
    )
    assert list(channels) == ["voc-alerts-email"]
    channel = channels["voc-alerts-email"]
    assert channel["type"] == "email"
    # El correo viaja como secreto: no queda en texto plano en el estado.
    assert rpc.is_rpc_secret(channel["labels"])
    assert unwrap_outputs(channel["labels"]) == {
        "email_address": "avisos@example.com"
    }

    policies = _states(pulumi_mocks, "gcp:monitoring/alertPolicy:AlertPolicy")
    assert set(policies) == {*_TOPIC_POLICIES, *_FAILURE_POLICIES}
    watched = {}
    for name in _TOPIC_POLICIES:
        policy = policies[name]
        assert policy["notificationChannels"] == [_CHANNEL]
        assert policy["alertStrategy"] == {"autoClose": "1800s"}
        (condition,) = policy["conditions"]
        threshold = condition["conditionThreshold"]
        assert threshold["comparison"] == "COMPARISON_GT"
        assert threshold["thresholdValue"] == 0
        assert threshold["aggregations"] == [
            {"alignmentPeriod": "300s", "perSeriesAligner": "ALIGN_SUM"}
        ]
        assert "topic/send_request_count" in threshold["filter"]
        topic = threshold["filter"].split('topic_id = "')[1].split('"')[0]
        watched[name] = topic
        # El correo dice de qué suscripción leer el mensaje.
        subscription = topic.removesuffix("-topic") + "-sub"
        assert subscription in policy["documentation"]["content"]
    assert watched == {
        "voc-drift-email-policy": "voc-incident-alerts-topic",
        "voc-model-quality-email-policy": "voc-model-quality-topic",
    }
    # El correo de calidad trae los comandos de respaldo del portal.
    quality = policies["voc-model-quality-email-policy"]["documentation"]
    assert "`gcloud run jobs execute voc-ml-training`" in quality["content"]
    assert (
        "gcloud run jobs execute voc-ml-promote --args=promote,"
        "--model-version=" in quality["content"]
    )
    drift = policies["voc-drift-email-policy"]["documentation"]["content"]
    assert "gcloud run jobs execute" not in drift
    api = next(
        r.urn
        for r in pulumi_mocks.resources.values()
        if r.urn.endswith("::api-monitoring")
    )
    for name in ("voc-alerts-email", *policies):
        assert api in pulumi_mocks.dependencies[name]


def test_failure_policies_filter_one_metric_and_group_jobs(
    pulumi_mocks: InfrastructureMonitor,
) -> None:
    _deploy("avisos@example.com")
    policies = _states(pulumi_mocks, "gcp:monitoring/alertPolicy:AlertPolicy")
    expected = {
        "voc-job-failed-email-policy": (
            "cloud_run_job",
            "run.googleapis.com/job/completed_execution_count",
            'metric.labels.result = "failed"',
        ),
        "voc-ingestion-5xx-email-policy": (
            "cloud_run_revision",
            "run.googleapis.com/request_count",
            'resource.labels.service_name = "voc-ingestion-worker"',
        ),
        "voc-dead-letter-email-policy": (
            "pubsub_subscription",
            "pubsub.googleapis.com/subscription/dead_letter_message_count",
            'resource.labels.subscription_id = "voc-raw-reviews-sub"',
        ),
    }
    for name, (resource, metric, detail) in expected.items():
        policy = policies[name]
        assert policy["notificationChannels"] == [_CHANNEL]
        assert policy["alertStrategy"] == {"autoClose": "1800s"}
        (condition,) = policy["conditions"]
        threshold = condition["conditionThreshold"]
        flt = threshold["filter"]
        # Una sola métrica y un solo tipo de recurso por condición.
        assert flt.count("metric.type") == 1
        assert flt.count("resource.type") == 1
        assert f'resource.type = "{resource}"' in flt
        assert f'metric.type = "{metric}"' in flt
        assert detail in flt
        assert threshold["comparison"] == "COMPARISON_GT"
        assert threshold["thresholdValue"] == 0
        assert threshold["duration"] == "0s"
        (aggregation,) = threshold["aggregations"]
        assert aggregation["perSeriesAligner"] == "ALIGN_SUM"
        assert aggregation["alignmentPeriod"] == "300s"
        doc = policy["documentation"]
        assert doc["mimeType"] == "text/markdown"
        assert "gcloud logging read" in doc["content"]
        # Solo lectura: nada que reintente o reenvíe por su cuenta.
        for forbidden in ("execute", "publish", "pull"):
            assert forbidden not in doc["content"]
    job = policies["voc-job-failed-email-policy"]
    (job_aggregation,) = job["conditions"][0]["conditionThreshold"][
        "aggregations"
    ]
    assert job_aggregation["groupByFields"] == ["resource.label.job_name"]
    assert job_aggregation["crossSeriesReducer"] == "REDUCE_SUM"
    assert "job_name" in job["documentation"]["content"]
    dead = policies["voc-dead-letter-email-policy"]["documentation"]
    assert "antes de reintentar" in dead["content"]


def test_without_email_there_is_no_channel(
    pulumi_mocks: InfrastructureMonitor,
) -> None:
    _deploy(None)
    assert not [
        r for r in pulumi_mocks.resources.values() if "gcp:monitoring/" in r.urn
    ]
