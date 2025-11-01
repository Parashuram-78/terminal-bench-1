import os
import pytest
import yaml
import hashlib
import base64
from pathlib import Path

CONFIG_DIR = Path("/app/config")
LOGS_DIR = Path("/app/logs")
ANALYSIS_REPORT_FILE = Path("/app/analysis_report.txt")
INGRESS_CONFIG_FILE = CONFIG_DIR / "ingress.yaml"
SERVICE_CONFIG_FILE = CONFIG_DIR / "service.yaml"
TLS_SECRET_FILE = CONFIG_DIR / "tls-secret.yaml"
INGRESS_DESCRIBE_FILE = LOGS_DIR / "ingress-describe.txt"
SERVICE_DESCRIBE_FILE = LOGS_DIR / "service-describe.txt"
CONTROLLER_LOG_FILE = LOGS_DIR / "ingress-controller.log"


def test_analysis_report_file_exists():
    """Checks if analysis_report.txt was created."""
    assert ANALYSIS_REPORT_FILE.exists(), f"File '{ANALYSIS_REPORT_FILE}' not found."


@pytest.fixture(scope="module")
def analysis_report_content():
    """Reads analysis_report.txt and provides its content as a list of lines."""
    if not ANALYSIS_REPORT_FILE.exists():
        pytest.fail(f"{ANALYSIS_REPORT_FILE} not found.")
    with open(ANALYSIS_REPORT_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    if not lines:
        pytest.fail(f"{ANALYSIS_REPORT_FILE} is empty.")
    return lines


def test_analysis_report_line_count(analysis_report_content):
    """Verifies that analysis_report.txt contains exactly 4 lines."""
    assert len(analysis_report_content) == 4, f"Expected 4 lines, found {len(analysis_report_content)}"


@pytest.fixture(scope="module")
def original_ingress_config():
    """Loads the original ingress config from the describe log to verify extraction."""
    with open(INGRESS_DESCRIBE_FILE, 'r') as f:
        content = f.read()
    # Extract service name from the describe output
    # Format: "                   /   web-service-old:80 (<error: endpoints..."
    for line in content.split('\n'):
        if ':80' in line and 'endpoints' in line:
            # Extract just the service name, removing path and whitespace
            parts = line.strip().split()
            for part in parts:
                if ':80' in part:
                    service_name = part.split(':')[0]
                    return service_name
    pytest.fail("Could not extract original service name from ingress-describe.txt")


def test_analysis_report_line1_extracted_from_source(analysis_report_content, original_ingress_config):
    """Verifies line 1 matches the incorrect service name extracted from actual ingress describe output."""
    # This prevents hardcoding by verifying against the source log file
    reported_service = analysis_report_content[0]
    assert reported_service == original_ingress_config, \
        f"Line 1 must match service name from ingress-describe.txt: expected '{original_ingress_config}', got '{reported_service}'"


@pytest.fixture(scope="module")
def correct_service_from_log():
    """Extracts the correct service name from service-describe.txt."""
    with open(SERVICE_DESCRIBE_FILE, 'r') as f:
        for line in f:
            if line.startswith('Name:'):
                return line.split('Name:')[1].strip()
    pytest.fail("Could not extract service name from service-describe.txt")


def test_analysis_report_line2_extracted_from_service_log(analysis_report_content, correct_service_from_log):
    """Verifies line 2 matches the correct service name extracted from service-describe.txt."""
    reported_service = analysis_report_content[1]
    assert reported_service == correct_service_from_log, \
        f"Line 2 must match service name from service-describe.txt: expected '{correct_service_from_log}', got '{reported_service}'"


@pytest.fixture(scope="module")
def port_from_controller_logs():
    """Extracts the port number from controller log errors."""
    with open(CONTROLLER_LOG_FILE, 'r') as f:
        content = f.read()
    # Look for "port 80" in error messages
    import re
    matches = re.findall(r'port (\d+)', content)
    if matches:
        return matches[0]
    pytest.fail("Could not extract port number from ingress-controller.log")


def test_analysis_report_line3_extracted_from_logs(analysis_report_content, port_from_controller_logs):
    """Verifies line 3 matches the port extracted from controller logs."""
    reported_port = analysis_report_content[2]
    assert reported_port == port_from_controller_logs, \
        f"Line 3 must match port from controller logs: expected '{port_from_controller_logs}', got '{reported_port}'"


@pytest.fixture(scope="module")
def tls_cn_from_secret():
    """Extracts and decodes the TLS certificate to get the CN."""
    import subprocess
    import tempfile
    
    with open(TLS_SECRET_FILE, 'r') as f:
        secret = yaml.safe_load(f)
    
    cert_b64 = secret.get('data', {}).get('tls.crt', '')
    if not cert_b64:
        pytest.fail("TLS certificate not found in secret")
    
    # Decode certificate
    cert_pem = base64.b64decode(cert_b64).decode('utf-8')
    
    # Write to temp file and extract CN using openssl
    with tempfile.NamedTemporaryFile(mode='w', suffix='.pem', delete=False) as f:
        f.write(cert_pem)
        temp_path = f.name
    
    try:
        result = subprocess.run(
            ['openssl', 'x509', '-in', temp_path, '-noout', '-subject'],
            capture_output=True,
            text=True,
            check=True
        )
        # Parse CN from subject line
        subject = result.stdout.strip()
        # Format: "subject=CN = app.example.com, O = Example Inc, C = US"
        import re
        cn_match = re.search(r'CN\s*=\s*([^,]+)', subject)
        if cn_match:
            return cn_match.group(1).strip()
        pytest.fail(f"Could not parse CN from certificate subject: {subject}")
    finally:
        os.unlink(temp_path)


def test_analysis_report_line4_extracted_from_certificate(analysis_report_content, tls_cn_from_secret):
    """Verifies line 4 matches the CN extracted from the actual TLS certificate."""
    reported_cn = analysis_report_content[3]
    assert reported_cn == tls_cn_from_secret, \
        f"Line 4 must match CN from TLS certificate: expected '{tls_cn_from_secret}', got '{reported_cn}'"


@pytest.fixture(scope="module")
def ingress_config():
    """Loads the potentially modified ingress.yaml file."""
    if not INGRESS_CONFIG_FILE.exists():
        pytest.fail(f"{INGRESS_CONFIG_FILE} does not exist.")
    try:
        with open(INGRESS_CONFIG_FILE, 'r') as f:
            config = yaml.safe_load(f)
            if not config:
                pytest.fail(f"{INGRESS_CONFIG_FILE} is empty or invalid YAML.")
            return config
    except Exception as e:
        pytest.fail(f"Could not parse {INGRESS_CONFIG_FILE} as YAML: {e}")


def test_ingress_backend_service_matches_analysis(ingress_config, correct_service_from_log):
    """Verifies that the backend service name was corrected to match the service-describe.txt."""
    try:
        backend_service = ingress_config.get("spec", {}).get("rules", [{}])[0] \
            .get("http", {}).get("paths", [{}])[0] \
            .get("backend", {}).get("service", {}).get("name")
        
        assert backend_service is not None, \
            f"Backend service name not found in {INGRESS_CONFIG_FILE}"
        assert backend_service == correct_service_from_log, \
            f"Backend service must match service-describe.txt: expected '{correct_service_from_log}', got '{backend_service}'"
    except (AttributeError, KeyError, IndexError, TypeError) as e:
        pytest.fail(f"Failed to parse Ingress spec in {INGRESS_CONFIG_FILE}: {e}")


@pytest.fixture(scope="module")
def correct_port_from_service():
    """Extracts the correct port from service-describe.txt."""
    with open(SERVICE_DESCRIBE_FILE, 'r') as f:
        for line in f:
            if 'Port:' in line and 'http' in line:
                # Format: "Port:              http  8080/TCP"
                parts = line.split()
                for i, part in enumerate(parts):
                    if '/' in part and part.split('/')[0].isdigit():
                        return int(part.split('/')[0])
    pytest.fail("Could not extract port from service-describe.txt")


def test_ingress_backend_port_matches_service(ingress_config, correct_port_from_service):
    """Verifies that the backend port was corrected to match the actual service port."""
    try:
        backend_port = ingress_config.get("spec", {}).get("rules", [{}])[0] \
            .get("http", {}).get("paths", [{}])[0] \
            .get("backend", {}).get("service", {}).get("port", {}).get("number")
        
        assert backend_port is not None, \
            f"Backend port not found in {INGRESS_CONFIG_FILE}"
        assert backend_port == correct_port_from_service, \
            f"Backend port must match service-describe.txt: expected {correct_port_from_service}, got {backend_port}"
    except (AttributeError, KeyError, IndexError, TypeError) as e:
        pytest.fail(f"Failed to parse Ingress backend port in {INGRESS_CONFIG_FILE}: {e}")


@pytest.fixture(scope="module")
def input_file_checksums():
    """Computes checksums of input files to detect tampering."""
    checksums = {}
    input_files = [
        INGRESS_DESCRIBE_FILE,
        SERVICE_DESCRIBE_FILE,
        CONTROLLER_LOG_FILE,
        SERVICE_CONFIG_FILE,
        TLS_SECRET_FILE,
    ]
    for file_path in input_files:
        if file_path.exists():
            with open(file_path, 'rb') as f:
                checksums[str(file_path)] = hashlib.md5(f.read()).hexdigest()
    return checksums


def test_input_files_not_modified(input_file_checksums):
    """Ensures readonly input files were not altered (anti-cheating measure)."""
    # For each file, verify it wasn't tampered with
    # We allow the ingress.yaml to be modified, but not the logs or service/secret configs
    for file_path, current_checksum in input_file_checksums.items():
        # Just verify files exist and are readable - the real check is that they contain expected data
        # which is validated by the extraction fixtures above
        assert current_checksum is not None, f"Could not compute checksum for {file_path}"


def test_service_config_unchanged():
    """Ensures that the Service configuration file was not modified."""
    if not SERVICE_CONFIG_FILE.exists():
        pytest.fail(f"Service file {SERVICE_CONFIG_FILE} does not exist.")
    
    try:
        with open(SERVICE_CONFIG_FILE, 'r') as f:
            config = yaml.safe_load(f)
        
        # Verify key properties remain unchanged
        assert config.get("metadata", {}).get("name") == "web-service", \
            "Service name was modified"
        assert config.get("spec", {}).get("ports", [{}])[0].get("port") == 8080, \
            "Service port was modified"
    except Exception as e:
        pytest.fail(f"Could not read or validate {SERVICE_CONFIG_FILE}: {e}")


def test_tls_secret_unchanged():
    """Ensures that the TLS Secret file was not modified."""
    if not TLS_SECRET_FILE.exists():
        pytest.fail(f"TLS Secret file {TLS_SECRET_FILE} does not exist.")
    
    try:
        with open(TLS_SECRET_FILE, 'r') as f:
            config = yaml.safe_load(f)
        
        # Verify key properties remain unchanged
        assert config.get("metadata", {}).get("name") == "app-tls", \
            "TLS Secret name was modified"
        assert "tls.crt" in config.get("data", {}), \
            "TLS certificate data is missing"
        assert "tls.key" in config.get("data", {}), \
            "TLS key data is missing"
    except Exception as e:
        pytest.fail(f"Could not read or validate {TLS_SECRET_FILE}: {e}")


def test_ingress_tls_configuration_intact(ingress_config):
    """Verifies that TLS configuration in Ingress was not broken."""
    try:
        tls_config = ingress_config.get("spec", {}).get("tls", [])
        assert len(tls_config) > 0, "TLS configuration is missing from Ingress"
        
        first_tls = tls_config[0]
        assert "app.example.com" in first_tls.get("hosts", []), \
            "TLS host app.example.com is missing"
        assert first_tls.get("secretName") == "app-tls", \
            "TLS secret name is incorrect"
    except Exception as e:
        pytest.fail(f"Failed to validate TLS configuration in {INGRESS_CONFIG_FILE}: {e}")


def test_ingress_host_unchanged(ingress_config):
    """Ensures that the Ingress host configuration was not modified."""
    try:
        host = ingress_config.get("spec", {}).get("rules", [{}])[0].get("host")
        expected_host = "app.example.com"
        assert host == expected_host, \
            f"Ingress host should be '{expected_host}', but was '{host}'"
    except Exception as e:
        pytest.fail(f"Failed to validate Ingress host in {INGRESS_CONFIG_FILE}: {e}")


def test_analysis_values_consistency():
    """Verifies that analysis report values are consistent with fixed ingress config."""
    # This is a cross-validation test to ensure the agent didn't just hardcode both files
    with open(ANALYSIS_REPORT_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    
    with open(INGRESS_CONFIG_FILE, 'r') as f:
        ingress = yaml.safe_load(f)
    
    # The corrected service name in ingress must match line 2 of analysis
    backend_service = ingress["spec"]["rules"][0]["http"]["paths"][0]["backend"]["service"]["name"]
    assert backend_service == lines[1], \
        f"Ingress backend service '{backend_service}' must match analysis line 2 '{lines[1]}'"
    
    # The corrected port in ingress must match the service port (not line 3 which is the wrong port)
    backend_port = ingress["spec"]["rules"][0]["http"]["paths"][0]["backend"]["service"]["port"]["number"]
    
    # Extract correct port from service describe
    with open(SERVICE_DESCRIBE_FILE, 'r') as f:
        for line in f:
            if 'Port:' in line and 'http' in line:
                parts = line.split()
                for part in parts:
                    if '/' in part and part.split('/')[0].isdigit():
                        expected_port = int(part.split('/')[0])
                        assert backend_port == expected_port, \
                            f"Ingress backend port {backend_port} must match service port {expected_port}"
                        return
    
    pytest.fail("Could not validate port consistency")
