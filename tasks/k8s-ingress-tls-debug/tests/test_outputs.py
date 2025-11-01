import os
import pytest
import yaml
from pathlib import Path

WORKSPACE = Path("/workspace")
MANIFESTS_DIR = WORKSPACE / "manifests"
ANALYSIS_FILE = WORKSPACE / "ingress_analysis.txt"

REQUIRED_MANIFESTS = {
    'ingress.yaml',
    'service-frontend.yaml',
    'service-api.yaml', 
    'tls-secret.yaml',
    'deployment-frontend.yaml',
    'deployment-api.yaml'
}

def _load_yaml(path):
    """Loads YAML file and returns parsed content."""
    with open(path, 'r') as f:
        return yaml.safe_load(f)

@pytest.fixture(scope="module")
def analysis_content():
    """Loads and provides ingress_analysis.txt content as a list of lines."""
    if not ANALYSIS_FILE.exists():
        pytest.fail(f"{ANALYSIS_FILE} not found")
    with open(ANALYSIS_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    return lines

def test_analysis_file_exists():
    """Verifies that the required analysis file was created."""
    assert ANALYSIS_FILE.exists(), f"File '{ANALYSIS_FILE}' not found"

def test_analysis_has_correct_line_count(analysis_content):
    """Checks that analysis file contains exactly 4 lines as specified."""
    assert len(analysis_content) == 4, f"Expected 4 lines, found {len(analysis_content)}"

def test_analysis_line1_original_tls_secret(analysis_content):
    """Verifies line 1 contains the original (incorrect) TLS secret name."""
    expected = "wrong-tls-secret"
    actual = analysis_content[0]
    assert actual == expected, f"Line 1 expected '{expected}', got '{actual}'"

def test_analysis_line2_api_service_name(analysis_content):
    """Verifies line 2 contains the service name for /api path."""
    expected = "api-service"
    actual = analysis_content[1]
    assert actual == expected, f"Line 2 expected '{expected}', got '{actual}'"

def test_analysis_line3_frontend_port(analysis_content):
    """Verifies line 3 contains the correct frontend service port."""
    expected = "80"
    actual = analysis_content[2]
    assert actual == expected, f"Line 3 expected '{expected}', got '{actual}'"

def test_analysis_line4_hostname(analysis_content):
    """Verifies line 4 contains the hostname from Ingress rules."""
    expected = "app.example.com"
    actual = analysis_content[3]
    assert actual == expected, f"Line 4 expected '{expected}', got '{actual}'"

def test_tls_secret_name_corrected():
    """Checks if TLS secret name was corrected to app-tls-cert."""
    secret = _load_yaml(MANIFESTS_DIR / "tls-secret.yaml")
    expected_name = "app-tls-cert"
    actual_name = secret["metadata"]["name"]
    assert actual_name == expected_name, f"TLS secret name should be '{expected_name}', got '{actual_name}'"

def test_tls_secret_has_certificate_data():
    """Verifies TLS secret contains valid base64-encoded certificate data."""
    import base64
    secret = _load_yaml(MANIFESTS_DIR / "tls-secret.yaml")
    assert "tls.crt" in secret["data"], "TLS secret must contain tls.crt"
    assert "tls.key" in secret["data"], "TLS secret must contain tls.key"
    
    # Verify certificate data is not the original broken data
    assert secret["data"]["tls.crt"] != "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0t", "Certificate data should be updated"
    
    # Verify certificate data is valid base64
    try:
        cert_data = base64.b64decode(secret["data"]["tls.crt"])
        # Verify it contains certificate markers
        cert_text = cert_data.decode('utf-8')
        assert "-----BEGIN CERTIFICATE-----" in cert_text, "Certificate must contain BEGIN CERTIFICATE marker"
        assert "-----END CERTIFICATE-----" in cert_text, "Certificate must contain END CERTIFICATE marker"
    except Exception as e:
        pytest.fail(f"Certificate data is not valid base64 or PEM format: {e}")

def test_ingress_references_correct_tls_secret():
    """Checks if Ingress references the corrected TLS secret."""
    ingress = _load_yaml(MANIFESTS_DIR / "ingress.yaml")
    expected_secret = "app-tls-cert"
    actual_secret = ingress["spec"]["tls"][0]["secretName"]
    assert actual_secret == expected_secret, f"Ingress should reference TLS secret '{expected_secret}', got '{actual_secret}'"

def test_ingress_frontend_service_routing():
    """Verifies Ingress routes root path to frontend service."""
    ingress = _load_yaml(MANIFESTS_DIR / "ingress.yaml")
    root_path = next((path for path in ingress["spec"]["rules"][0]["http"]["paths"] if path["path"] == "/"), None)
    assert root_path is not None, "Ingress must have root path '/'"
    expected_service = "frontend-service"
    actual_service = root_path["backend"]["service"]["name"]
    assert actual_service == expected_service, f"Root path should route to '{expected_service}', got '{actual_service}'"

def test_ingress_api_service_routing():
    """Verifies Ingress routes /api path to api service."""
    ingress = _load_yaml(MANIFESTS_DIR / "ingress.yaml")
    api_path = next((path for path in ingress["spec"]["rules"][0]["http"]["paths"] if path["path"] == "/api"), None)
    assert api_path is not None, "Ingress must have API path '/api'"
    expected_service = "api-service"
    actual_service = api_path["backend"]["service"]["name"]
    assert actual_service == expected_service, f"API path should route to '{expected_service}', got '{actual_service}'"

def test_frontend_service_port_corrected():
    """Checks if frontend service exposes port 80."""
    service = _load_yaml(MANIFESTS_DIR / "service-frontend.yaml")
    expected_port = 80
    actual_port = service["spec"]["ports"][0]["port"]
    assert actual_port == expected_port, f"Frontend service should expose port {expected_port}, got {actual_port}"

def test_frontend_service_target_port():
    """Verifies frontend service targets port 8080 as specified in task requirements."""
    service = _load_yaml(MANIFESTS_DIR / "service-frontend.yaml")
    expected_target_port = 8080
    actual_target_port = service["spec"]["ports"][0]["targetPort"]
    assert actual_target_port == expected_target_port, f"Frontend service should target port {expected_target_port}, got {actual_target_port}"

def test_api_service_port_corrected():
    """Checks if API service exposes port 80."""
    service = _load_yaml(MANIFESTS_DIR / "service-api.yaml")
    expected_port = 80
    actual_port = service["spec"]["ports"][0]["port"]
    assert actual_port == expected_port, f"API service should expose port {expected_port}, got {actual_port}"

def test_api_service_target_port():
    """Verifies API service targets port 3000 as specified in task requirements."""
    service = _load_yaml(MANIFESTS_DIR / "service-api.yaml")
    expected_target_port = 3000
    actual_target_port = service["spec"]["ports"][0]["targetPort"]
    assert actual_target_port == expected_target_port, f"API service should target port {expected_target_port}, got {actual_target_port}"

def test_ingress_backend_ports_match_services():
    """Verifies Ingress backend ports match service ports."""
    ingress = _load_yaml(MANIFESTS_DIR / "ingress.yaml")
    for path in ingress["spec"]["rules"][0]["http"]["paths"]:
        backend_port = path["backend"]["service"]["port"]["number"]
        assert backend_port == 80, f"Ingress backend port should be 80, got {backend_port}"

def test_deployment_labels_match_service_selectors():
    """Verifies deployment labels match their corresponding service selectors."""
    frontend_service = _load_yaml(MANIFESTS_DIR / "service-frontend.yaml")
    frontend_deployment = _load_yaml(MANIFESTS_DIR / "deployment-frontend.yaml")
    
    service_selector = frontend_service["spec"]["selector"]
    deployment_labels = frontend_deployment["spec"]["template"]["metadata"]["labels"]
    
    for key, value in service_selector.items():
        assert key in deployment_labels, f"Deployment missing label key '{key}'"
        assert deployment_labels[key] == value, f"Deployment label '{key}' should be '{value}', got '{deployment_labels[key]}'"

def test_only_required_manifests_present():
    """Ensures only required manifest files exist, no extras."""
    present = {p.name for p in MANIFESTS_DIR.glob('*.yaml')}
    extra = present - REQUIRED_MANIFESTS
    missing = REQUIRED_MANIFESTS - present
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}"
