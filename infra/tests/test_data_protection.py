"""Protección contra borrado accidental del bucket, el dataset y las tablas."""

import runpy
from pathlib import Path
from typing import Any

import pulumi
import pytest

from infra.tests.conftest import InfrastructureMonitor, unwrap_outputs

ENTRYPOINT = Path(__file__).resolve().parents[1] / "__main__.py"
NEVER_EXPIRE = ("archive/", "ml_artifacts/", "state/", "exports/")


def _deploy(
    monitor: InfrastructureMonitor, environment: str
) -> tuple[dict[str, Any], dict[str, bool]]:
    protected: dict[str, bool] = {}
    original = monitor.RegisterResource

    def register(request: Any) -> Any:
        protected[request.name] = bool(request.protect)
        return original(request)

    monitor.RegisterResource = register  # type: ignore[method-assign]

    @pulumi.runtime.test
    def deploy() -> None:
        pulumi.runtime.set_all_config(
            {
                "gcp:project": "test-voc-project",
                "bbva-voc-infra:environment": environment,
                "bbva-voc-infra:user_hash_salt": "test-only-salt-1234567890",
            }
        )
        runpy.run_path(str(ENTRYPOINT))

    deploy()
    states = {
        r.urn.rsplit("::", 1)[-1]: unwrap_outputs(r.state)
        for r in monitor.resources.values()
    }
    return states, protected


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_data_survives_destroy_in_every_environment(
    pulumi_mocks: InfrastructureMonitor, environment: str
) -> None:
    states, protected = _deploy(pulumi_mocks, environment)
    assert states["voc-datalake"]["forceDestroy"] is False
    assert states["bbva-voc-tds"]["deleteContentsOnDestroy"] is False
    assert protected["voc-datalake"] is True
    assert protected["bbva-voc-tds"] is True
    tables = [n for n, s in states.items() if "schema" in s]
    assert tables
    for name in tables:
        assert states[name]["deletionProtection"] is True, name


def test_views_stay_replaceable(pulumi_mocks: InfrastructureMonitor) -> None:
    states, protected = _deploy(pulumi_mocks, "dev")
    views = [n for n, s in states.items() if "view" in s and "schema" not in s]
    assert views
    for name in views:
        assert states[name]["deletionProtection"] is False, name
        assert protected[name] is False


def test_rescore_expires_and_durable_prefixes_do_not(
    pulumi_mocks: InfrastructureMonitor,
) -> None:
    states, _ = _deploy(pulumi_mocks, "dev")
    bucket = states["voc-datalake"]
    (rule,) = bucket["lifecycleRules"]
    prefixes = rule["condition"]["matchesPrefixes"]
    assert "rescore/" in prefixes
    assert not set(NEVER_EXPIRE) & set(prefixes)
    # Sin soft delete ni versiones: la reseña cruda no debe sobrevivir a 7 días.
    assert bucket["softDeletePolicy"]["retentionDurationSeconds"] == 0
    assert not bucket.get("versioning")
