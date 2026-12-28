"""Resource keys of Prometheus alerts: alerts for different pods never share one."""

import sys
import types
from unittest.mock import MagicMock

alerta = types.ModuleType("alerta")
alerta_plugins = types.ModuleType("alerta.plugins")
alerta_plugins.PluginBase = type("PluginBase", (), {"__init__": lambda self, name=None: None})
sys.modules.update({
    "alerta": alerta,
    "alerta.plugins": alerta_plugins,
    "alerta.models": types.ModuleType("alerta.models"),
    "alerta.models.alert": MagicMock(),
    "alerta.models.enums": MagicMock(),
    "flask": MagicMock(current_app=MagicMock(config={"DEFAULT_ENVIRONMENT": "prod"})),
})

from alerta_mimiralert import MimirAlert  # noqa: E402


def parse(event, tags):
    alert = types.SimpleNamespace(id="a1", event=event, tags=tags, attributes={}, service=[], environment=None,
                                  origin=None, resource=None, timeout=None, severity=None)
    return MimirAlert()._parse_alert(alert)


def test_pod_alerts_get_one_resource_per_pod():
    base = ["peer_id=peer-1", "env=pro", "namespace=kube-system"]
    first = parse("KubePodNotReady", base + ["pod=node-agent-aaaaa"])
    second = parse("KubePodNotReady", base + ["pod=node-agent-bbbbb"])
    assert first.resource == "managed/prometheus/peer-1/KubePodNotReady/kube-system/pod=node-agent-aaaaa"
    assert second.resource != first.resource


def test_container_alerts_are_keyed_by_pod():
    tags = ["peer_id=peer-1", "env=pro", "namespace=app", "pod=web-1", "container=web"]
    assert parse("KubePodCrashLooping", tags).resource.endswith("/app/pod=web-1")


def test_owner_labels_still_win_over_pod():
    tags = ["peer_id=peer-1", "env=pro", "namespace=app", "pod=web-1", "deployment=web"]
    assert parse("KubeDeploymentReplicasMismatch", tags).resource.endswith("/app/deployment=web")
