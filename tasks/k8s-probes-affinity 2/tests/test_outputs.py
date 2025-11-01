from pathlib import Path
import yaml
import re

MANIFEST_DIR = Path("/workspace/manifests")

def load_all_manifests():
    """Loads all non-empty YAML documents from the manifests directory."""
    docs = []
    for p in MANIFEST_DIR.glob("*.yaml"):
        with p.open() as f:
            for obj in yaml.safe_load_all(f):
                if obj:
                    docs.append(obj)
    return docs

def get_doc_by_kind(docs, kind):
    """Filters documents by their 'kind'."""
    filtered_docs = [d for d in docs if d.get("kind") == kind]
    assert len(filtered_docs) == 1, f"Expected 1 manifest of kind {kind}, but found {len(filtered_docs)}"
    return filtered_docs[0]

def test_deployment_architecture():
    """Deployment must have two containers: 'app' and 'readiness-proxy'."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    containers = dep["spec"]["template"]["spec"].get("containers", [])
    assert len(containers) == 2, "Deployment must have exactly two containers"
    container_names = {c["name"] for c in containers}
    assert "app" in container_names, "Container 'app' is missing"
    assert "readiness-proxy" in container_names, "Sidecar container 'readiness-proxy' is missing"

def test_readiness_probe_and_sidecar_port():
    """App's readiness probe must target the sidecar's named port 'http-proxy'."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    containers = dep["spec"]["template"]["spec"]["containers"]
    app = next(c for c in containers if c["name"] == "app")
    proxy = next(c for c in containers if c["name"] == "readiness-proxy")

    proxy_ports = proxy.get("ports", [])
    assert len(proxy_ports) == 1, "Sidecar must have exactly one port defined"
    assert proxy_ports[0].get("name") == "http-proxy", "Sidecar port must be named 'http-proxy'"
    assert proxy_ports[0].get("containerPort") == 8080, "Sidecar port must be 8080"

    probe = app.get("readinessProbe", {})
    http_get = probe.get("httpGet", {})
    assert http_get.get("path") == "/ready", "App readiness probe must have path '/ready'"
    assert http_get.get("port") == "http-proxy", "App readiness probe must target the named port 'http-proxy'"

def test_all_resource_units_are_valid():
    """All container resource values must be present and in valid Kubernetes format."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    containers = dep["spec"]["template"]["spec"]["containers"]
    
    cpu_pattern = re.compile(r'^\d+m?$|^\d+(\.\d+)?$')
    mem_pattern = re.compile(r'^\d+(E|P|T|G|M|K)i?$')

    for container in containers:
        resources = container.get("resources", {})
        assert "requests" in resources, f"Container '{container['name']}' is missing resource requests"
        assert "limits" in resources, f"Container '{container['name']}' is missing resource limits"

        for res_type in ["requests", "limits"]:
            res_values = resources.get(res_type, {})
            if "cpu" in res_values:
                assert cpu_pattern.match(str(res_values["cpu"])), f"Invalid CPU format in {res_type} for '{container['name']}': {res_values['cpu']}"
            if "memory" in res_values:
                assert mem_pattern.match(res_values["memory"]), f"Invalid Memory format in {res_type} for '{container['name']}': {res_values['memory']}"

def test_tolerations_are_present():
    """The Deployment's pod spec must have the correct toleration for the 'app-tier' taint."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    tolerations = dep["spec"]["template"]["spec"].get("tolerations", [])
    expected_toleration = {"key": "app-tier", "value": "backend", "effect": "NoSchedule"}
    assert any(t == expected_toleration for t in tolerations), "Missing required toleration for app-tier=backend:NoSchedule"

def test_rbac_is_correct():
    """The Role and RoleBinding must be correctly named and configured."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    role = get_doc_by_kind(docs, "Role")
    rb = get_doc_by_kind(docs, "RoleBinding")

    sa_name = dep["spec"]["template"]["spec"].get("serviceAccountName")
    assert sa_name == "backend-sa", f"Pod must use 'backend-sa' ServiceAccount, but found '{sa_name}'"


    assert role.get("metadata", {}).get("name") == "secret-config-reader", "Role metadata.name must be 'secret-config-reader'"
    rule = role["rules"][0]
    assert "secrets" in rule["resources"] and "configmaps" in rule["resources"], "Role must grant access to 'secrets' and 'configmaps'"
    assert sorted(rule.get("verbs", [])) == ["get", "list"], "Role must have exactly ['get', 'list'] verbs"
    

    subject = rb["subjects"][0]
    assert subject["kind"] == "ServiceAccount" and subject["name"] == "backend-sa", "RoleBinding must bind to the 'backend-sa' ServiceAccount"
    assert rb.get("roleRef", {}).get("name") == "secret-config-reader", "RoleBinding must reference the 'secret-config-reader' Role"

def test_manifest_filenames_are_strict():
    """Enforce that only the required manifest filenames are present."""
    allowed = {"deployment.yaml", "service.yaml", "serviceaccount.yaml", "role.yaml", "rolebinding.yaml"}
    present = {p.name for p in MANIFEST_DIR.glob("*.yaml")}
    missing = allowed - present
    extra = present - allowed
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}"