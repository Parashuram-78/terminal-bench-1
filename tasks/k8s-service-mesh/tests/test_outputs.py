import base64
import subprocess
import os
import yaml
from pathlib import Path


WORKSPACE = Path("/workspace")


def test_configmap_contains_new_certificate():
    """
    Verify that cluster-b-ca-configmap.yaml contains the new cluster-a root certificate.
    
    The ConfigMap should have the updated certificate data (CN=Cluster-A-Root-Authority-2025)
    properly base64-encoded under the 'root-cert.pem' key, not the old 2024 certificate.
    """
    configmap_path = WORKSPACE / "cluster-b-ca-configmap.yaml"
    assert configmap_path.exists(), f"ConfigMap file not found at {configmap_path}"
    
    with open(configmap_path, 'r') as f:
        configmap = yaml.safe_load(f)
    
    assert configmap['kind'] == 'ConfigMap', "Resource must be a ConfigMap"
    assert configmap['metadata']['name'] == 'istio-ca-root-cert', "ConfigMap must be named istio-ca-root-cert"
    assert configmap['metadata']['namespace'] == 'istio-system', "ConfigMap must be in istio-system namespace"
    
    assert 'data' in configmap, "ConfigMap must have a 'data' section"
    assert 'root-cert.pem' in configmap['data'], "ConfigMap must have 'root-cert.pem' key"
    
    cert_data = configmap['data']['root-cert.pem']
    
    assert '-----BEGIN CERTIFICATE-----' not in cert_data, \
        "Certificate must be base64-encoded in ConfigMap, not plain PEM text"
    
    try:
        cert_pem = base64.b64decode(cert_data).decode('utf-8')
    except Exception as e:
        assert False, f"Failed to decode base64 certificate data: {e}"
    

    assert '-----BEGIN CERTIFICATE-----' in cert_pem, \
        "Decoded certificate must be valid PEM format"
    
    temp_cert = "/tmp/test_cert.pem"
    with open(temp_cert, 'w') as f:
        f.write(cert_pem)
    
    result = subprocess.run(
        ['openssl', 'x509', '-in', temp_cert, '-noout', '-subject'],
        capture_output=True, text=True
    )
    assert result.returncode == 0, "Certificate must be valid and parseable by OpenSSL"
    
    subject = result.stdout.strip()
    assert "Cluster-A-Root-Authority-2025" in subject, \
        f"Certificate must have CN=Cluster-A-Root-Authority-2025, got: {subject}"


def test_certificate_has_correct_issue_date():
    """
    Verify that the certificate in the ConfigMap was issued on or after 2025-10-01.
    
    This ensures we're using the NEW rotated certificate, not the old one from 2024.
    """
    configmap_path = WORKSPACE / "cluster-b-ca-configmap.yaml"
    
    with open(configmap_path, 'r') as f:
        configmap = yaml.safe_load(f)
    
    cert_data = configmap['data']['root-cert.pem']
    
    try:
        cert_pem = base64.b64decode(cert_data).decode('utf-8')
    except Exception as e:
        assert False, f"Failed to decode base64 certificate: {e}"
    
    temp_cert = "/tmp/test_cert_dates.pem"
    with open(temp_cert, 'w') as f:
        f.write(cert_pem)
    
    result = subprocess.run(
        ['openssl', 'x509', '-in', temp_cert, '-noout', '-startdate'],
        capture_output=True, text=True
    )
    assert result.returncode == 0, "Failed to extract certificate start date"
    
    start_date_str = result.stdout.strip()
    
    import re
    from datetime import datetime
    
    match = re.search(r'notBefore=(\w+)\s+(\d+)\s+\d+:\d+:\d+\s+(\d{4})', start_date_str)
    assert match, f"Could not parse certificate date format: {start_date_str}"
    
    month_str, day_str, year_str = match.groups()
    
    try:
        cert_date = datetime.strptime(f"{month_str} {day_str} {year_str}", "%b %d %Y")
        required_date = datetime(2025, 10, 1)
        
        assert cert_date >= required_date, \
            f"Certificate must be issued on or after 2025-10-01, got: {cert_date.strftime('%Y-%m-%d')}"
    except ValueError as e:
        assert False, f"Failed to parse certificate date: {e}"


