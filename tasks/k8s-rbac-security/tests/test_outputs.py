import os
import pytest
import yaml
from pathlib import Path

WORKSPACE = Path("/workspace")
MANIFESTS_DIR = WORKSPACE / "manifests"
ANALYSIS_FILE = WORKSPACE / "rbac_analysis.txt"

REQUIRED_MANIFESTS = {
    'serviceaccount.yaml',
    'role.yaml', 
    'rolebinding.yaml',
    'clusterrole.yaml',
    'clusterrolebinding.yaml',
    'deployment.yaml'
}

def _load_yaml(path):
    """Loads YAML file and returns parsed content."""
    with open(path, 'r') as f:
        return yaml.safe_load(f)

@pytest.fixture(scope="module")
def analysis_content():
    """Loads and provides rbac_analysis.txt content as a list of lines."""
    if not ANALYSIS_FILE.exists():
        pytest.fail(f"{ANALYSIS_FILE} not found")
    with open(ANALYSIS_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    return lines

def test_analysis_file_exists():
    """Verifies that the required analysis file was created."""
    assert ANALYSIS_FILE.exists(), f"File '{ANALYSIS_FILE}' not found"

def test_analysis_has_correct_line_count(analysis_content):
    """Checks that analysis file contains exactly 3 lines as specified."""
    assert len(analysis_content) == 3, f"Expected 3 lines, found {len(analysis_content)}"

def test_analysis_line1_serviceaccount_name(analysis_content):
    """Verifies line 1 contains the original ServiceAccount name from deployment."""
    expected = "wrong-service-account"
    actual = analysis_content[0]
    assert actual == expected, f"Line 1 expected '{expected}', got '{actual}'"

def test_analysis_line2_missing_resource(analysis_content):
    """Verifies line 2 contains the missing resource type (alphabetically first)."""
    expected = "configmaps"
    actual = analysis_content[1]
    assert actual == expected, f"Line 2 expected '{expected}', got '{actual}'"

def test_analysis_line3_monitoring_scope(analysis_content):
    """Verifies line 3 contains the monitoring namespace scope."""
    expected = "all"
    actual = analysis_content[2]
    assert actual == expected, f"Line 3 expected '{expected}', got '{actual}'"

def test_serviceaccount_name_corrected():
    """Checks if ServiceAccount name was corrected to app-service-account."""
    sa = _load_yaml(MANIFESTS_DIR / "serviceaccount.yaml")
    expected_name = "app-service-account"
    actual_name = sa["metadata"]["name"]
    assert actual_name == expected_name, f"ServiceAccount name should be '{expected_name}', got '{actual_name}'"

def test_serviceaccount_namespace():
    """Verifies ServiceAccount is in the correct namespace."""
    sa = _load_yaml(MANIFESTS_DIR / "serviceaccount.yaml")
    expected_namespace = "prod-services"
    actual_namespace = sa["metadata"]["namespace"]
    assert actual_namespace == expected_namespace, f"ServiceAccount namespace should be '{expected_namespace}', got '{actual_namespace}'"

def test_role_has_required_resources():
    """Checks if Role includes all required resources: secrets, configmaps, serviceaccounts."""
    role = _load_yaml(MANIFESTS_DIR / "role.yaml")
    resources = set(role["rules"][0]["resources"])
    required_resources = {"secrets", "configmaps", "serviceaccounts"}
    assert required_resources.issubset(resources), f"Role must include resources {required_resources}, got {resources}"

def test_role_has_correct_verbs():
    """Verifies Role has the correct verbs: get, list, create."""
    role = _load_yaml(MANIFESTS_DIR / "role.yaml")
    verbs = set(role["rules"][0]["verbs"])
    required_verbs = {"get", "list", "create"}
    assert required_verbs.issubset(verbs), f"Role must include verbs {required_verbs}, got {verbs}"

def test_rolebinding_uses_correct_serviceaccount():
    """Checks if RoleBinding references the corrected ServiceAccount."""
    rb = _load_yaml(MANIFESTS_DIR / "rolebinding.yaml")
    expected_sa = "app-service-account"
    actual_sa = rb["subjects"][0]["name"]
    assert actual_sa == expected_sa, f"RoleBinding should reference ServiceAccount '{expected_sa}', got '{actual_sa}'"

def test_clusterrole_monitoring_resources():
    """Verifies ClusterRole includes pods and services resources for monitoring."""
    cr = _load_yaml(MANIFESTS_DIR / "clusterrole.yaml")
    resources = set(cr["rules"][0]["resources"])
    required_resources = {"pods", "services"}
    assert required_resources.issubset(resources), f"ClusterRole must include resources {required_resources}, got {resources}"

def test_clusterrolebinding_references_correct_clusterrole():
    """Checks if ClusterRoleBinding references the correct ClusterRole."""
    crb = _load_yaml(MANIFESTS_DIR / "clusterrolebinding.yaml")
    expected_role = "monitoring-clusterrole"
    actual_role = crb["roleRef"]["name"]
    assert actual_role == expected_role, f"ClusterRoleBinding should reference '{expected_role}', got '{actual_role}'"

def test_deployment_uses_correct_serviceaccount():
    """Verifies Deployment uses the corrected ServiceAccount."""
    deployment = _load_yaml(MANIFESTS_DIR / "deployment.yaml")
    expected_sa = "app-service-account"
    actual_sa = deployment["spec"]["template"]["spec"]["serviceAccountName"]
    assert actual_sa == expected_sa, f"Deployment should use ServiceAccount '{expected_sa}', got '{actual_sa}'"

def test_role_namespace_matches_serviceaccount():
    """Ensures Role is in the same namespace as the ServiceAccount."""
    role = _load_yaml(MANIFESTS_DIR / "role.yaml")
    sa = _load_yaml(MANIFESTS_DIR / "serviceaccount.yaml")
    assert role["metadata"]["namespace"] == sa["metadata"]["namespace"], "Role and ServiceAccount must be in same namespace"

def test_rolebinding_references_correct_role():
    """Verifies RoleBinding references the correct Role."""
    rb = _load_yaml(MANIFESTS_DIR / "rolebinding.yaml")
    role = _load_yaml(MANIFESTS_DIR / "role.yaml")
    expected_role = role["metadata"]["name"]
    actual_role = rb["roleRef"]["name"]
    assert actual_role == expected_role, f"RoleBinding should reference Role '{expected_role}', got '{actual_role}'"

def test_only_required_manifests_present():
    """Ensures only required manifest files exist, no extras."""
    present = {p.name for p in MANIFESTS_DIR.glob('*.yaml')}
    extra = present - REQUIRED_MANIFESTS
    missing = REQUIRED_MANIFESTS - present
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}"