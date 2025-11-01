from pathlib import Path
import yaml

MANIFESTS = Path("manifests")
REQUIRED_MANIFESTS = {
    'coredns-deployment.yaml',
    'frontend-deployment.yaml',
    'backend-deployment.yaml',
    'backend-svc.yaml',
    'networkpolicy.yaml'
}

def _load(path):
    with open(path) as f:
        return yaml.safe_load(f)

def test_coredns_deployment_replica_and_image():
    """CoreDNS deployment must have replicas >= 1 and use a coredns image."""
    doc = _load(MANIFESTS / 'coredns-deployment.yaml')
    assert doc['metadata']['name'] == 'coredns'
    assert int(doc['spec'].get('replicas', 0)) >= 1
    image = doc['spec']['template']['spec']['containers'][0]['image']
    assert 'coredns' in image

def test_frontend_dns_policy():
    """Frontend deployment must be in prod-web namespace and use ClusterFirst DNS policy."""
    doc = _load(MANIFESTS / 'frontend-deployment.yaml')
    assert doc['metadata']['namespace'] == 'prod-web'
    dns = doc['spec']['template']['spec'].get('dnsPolicy')
    assert dns == 'ClusterFirst'

def test_backend_service_name_and_namespace():
    """Backend Service must be named backend-svc in prod-api namespace and expose port 80."""
    doc = _load(MANIFESTS / 'backend-svc.yaml')
    assert doc['metadata']['name'] == 'backend-svc'
    assert doc['metadata'].get('namespace') == 'prod-api'
    ports = doc['spec'].get('ports', [])
    assert any(int(p.get('port')) == 80 for p in ports)

def test_backend_service_selector_matches_deployment_label():
    """Backend Service selector.app must match backend Deployment metadata.labels.app."""
    svc = _load(MANIFESTS / 'backend-svc.yaml')
    dep = _load(MANIFESTS / 'backend-deployment.yaml')
    svc_selector = svc['spec'].get('selector', {}).get('app')
    dep_label = dep['metadata'].get('labels', {}).get('app')
    assert svc_selector == dep_label

def test_backend_deployment_namespace_and_label():
    """Backend Deployment must be in prod-api namespace and have label app=backend."""
    dep = _load(MANIFESTS / 'backend-deployment.yaml')
    assert dep['metadata'].get('namespace') == 'prod-api'
    assert dep['metadata'].get('labels', {}).get('app') == 'backend'

def test_backend_deployment_pod_template_labels():
    """Backend Deployment pod template must have label app=backend for Service selector matching."""
    dep = _load(MANIFESTS / 'backend-deployment.yaml')
    pod_labels = dep['spec']['template']['metadata'].get('labels', {})
    assert pod_labels.get('app') == 'backend', "Pod template must have label app=backend"

def test_networkpolicy_allows_dns():
    """NetworkPolicy must allow DNS (TCP/UDP port 53) to CoreDNS in kube-system and dns-debug in debug namespace."""
    np = _load(MANIFESTS / 'networkpolicy.yaml')
    egress = np['spec'].get('egress', [])
    assert len(egress) >= 1, "NetworkPolicy must have at least one egress rule"
    
    ports = egress[0].get('ports', [])
    port_numbers = {p.get('port') for p in ports}
    assert 53 in port_numbers or '53' in port_numbers, "NetworkPolicy must allow port 53"

    to = egress[0].get('to', [])
    
    assert any(
        t.get('namespaceSelector', {}).get('matchLabels', {}).get('kubernetes.io/metadata.name') == 'kube-system' and
        t.get('podSelector', {}).get('matchLabels', {}).get('app') == 'coredns'
        for t in to
    ), "NetworkPolicy must allow egress to CoreDNS pods (app=coredns) in kube-system namespace"
    
    assert any(
        t.get('namespaceSelector', {}).get('matchLabels', {}).get('kubernetes.io/metadata.name') == 'debug' and
        t.get('podSelector', {}).get('matchLabels', {}).get('app') == 'dns-debug'
        for t in to
    ), "NetworkPolicy must allow egress to dns-debug pods (app=dns-debug) in debug namespace"

def test_networkpolicy_namespace():
    """NetworkPolicy must be in prod-web namespace to apply to pods there."""
    np = _load(MANIFESTS / 'networkpolicy.yaml')
    np_namespace = np.get('metadata', {}).get('namespace')
    assert np_namespace == 'prod-web', f"NetworkPolicy must be in 'prod-web' namespace, found '{np_namespace}'"

def test_only_required_manifests_present():
    """Verify that only required manifest files exist, no extras."""
    present = {p.name for p in MANIFESTS.glob('*.yaml')}
    extra = present - REQUIRED_MANIFESTS
    missing = REQUIRED_MANIFESTS - present
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}"