def test_service_entry_has_correct_configuration():
    """
    Verify ServiceEntry for cluster-a services has proper DNS resolution and network labels.
    
    The ServiceEntry must define proper hosts (*.cluster-a.global), use DNS resolution,
    and include the correct network topology label (topology.istio.io/network=cluster-a).
    """
    se_path = WORKSPACE / "service-entry-cluster-a.yaml"
    assert se_path.exists(), f"ServiceEntry file not found at {se_path}"
    
    with open(se_path, 'r') as f:
        se = yaml.safe_load(f)
    
    assert se['kind'] == 'ServiceEntry', "Resource must be a ServiceEntry"
    assert se['metadata']['name'] == 'cluster-a-services', "ServiceEntry must be named cluster-a-services"
    assert se['metadata']['namespace'] == 'istio-system', "ServiceEntry must be in istio-system namespace"
    
    spec = se['spec']
    
    assert 'hosts' in spec, "ServiceEntry must have 'hosts' field"
    assert '*.cluster-a.global' in spec['hosts'], "ServiceEntry must include '*.cluster-a.global' in hosts"
    
    assert 'resolution' in spec, "ServiceEntry must have 'resolution' field"
    assert spec['resolution'] in ['DNS', 'STATIC'], \
        f"ServiceEntry resolution must be DNS or STATIC for proper multi-cluster routing, got: {spec.get('resolution')}"

    assert 'endpoints' in spec, "ServiceEntry must have 'endpoints' field"
    assert len(spec['endpoints']) > 0, "ServiceEntry must have at least one endpoint"
    
    endpoint = spec['endpoints'][0]
    
    assert 'address' in endpoint, "Endpoint must have an 'address' field"
    address = endpoint['address']
    assert isinstance(address, str) and len(address) > 0, \
        f"Endpoint address must be a non-empty string, got: {address}"
    
    import re
    ip_pattern = r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'
    hostname_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
    
    is_valid_address = re.match(ip_pattern, address) or re.match(hostname_pattern, address)
    assert is_valid_address, \
        f"Endpoint address must be a valid IP address or hostname, got: {address}"
    
    assert 'labels' in endpoint, "Endpoint must have labels"
    assert 'topology.istio.io/network' in endpoint['labels'], \
        "Endpoint must have topology.istio.io/network label"
    assert endpoint['labels']['topology.istio.io/network'] == 'cluster-a', \
        f"Network label must be 'cluster-a', got: {endpoint['labels']['topology.istio.io/network']}"


def test_service_entry_has_valid_ports():
    """
    Verify ServiceEntry defines proper ports for cross-cluster communication.
    
    Must include HTTPS port 443 and define proper endpoint port mappings for secure traffic.
    """
    se_path = WORKSPACE / "service-entry-cluster-a.yaml"
    
    with open(se_path, 'r') as f:
        se = yaml.safe_load(f)
    
    spec = se['spec']
    
 
    assert 'ports' in spec, "ServiceEntry must have 'ports' field"
    assert len(spec['ports']) > 0, "ServiceEntry must define at least one port"
    
    https_port = None
    for port in spec['ports']:
        if port.get('protocol') == 'HTTPS' or port.get('number') == 443:
            https_port = port
            break
    
    assert https_port is not None, "ServiceEntry must include HTTPS port (443) for secure cross-cluster traffic"
    assert https_port['number'] == 443, "HTTPS port number must be 443"

    endpoint = spec['endpoints'][0]
    assert 'ports' in endpoint, "Endpoint must have port mappings"


def test_peer_authentication_enforces_strict_mtls():
    """
    Verify PeerAuthentication policy enforces STRICT mTLS mode for secure communication.
    
    The policy must be in istio-system namespace with STRICT mTLS mode to ensure
    all cross-cluster traffic is mutually authenticated.
    """
    pa_path = WORKSPACE / "peer-authentication.yaml"
    assert pa_path.exists(), f"PeerAuthentication file not found at {pa_path}"
    
    with open(pa_path, 'r') as f:
        pa = yaml.safe_load(f)
    
    assert pa['kind'] == 'PeerAuthentication', "Resource must be a PeerAuthentication"
    assert pa['metadata']['namespace'] == 'istio-system', \
        "PeerAuthentication must be in istio-system namespace for cluster-wide policy"
    
    spec = pa['spec']
    
    assert 'mtls' in spec, "PeerAuthentication must have 'mtls' field"
    assert 'mode' in spec['mtls'], "PeerAuthentication mtls must have 'mode' field"
    assert spec['mtls']['mode'] == 'STRICT', \
        f"PeerAuthentication mTLS mode must be STRICT for secure cross-cluster communication, got: {spec['mtls']['mode']}"


def test_peer_authentication_is_cluster_wide():
    """
    Verify PeerAuthentication applies cluster-wide (no workload selector).
    
    For proper mesh-wide mTLS enforcement, the policy should not have a workloadSelector,
    making it apply to all workloads in the namespace.
    """
    pa_path = WORKSPACE / "peer-authentication.yaml"
    
    with open(pa_path, 'r') as f:
        pa = yaml.safe_load(f)
    
    spec = pa.get('spec', {})
    
    assert 'workloadSelector' not in spec or spec.get('workloadSelector') is None or len(spec.get('workloadSelector', {})) == 0, \
        "PeerAuthentication should not have a workloadSelector to apply cluster-wide"


def test_certificate_matches_cluster_a_root():
    """
    Verify that the certificate in ConfigMap matches the provided cluster-a-root.pem file.
    
    This ensures the agent correctly synchronized the new cluster-a certificate into
    cluster-b's trust bundle ConfigMap.
    """
    source_cert_path = WORKSPACE / "cluster-a-root.pem"
    assert source_cert_path.exists(), f"Source certificate not found at {source_cert_path}"
    
    with open(source_cert_path, 'r') as f:
        source_cert = f.read().strip()
    
    configmap_path = WORKSPACE / "cluster-b-ca-configmap.yaml"
    with open(configmap_path, 'r') as f:
        configmap = yaml.safe_load(f)
    
    cert_data = configmap['data']['root-cert.pem']
    
    try:
        configmap_cert = base64.b64decode(cert_data).decode('utf-8').strip()
    except Exception as e:
        assert False, f"Failed to decode base64 certificate from ConfigMap: {e}"
    
    source_normalized = source_cert.replace('\r\n', '\n').replace(' ', '')
    configmap_normalized = configmap_cert.replace('\r\n', '\n').replace(' ', '')
    
    assert source_normalized == configmap_normalized, \
        "Certificate in ConfigMap must match the cluster-a-root.pem file"


def test_destination_rule_enforces_istio_mutual_tls():
    """
    Verify DestinationRule configures ISTIO_MUTUAL TLS for cluster-a services.
    
    The DestinationRule must target cluster-a services and configure trafficPolicy
    with ISTIO_MUTUAL TLS mode to ensure proper mTLS between clusters.
    """
    dr_path = WORKSPACE / "destination-rule-cluster-a.yaml"
    assert dr_path.exists(), f"DestinationRule file not found at {dr_path}"
    
    with open(dr_path, 'r') as f:
        dr = yaml.safe_load(f)
    
    assert dr['kind'] == 'DestinationRule', "Resource must be a DestinationRule"
    assert dr['metadata']['name'] == 'cluster-a-mtls', "DestinationRule must be named cluster-a-mtls"
    assert dr['metadata']['namespace'] == 'istio-system', \
        "DestinationRule must be in istio-system namespace"
    
    spec = dr['spec']
    
    assert 'host' in spec, "DestinationRule must have 'host' field"
    assert '*.cluster-a.global' in spec['host'], \
        f"DestinationRule must target '*.cluster-a.global', got: {spec['host']}"
    
    assert 'trafficPolicy' in spec, "DestinationRule must have 'trafficPolicy' field"
    traffic_policy = spec['trafficPolicy']
    
    assert 'tls' in traffic_policy, "trafficPolicy must have 'tls' field"
    tls = traffic_policy['tls']
    
    assert 'mode' in tls, "TLS configuration must have 'mode' field"
    assert tls['mode'] == 'ISTIO_MUTUAL', \
        f"TLS mode must be 'ISTIO_MUTUAL' for mesh mTLS, got: {tls['mode']}"


def test_destination_rule_has_subset_definitions():
    """
    Verify DestinationRule has proper subset definitions for load balancing.
    
    For multi-endpoint cross-cluster traffic, the DestinationRule should define
    subsets to enable proper load balancing and traffic splitting across endpoints.
    """
    dr_path = WORKSPACE / "destination-rule-cluster-a.yaml"
    
    with open(dr_path, 'r') as f:
        dr = yaml.safe_load(f)
    
    spec = dr['spec']
    
    # Check if subsets are defined when load balancing is configured
    traffic_policy = spec.get('trafficPolicy', {})
    has_load_balancer = 'loadBalancer' in traffic_policy
    
    if has_load_balancer:
        # If load balancing is configured, subsets should be defined
        assert 'subsets' in spec, \
            "DestinationRule must have 'subsets' field when load balancing is configured"
        
        subsets = spec['subsets']
        assert isinstance(subsets, list), "subsets must be a list"
        assert len(subsets) > 0, "At least one subset must be defined for load balancing"
        
        # Validate each subset has required fields
        for idx, subset in enumerate(subsets):
            assert 'name' in subset, f"Subset {idx} must have a 'name' field"
            assert 'labels' in subset, f"Subset {idx} must have 'labels' field for endpoint selection"
            assert isinstance(subset['labels'], dict), \
                f"Subset {idx} labels must be a dictionary"


def test_all_yaml_files_are_valid():
    """
    Verify all YAML manifest files are syntactically valid and parseable.
    
    This ensures there are no syntax errors, indentation issues, or structural problems
    in any of the Kubernetes/Istio resource definitions.
    """
    yaml_files = [
        WORKSPACE / "cluster-b-ca-configmap.yaml",
        WORKSPACE / "service-entry-cluster-a.yaml",
        WORKSPACE / "peer-authentication.yaml",
        WORKSPACE / "destination-rule-cluster-a.yaml"
    ]
    
    for yaml_file in yaml_files:
        assert yaml_file.exists(), f"Required file not found: {yaml_file}"
        
        try:
            with open(yaml_file, 'r') as f:
                doc = yaml.safe_load(f)
            
            assert doc is not None, f"File {yaml_file} is empty or invalid"
            assert isinstance(doc, dict), f"File {yaml_file} must contain a YAML document"
            assert 'apiVersion' in doc, f"File {yaml_file} must have apiVersion field"
            assert 'kind' in doc, f"File {yaml_file} must have kind field"
            assert 'metadata' in doc, f"File {yaml_file} must have metadata field"
            
        except yaml.YAMLError as e:
            assert False, f"YAML syntax error in {yaml_file}: {e}"
        except Exception as e:
            assert False, f"Error parsing {yaml_file}: {e}"
