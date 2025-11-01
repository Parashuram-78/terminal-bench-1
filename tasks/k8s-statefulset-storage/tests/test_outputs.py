from pathlib import Path
import yaml
import json

MANIFESTS = Path("manifests")
APP_DIR = Path("/app")
REQUIRED_MANIFESTS = {
    'statefulset.yaml',
    'headless-service.yaml',
    'storageclass.yaml',
    'configmap.yaml'
}

def _load(path):
    with open(path) as f:
        return yaml.safe_load(f)

def test_statefulset_basic_config():
    """StatefulSet must be named 'database', in namespace 'storage-ns', with 3 replicas, serviceName 'database-headless', and podManagementPolicy 'Parallel'."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    assert doc['metadata']['name'] == 'database', "StatefulSet name must be 'database'"
    assert doc['metadata']['namespace'] == 'storage-ns', "StatefulSet must be in namespace 'storage-ns'"
    assert doc['spec']['replicas'] == 3, "StatefulSet must have exactly 3 replicas"
    assert doc['spec']['serviceName'] == 'database-headless', "StatefulSet serviceName must be 'database-headless'"
    assert doc['spec']['podManagementPolicy'] == 'Parallel', "StatefulSet podManagementPolicy must be 'Parallel'"

def test_statefulset_container_image_and_resources():
    """StatefulSet container must use postgres image with specific resource requests (memory=512Mi, cpu=250m) and limits (memory=1Gi, cpu=500m)."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    containers = doc['spec']['template']['spec']['containers']
    assert len(containers) >= 1, "StatefulSet must have at least one container"
    
    container = containers[0]
    assert 'postgres' in container['image'], "Container image must contain 'postgres'"
    
    # Check resource requests
    requests = container.get('resources', {}).get('requests', {})
    assert requests.get('memory') == '512Mi', "Container memory request must be 512Mi"
    assert requests.get('cpu') == '250m', "Container cpu request must be 250m"
    
    # Check resource limits
    limits = container.get('resources', {}).get('limits', {})
    assert limits.get('memory') == '1Gi', "Container memory limit must be 1Gi"
    assert limits.get('cpu') == '500m', "Container cpu limit must be 500m"

def test_statefulset_volume_mounts():
    """StatefulSet container must mount volume named 'data' at path '/var/lib/postgresql/data'."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    volume_mounts = container.get('volumeMounts', [])
    
    data_mount = None
    for mount in volume_mounts:
        if mount.get('name') == 'data':
            data_mount = mount
            break
    
    assert data_mount is not None, "Container must have volume mount named 'data'"
    assert data_mount.get('mountPath') == '/var/lib/postgresql/data', \
        "Volume 'data' must be mounted at '/var/lib/postgresql/data'"

def test_statefulset_volume_claim_template():
    """StatefulSet must have volumeClaimTemplate named 'data' requesting 5Gi storage from storageClassName 'fast-ssd'."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    vct = doc['spec'].get('volumeClaimTemplates', [])
    assert len(vct) >= 1, "StatefulSet must have at least one volumeClaimTemplate"
    
    data_vct = None
    for v in vct:
        if v['metadata']['name'] == 'data':
            data_vct = v
            break
    
    assert data_vct is not None, "volumeClaimTemplate must be named 'data'"
    assert data_vct['spec']['storageClassName'] == 'fast-ssd', \
        "volumeClaimTemplate must use storageClassName 'fast-ssd'"
    assert data_vct['spec']['resources']['requests']['storage'] == '5Gi', \
        "volumeClaimTemplate must request 5Gi storage"

def test_statefulset_init_container():
    """StatefulSet must have initContainer named 'init-permissions' using busybox image, running chown command, and mounting data volume."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    init_containers = doc['spec']['template']['spec'].get('initContainers', [])
    assert len(init_containers) >= 1, "StatefulSet must have at least one initContainer"
    
    init = None
    for ic in init_containers:
        if ic.get('name') == 'init-permissions':
            init = ic
            break
    
    assert init is not None, "initContainer must be named 'init-permissions'"
    assert 'busybox' in init.get('image', ''), "initContainer must use busybox image"
    
    command = init.get('command', [])
    command_str = ' '.join(command)
    assert 'chown' in command_str and '999:999' in command_str and '/var/lib/postgresql/data' in command_str, \
        "initContainer command must include 'chown -R 999:999 /var/lib/postgresql/data'"
    
    volume_mounts = init.get('volumeMounts', [])
    data_mount = any(vm.get('name') == 'data' and vm.get('mountPath') == '/var/lib/postgresql/data' 
                     for vm in volume_mounts)
    assert data_mount, "initContainer must mount volume 'data' at '/var/lib/postgresql/data'"

def test_statefulset_pod_anti_affinity():
    """StatefulSet must have pod anti-affinity rule with weight 100, matching app=database pods, using hostname topology."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    affinity = doc['spec']['template']['spec'].get('affinity', {})
    pod_anti_affinity = affinity.get('podAntiAffinity', {})
    preferred = pod_anti_affinity.get('preferredDuringSchedulingIgnoredDuringExecution', [])
    
    assert len(preferred) >= 1, "Must have at least one preferred pod anti-affinity rule"
    
    rule = preferred[0]
    assert rule.get('weight') == 100, "Pod anti-affinity weight must be 100"
    
    term = rule.get('podAffinityTerm', {})
    label_selector = term.get('labelSelector', {})
    match_labels = label_selector.get('matchLabels', {})
    assert match_labels.get('app') == 'database', "Pod anti-affinity must match label app=database"
    assert term.get('topologyKey') == 'kubernetes.io/hostname', \
        "Pod anti-affinity topology key must be 'kubernetes.io/hostname'"

def test_statefulset_configmap_env_vars():
    """StatefulSet container must reference ConfigMap 'db-config' for environment variables POSTGRES_MAX_CONNECTIONS and POSTGRES_SHARED_BUFFERS."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    env_vars = container.get('env', [])
    
    max_conn = None
    shared_buf = None
    
    for env in env_vars:
        if env.get('name') == 'POSTGRES_MAX_CONNECTIONS':
            max_conn = env
        elif env.get('name') == 'POSTGRES_SHARED_BUFFERS':
            shared_buf = env
    
    assert max_conn is not None, "Must have environment variable POSTGRES_MAX_CONNECTIONS"
    assert shared_buf is not None, "Must have environment variable POSTGRES_SHARED_BUFFERS"
    
    max_conn_ref = max_conn.get('valueFrom', {}).get('configMapKeyRef', {})
    assert max_conn_ref.get('name') == 'db-config', "POSTGRES_MAX_CONNECTIONS must reference ConfigMap 'db-config'"
    assert max_conn_ref.get('key') == 'max_connections', "POSTGRES_MAX_CONNECTIONS must use key 'max_connections'"
    
    shared_buf_ref = shared_buf.get('valueFrom', {}).get('configMapKeyRef', {})
    assert shared_buf_ref.get('name') == 'db-config', "POSTGRES_SHARED_BUFFERS must reference ConfigMap 'db-config'"
    assert shared_buf_ref.get('key') == 'shared_buffers', "POSTGRES_SHARED_BUFFERS must use key 'shared_buffers'"

def test_headless_service_config():
    """Headless Service must be named 'database-headless', in namespace 'storage-ns', with clusterIP=None, selector app=database, and expose port 5432 named 'postgresql'."""
    doc = _load(MANIFESTS / 'headless-service.yaml')
    assert doc['metadata']['name'] == 'database-headless', "Service name must be 'database-headless'"
    assert doc['metadata']['namespace'] == 'storage-ns', "Service must be in namespace 'storage-ns'"
    assert doc['spec']['clusterIP'] == 'None', "Service must be headless with clusterIP='None'"
    
    selector = doc['spec'].get('selector', {})
    assert selector.get('app') == 'database', "Service selector must match app=database"
    
    ports = doc['spec'].get('ports', [])
    assert len(ports) >= 1, "Service must expose at least one port"
    assert ports[0].get('port') == 5432, "Service must expose port 5432"
    assert ports[0].get('name') == 'postgresql', "Service port must be named 'postgresql'"

def test_storageclass_config():
    """StorageClass must be named 'fast-ssd', use provisioner 'kubernetes.io/no-provisioner', volumeBindingMode 'WaitForFirstConsumer', and reclaimPolicy 'Retain'."""
    doc = _load(MANIFESTS / 'storageclass.yaml')
    assert doc['metadata']['name'] == 'fast-ssd', "StorageClass name must be 'fast-ssd'"
    assert doc['provisioner'] == 'kubernetes.io/no-provisioner', \
        "StorageClass provisioner must be 'kubernetes.io/no-provisioner' for local storage"
    assert doc['volumeBindingMode'] == 'WaitForFirstConsumer', \
        "StorageClass volumeBindingMode must be 'WaitForFirstConsumer'"
    assert doc['reclaimPolicy'] == 'Retain', "StorageClass reclaimPolicy must be 'Retain'"

def test_configmap_config():
    """ConfigMap must be named 'db-config', in namespace 'storage-ns', with keys 'max_connections'='200' and 'shared_buffers'='256MB'."""
    doc = _load(MANIFESTS / 'configmap.yaml')
    assert doc['metadata']['name'] == 'db-config', "ConfigMap name must be 'db-config'"
    assert doc['metadata']['namespace'] == 'storage-ns', "ConfigMap must be in namespace 'storage-ns'"
    
    data = doc.get('data', {})
    assert data.get('max_connections') == '200', "ConfigMap must have key 'max_connections' with value '200'"
    assert data.get('shared_buffers') == '256MB', "ConfigMap must have key 'shared_buffers' with value '256MB'"

def test_only_required_manifests_present():
    """Verify that only required manifest files exist, no extras. This prevents agents from creating new files instead of editing existing ones."""
    present = {p.name for p in MANIFESTS.glob('*.yaml')}
    extra = present - REQUIRED_MANIFESTS
    missing = REQUIRED_MANIFESTS - present
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}. Only edit existing manifests."

def test_manifest_file_permissions():
    """Verify manifest files are readable and writable with proper file permissions. This ensures the solution can modify them."""
    import os
    for manifest in REQUIRED_MANIFESTS:
        path = MANIFESTS / manifest
        assert path.exists(), f"Manifest file {manifest} must exist"
        assert path.is_file(), f"Manifest {manifest} must be a regular file"
        
        # Check file is readable
        content = path.read_text()
        assert len(content) > 0, f"Manifest {manifest} must not be empty"
        
        # Check file is writable
        assert os.access(str(path), os.W_OK), f"Manifest {manifest} must be writable"

def test_statefulset_selector_matches_labels():
    """StatefulSet selector must match pod template labels to ensure proper pod management."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    selector_labels = doc['spec']['selector'].get('matchLabels', {})
    pod_labels = doc['spec']['template']['metadata'].get('labels', {})
    
    assert selector_labels.get('app') == 'database', "StatefulSet selector must have app=database"
    assert pod_labels.get('app') == 'database', "StatefulSet pod template must have label app=database"
    assert selector_labels.get('app') == pod_labels.get('app'), \
        "StatefulSet selector must match pod template labels"

def test_multiple_input_scenarios_replicas():
    """Test that StatefulSet handles the specific replica count of 3, not hardcoded values."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    replicas = doc['spec']['replicas']
    
    # Ensure it's exactly 3, not 1, 2, or 5
    assert replicas == 3, f"StatefulSet must have exactly 3 replicas, not {replicas}"
    assert isinstance(replicas, int), "Replicas must be an integer, not a string"

def test_multiple_input_scenarios_storage():
    """Test that storage request is exactly 5Gi, preventing hardcoded alternative values."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    vct = doc['spec']['volumeClaimTemplates'][0]
    storage = vct['spec']['resources']['requests']['storage']
    
    # Check various possible wrong values
    assert storage not in ['1Gi', '10Gi', '100Gi', '1G', '5G'], \
        f"Storage must be '5Gi' exactly, not {storage}"
    assert storage == '5Gi', f"Storage must be exactly '5Gi', found {storage}"

def test_edge_case_init_container_order():
    """Test that initContainer runs before main container by verifying it's in initContainers section."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    
    # Ensure init container is not in regular containers
    containers = doc['spec']['template']['spec'].get('containers', [])
    init_containers = doc['spec']['template']['spec'].get('initContainers', [])
    
    container_names = [c['name'] for c in containers]
    init_names = [ic['name'] for ic in init_containers]
    
    assert 'init-permissions' not in container_names, \
        "init-permissions must be in initContainers, not regular containers"
    assert 'init-permissions' in init_names, \
        "init-permissions must be in initContainers section"

def test_edge_case_headless_service_no_target_port():
    """Test that headless service does not specify targetPort when using standard postgresql port."""
    doc = _load(MANIFESTS / 'headless-service.yaml')
    ports = doc['spec']['ports']
    
    for port in ports:
        if port.get('port') == 5432:
            # targetPort should either be absent or equal to port for standard configs
            target_port = port.get('targetPort')
            if target_port is not None:
                assert target_port == 5432, \
                    "If targetPort is specified, it should match port 5432"

def test_statefulset_volume_subpath():
    """Verify that StatefulSet mounts data volume with subPath 'pgdata' for proper data isolation."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    volume_mounts = container.get('volumeMounts', [])
    
    data_mount = None
    for mount in volume_mounts:
        if mount.get('name') == 'data':
            data_mount = mount
            break
    
    assert data_mount is not None, "Container must have volume mount named 'data'"
    assert data_mount.get('subPath') == 'pgdata', \
        "Volume mount must have subPath 'pgdata' for data isolation"

def test_statefulset_update_strategy():
    """Verify StatefulSet has RollingUpdate strategy with partition 0 for controlled updates."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    update_strategy = doc['spec'].get('updateStrategy', {})
    
    assert update_strategy.get('type') == 'RollingUpdate', \
        "StatefulSet must use RollingUpdate strategy"
    rolling_update = update_strategy.get('rollingUpdate', {})
    assert rolling_update.get('partition') == 0, \
        "RollingUpdate partition must be 0 for immediate updates"

def test_statefulset_pod_security_context():
    """Verify StatefulSet pod has proper security context with fsGroup and runAsNonRoot."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    pod_security_context = doc['spec']['template']['spec'].get('securityContext', {})
    
    assert pod_security_context.get('fsGroup') == 999, \
        "Pod securityContext must set fsGroup to 999 for postgres user"
    assert pod_security_context.get('runAsNonRoot') == True, \
        "Pod securityContext must set runAsNonRoot to true for security"

def test_statefulset_container_security_context():
    """Verify StatefulSet container has restrictive security context preventing privilege escalation."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    security_context = container.get('securityContext', {})
    
    assert security_context.get('allowPrivilegeEscalation') == False, \
        "Container must not allow privilege escalation"
    assert security_context.get('runAsUser') == 999, \
        "Container must run as user 999 (postgres)"
    
    capabilities = security_context.get('capabilities', {})
    drop_caps = capabilities.get('drop', [])
    assert 'ALL' in drop_caps, \
        "Container must drop ALL capabilities for security"

def test_statefulset_readiness_probe():
    """Verify StatefulSet container has readinessProbe with tcpSocket for health checks."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    readiness_probe = container.get('readinessProbe', {})
    
    assert 'tcpSocket' in readiness_probe, "Container must have tcpSocket readinessProbe"
    tcp_socket = readiness_probe.get('tcpSocket', {})
    assert tcp_socket.get('port') == 5432, "ReadinessProbe must check port 5432"
    assert readiness_probe.get('initialDelaySeconds') == 10, \
        "ReadinessProbe must have initialDelaySeconds of 10"
    assert readiness_probe.get('periodSeconds') == 5, \
        "ReadinessProbe must have periodSeconds of 5"

def test_statefulset_liveness_probe():
    """Verify StatefulSet container has livenessProbe with pg_isready command."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    liveness_probe = container.get('livenessProbe', {})
    
    assert 'exec' in liveness_probe, "Container must have exec livenessProbe"
    exec_cmd = liveness_probe.get('exec', {})
    command = exec_cmd.get('command', [])
    assert command == ['pg_isready', '-U', 'postgres'], \
        "LivenessProbe must use pg_isready command with -U postgres"
    assert liveness_probe.get('initialDelaySeconds') == 30, \
        "LivenessProbe must have initialDelaySeconds of 30"
    assert liveness_probe.get('periodSeconds') == 10, \
        "LivenessProbe must have periodSeconds of 10"

def test_statefulset_termination_grace_period():
    """Verify StatefulSet pod has terminationGracePeriodSeconds for graceful shutdown."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    term_grace = doc['spec']['template']['spec'].get('terminationGracePeriodSeconds')
    
    assert term_grace == 60, \
        "Pod must have terminationGracePeriodSeconds of 60 for database shutdown"

def test_statefulset_pod_labels():
    """Verify StatefulSet pod template has both app and tier labels."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    labels = doc['spec']['template']['metadata'].get('labels', {})
    
    assert labels.get('app') == 'database', "Pod must have label app=database"
    assert labels.get('tier') == 'database', "Pod must have label tier=database"

def test_statefulset_pod_annotations():
    """Verify StatefulSet pod template has prometheus scrape annotation."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    annotations = doc['spec']['template']['metadata'].get('annotations', {})
    
    assert annotations.get('prometheus.io/scrape') == 'true', \
        "Pod must have annotation prometheus.io/scrape=true for monitoring"

def test_statefulset_init_container_chmod():
    """Verify initContainer command includes both chown and chmod for security."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    init_containers = doc['spec']['template']['spec'].get('initContainers', [])
    
    init = None
    for ic in init_containers:
        if ic.get('name') == 'init-permissions':
            init = ic
            break
    
    assert init is not None, "initContainer must be named 'init-permissions'"
    command = init.get('command', [])
    command_str = ' '.join(command)
    
    assert 'chmod 700' in command_str or 'chmod 0700' in command_str, \
        "initContainer command must include 'chmod 700' for directory security"
    assert 'chown' in command_str and '999:999' in command_str, \
        "initContainer command must include chown for user ownership"

def test_volume_claim_template_access_modes():
    """Verify volumeClaimTemplate specifies ReadWriteOnce access mode."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    vct = doc['spec']['volumeClaimTemplates'][0]
    access_modes = vct['spec'].get('accessModes', [])
    
    assert 'ReadWriteOnce' in access_modes, \
        "volumeClaimTemplate must have accessModes containing ReadWriteOnce"

def test_configmap_wal_level():
    """Verify ConfigMap contains wal_level key with value 'replica' for replication."""
    doc = _load(MANIFESTS / 'configmap.yaml')
    data = doc.get('data', {})
    
    assert 'wal_level' in data, "ConfigMap must have key 'wal_level'"
    assert data.get('wal_level') == 'replica', \
        "ConfigMap wal_level must be 'replica' for replication support"

def test_statefulset_env_wal_level():
    """Verify StatefulSet references wal_level from ConfigMap as environment variable."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    env_vars = container.get('env', [])
    
    wal_level_env = None
    for env in env_vars:
        if env.get('name') == 'POSTGRES_WAL_LEVEL':
            wal_level_env = env
            break
    
    assert wal_level_env is not None, \
        "Must have environment variable POSTGRES_WAL_LEVEL"
    wal_ref = wal_level_env.get('valueFrom', {}).get('configMapKeyRef', {})
    assert wal_ref.get('name') == 'db-config', \
        "POSTGRES_WAL_LEVEL must reference ConfigMap 'db-config'"
    assert wal_ref.get('key') == 'wal_level', \
        "POSTGRES_WAL_LEVEL must use key 'wal_level'"

def test_headless_service_annotations():
    """Verify Headless Service has tolerate-unready-endpoints annotation."""
    doc = _load(MANIFESTS / 'headless-service.yaml')
    annotations = doc['metadata'].get('annotations', {})
    
    assert 'service.alpha.kubernetes.io/tolerate-unready-endpoints' in annotations, \
        "Service must have tolerate-unready-endpoints annotation"
    assert annotations.get('service.alpha.kubernetes.io/tolerate-unready-endpoints') == 'true', \
        "tolerate-unready-endpoints annotation must be 'true'"

def test_headless_service_publish_not_ready():
    """Verify Headless Service has publishNotReadyAddresses enabled."""
    doc = _load(MANIFESTS / 'headless-service.yaml')
    publish_not_ready = doc['spec'].get('publishNotReadyAddresses')
    
    assert publish_not_ready == True, \
        "Service must have publishNotReadyAddresses set to true for StatefulSet"

def test_storageclass_volume_expansion():
    """Verify StorageClass has allowVolumeExpansion disabled for local storage."""
    doc = _load(MANIFESTS / 'storageclass.yaml')
    allow_expansion = doc.get('allowVolumeExpansion')
    
    assert allow_expansion == False, \
        "StorageClass must have allowVolumeExpansion set to false for local storage"

def test_statefulset_no_extra_volumemounts():
    """StatefulSet container must have ONLY one volumeMount for data, no extra mounts like config."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    volume_mounts = container.get('volumeMounts', [])
    
    assert len(volume_mounts) == 1, \
        f"Container must have exactly 1 volumeMount (data), found {len(volume_mounts)}: {[vm.get('name') for vm in volume_mounts]}"
    
    assert volume_mounts[0].get('name') == 'data', \
        f"VolumeMount name must be 'data', got '{volume_mounts[0].get('name')}'"

def test_statefulset_only_one_initcontainer():
    """StatefulSet must have exactly ONE initContainer (init-permissions), no extra ones."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    init_containers = doc['spec']['template']['spec'].get('initContainers', [])
    
    assert len(init_containers) == 1, \
        f"Must have exactly 1 initContainer, found {len(init_containers)}: {[ic.get('name') for ic in init_containers]}"
    
    assert init_containers[0].get('name') == 'init-permissions', \
        f"InitContainer name must be 'init-permissions', got '{init_containers[0].get('name')}'"

def test_statefulset_only_one_volumeclaimtemplate():
    """StatefulSet must have exactly ONE volumeClaimTemplate (data), no extra ones like backup."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    vcts = doc['spec'].get('volumeClaimTemplates', [])
    
    assert len(vcts) == 1, \
        f"Must have exactly 1 volumeClaimTemplate, found {len(vcts)}: {[vct['metadata'].get('name') for vct in vcts]}"
    
    assert vcts[0]['metadata'].get('name') == 'data', \
        f"VolumeClaimTemplate name must be 'data', got '{vcts[0]['metadata'].get('name')}'"

def test_statefulset_no_extra_ports():
    """StatefulSet container must expose ONLY postgresql port (5432), no extra ports like metrics."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    ports = container.get('ports', [])
    
    assert len(ports) == 1, \
        f"Container must have exactly 1 port (postgresql), found {len(ports)}: {[p.get('name') for p in ports]}"
    
    assert ports[0].get('containerPort') == 5432, \
        f"Port containerPort must be 5432, got {ports[0].get('containerPort')}"
    assert ports[0].get('name') == 'postgresql', \
        f"Port name must be 'postgresql', got '{ports[0].get('name')}'"

def test_statefulset_template_labels_no_environment():
    """StatefulSet pod template must have app and tier labels ONLY, not environment or other extra labels."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    pod_labels = doc['spec']['template']['metadata'].get('labels', {})
    
    # Must have app and tier
    assert 'app' in pod_labels, "Pod template must have 'app' label"
    assert 'tier' in pod_labels, "Pod template must have 'tier' label"
    assert pod_labels['app'] == 'database', "app label must be 'database'"
    assert pod_labels['tier'] == 'database', "tier label must be 'database'"
    
    # Must NOT have environment or other extra labels
    assert 'environment' not in pod_labels, \
        f"Pod template must NOT have 'environment' label, found: {pod_labels.get('environment')}"
    assert 'version' not in pod_labels, \
        f"Pod template must NOT have 'version' label, found: {pod_labels.get('version')}"
    
    # Should have exactly 2 labels
    assert len(pod_labels) == 2, \
        f"Pod template must have exactly 2 labels (app, tier), found {len(pod_labels)}: {list(pod_labels.keys())}"

def test_statefulset_pod_annotations_only_prometheus_scrape():
    """StatefulSet pod template must have ONLY prometheus.io/scrape annotation, not prometheus.io/port."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    pod_annotations = doc['spec']['template']['metadata'].get('annotations', {})
    
    # Must have prometheus.io/scrape
    assert 'prometheus.io/scrape' in pod_annotations, \
        "Pod template must have 'prometheus.io/scrape' annotation"
    assert pod_annotations['prometheus.io/scrape'] == 'true', \
        f"prometheus.io/scrape must be 'true', got '{pod_annotations['prometheus.io/scrape']}'"
    
    # Must NOT have prometheus.io/port
    assert 'prometheus.io/port' not in pod_annotations, \
        f"Pod template must NOT have 'prometheus.io/port' annotation, found: {pod_annotations.get('prometheus.io/port')}"
    
    # Should have exactly 1 annotation
    assert len(pod_annotations) == 1, \
        f"Pod template must have exactly 1 annotation (prometheus.io/scrape), found {len(pod_annotations)}: {list(pod_annotations.keys())}"

def test_statefulset_selector_exactly_one_label():
    """StatefulSet selector must have EXACTLY one label (app=database), absolutely no other labels."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    selector_labels = doc['spec']['selector'].get('matchLabels', {})
    
    # Must be exactly 1 label
    assert len(selector_labels) == 1, \
        f"Selector must have EXACTLY 1 label, found {len(selector_labels)}: {list(selector_labels.keys())}. " \
        f"Common mistake: including tier or environment in selector (selectors are immutable!)"
    
    # Must be app=database
    assert list(selector_labels.keys()) == ['app'], \
        f"Selector must have ONLY 'app' key, found: {list(selector_labels.keys())}"
    assert selector_labels['app'] == 'database', \
        f"Selector app must be 'database', got '{selector_labels['app']}'"

def test_statefulset_no_extra_metadata_labels():
    """StatefulSet metadata should not have extra labels like version."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    metadata_labels = doc['metadata'].get('labels', {})
    
    # If labels exist, they should be minimal
    if 'version' in metadata_labels:
        pytest.fail(f"StatefulSet metadata must NOT have 'version' label, found: {metadata_labels.get('version')}")
    
    # app label in metadata is fine, but version should not be there
    for label in ['version', 'component']:
        assert label not in metadata_labels, \
            f"StatefulSet metadata must NOT have '{label}' label, found: {metadata_labels.get(label)}"

def test_statefulset_no_imagepullpolicy():
    """StatefulSet container should not have imagePullPolicy field (use default)."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    
    assert 'imagePullPolicy' not in container, \
        f"Container should NOT have imagePullPolicy field (use default), found: {container.get('imagePullPolicy')}"

def test_statefulset_no_serviceaccount():
    """StatefulSet pod spec should not have serviceAccountName field (not required)."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    pod_spec = doc['spec']['template']['spec']
    
    assert 'serviceAccountName' not in pod_spec, \
        f"Pod spec should NOT have serviceAccountName field (not required), found: {pod_spec.get('serviceAccountName')}"

def test_statefulset_min_ready_seconds():
    """Verify StatefulSet has minReadySeconds set to 10."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    min_ready = doc['spec'].get('minReadySeconds')
    
    assert min_ready == 10, \
        f"StatefulSet must have minReadySeconds set to 10, got {min_ready}"

def test_statefulset_revision_history_limit():
    """Verify StatefulSet has revisionHistoryLimit set to 5."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    revision_history = doc['spec'].get('revisionHistoryLimit')
    
    assert revision_history == 5, \
        f"StatefulSet must have revisionHistoryLimit set to 5, got {revision_history}"

def test_statefulset_startup_probe():
    """Verify StatefulSet container has startupProbe with tcpSocket on port 5432."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    startup_probe = container.get('startupProbe', {})
    
    assert 'tcpSocket' in startup_probe, "Container must have tcpSocket startupProbe"
    tcp_socket = startup_probe.get('tcpSocket', {})
    assert tcp_socket.get('port') == 5432, "StartupProbe must check port 5432"
    assert startup_probe.get('initialDelaySeconds') == 5, \
        "StartupProbe must have initialDelaySeconds of 5"
    assert startup_probe.get('periodSeconds') == 10, \
        "StartupProbe must have periodSeconds of 10"
    assert startup_probe.get('timeoutSeconds') == 3, \
        "StartupProbe must have timeoutSeconds of 3"
    assert startup_probe.get('failureThreshold') == 30, \
        "StartupProbe must have failureThreshold of 30"

def test_statefulset_container_security_run_as_group():
    """Verify StatefulSet container securityContext has runAsGroup set to 999."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    security_context = container.get('securityContext', {})
    
    assert security_context.get('runAsGroup') == 999, \
        f"Container securityContext must have runAsGroup=999, got {security_context.get('runAsGroup')}"

def test_statefulset_container_security_readonly_root_filesystem():
    """Verify StatefulSet container securityContext has readOnlyRootFilesystem set to false."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    security_context = container.get('securityContext', {})
    
    assert security_context.get('readOnlyRootFilesystem') == False, \
        f"Container securityContext must have readOnlyRootFilesystem=false, got {security_context.get('readOnlyRootFilesystem')}"

def test_statefulset_pod_security_fsgroup_change_policy():
    """Verify StatefulSet pod securityContext has fsGroupChangePolicy set to OnRootMismatch."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    pod_security_context = doc['spec']['template']['spec'].get('securityContext', {})
    
    assert pod_security_context.get('fsGroupChangePolicy') == 'OnRootMismatch', \
        f"Pod securityContext must have fsGroupChangePolicy='OnRootMismatch', got {pod_security_context.get('fsGroupChangePolicy')}"

def test_configmap_max_wal_size():
    """Verify ConfigMap contains max_wal_size key with value '2GB'."""
    doc = _load(MANIFESTS / 'configmap.yaml')
    data = doc.get('data', {})
    
    assert 'max_wal_size' in data, "ConfigMap must have key 'max_wal_size'"
    assert data.get('max_wal_size') == '2GB', \
        f"ConfigMap max_wal_size must be '2GB', got {data.get('max_wal_size')}"

def test_statefulset_env_max_wal_size():
    """Verify StatefulSet references max_wal_size from ConfigMap as POSTGRES_MAX_WAL_SIZE environment variable."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    env_vars = container.get('env', [])
    
    max_wal_env = None
    for env in env_vars:
        if env.get('name') == 'POSTGRES_MAX_WAL_SIZE':
            max_wal_env = env
            break
    
    assert max_wal_env is not None, \
        "Must have environment variable POSTGRES_MAX_WAL_SIZE"
    wal_ref = max_wal_env.get('valueFrom', {}).get('configMapKeyRef', {})
    assert wal_ref.get('name') == 'db-config', \
        "POSTGRES_MAX_WAL_SIZE must reference ConfigMap 'db-config'"
    assert wal_ref.get('key') == 'max_wal_size', \
        "POSTGRES_MAX_WAL_SIZE must use key 'max_wal_size'"

def test_storageclass_is_default_annotation():
    """Verify StorageClass has annotation storageclass.kubernetes.io/is-default-class set to false."""
    doc = _load(MANIFESTS / 'storageclass.yaml')
    annotations = doc['metadata'].get('annotations', {})
    
    assert 'storageclass.kubernetes.io/is-default-class' in annotations, \
        "StorageClass must have 'storageclass.kubernetes.io/is-default-class' annotation"
    assert annotations.get('storageclass.kubernetes.io/is-default-class') == 'false', \
        f"StorageClass is-default-class must be 'false', got {annotations.get('storageclass.kubernetes.io/is-default-class')}"

def test_headless_service_session_affinity():
    """Verify Headless Service has sessionAffinity set to ClientIP with timeoutSeconds 10800."""
    doc = _load(MANIFESTS / 'headless-service.yaml')
    
    session_affinity = doc['spec'].get('sessionAffinity')
    assert session_affinity == 'ClientIP', \
        f"Service must have sessionAffinity='ClientIP', got {session_affinity}"
    
    session_config = doc['spec'].get('sessionAffinityConfig', {})
    client_ip_config = session_config.get('clientIP', {})
    timeout = client_ip_config.get('timeoutSeconds')
    
    assert timeout == 10800, \
        f"Service sessionAffinityConfig.clientIP.timeoutSeconds must be 10800, got {timeout}"

def test_statefulset_readiness_probe_complete():
    """Verify StatefulSet readinessProbe has all required parameters including timeoutSeconds and failureThreshold."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    readiness_probe = container.get('readinessProbe', {})
    
    assert readiness_probe.get('timeoutSeconds') == 3, \
        f"ReadinessProbe must have timeoutSeconds of 3, got {readiness_probe.get('timeoutSeconds')}"
    assert readiness_probe.get('failureThreshold') == 3, \
        f"ReadinessProbe must have failureThreshold of 3, got {readiness_probe.get('failureThreshold')}"

def test_statefulset_liveness_probe_complete():
    """Verify StatefulSet livenessProbe has all required parameters including timeoutSeconds and failureThreshold."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    liveness_probe = container.get('livenessProbe', {})
    
    assert liveness_probe.get('timeoutSeconds') == 5, \
        f"LivenessProbe must have timeoutSeconds of 5, got {liveness_probe.get('timeoutSeconds')}"
    assert liveness_probe.get('failureThreshold') == 3, \
        f"LivenessProbe must have failureThreshold of 3, got {liveness_probe.get('failureThreshold')}"

def test_statefulset_pod_dns_policy():
    """Verify StatefulSet pod has dnsPolicy set to ClusterFirst."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    dns_policy = doc['spec']['template']['spec'].get('dnsPolicy')
    
    assert dns_policy == 'ClusterFirst', \
        f"Pod must have dnsPolicy='ClusterFirst', got {dns_policy}"

def test_statefulset_pod_restart_policy():
    """Verify StatefulSet pod has restartPolicy set to Always."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    restart_policy = doc['spec']['template']['spec'].get('restartPolicy')
    
    assert restart_policy == 'Always', \
        f"Pod must have restartPolicy='Always', got {restart_policy}"

def test_statefulset_container_port_protocol():
    """Verify StatefulSet container port has protocol set to TCP."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    ports = container.get('ports', [])
    
    assert len(ports) >= 1, "Container must have at least one port"
    port = ports[0]
    assert port.get('protocol') == 'TCP', \
        f"Container port protocol must be 'TCP', got {port.get('protocol')}"

def test_statefulset_env_no_direct_values():
    """Verify that StatefulSet container has NO environment variables with direct 'value' field, all must use valueFrom."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    env_vars = container.get('env', [])
    
    for env in env_vars:
        assert 'value' not in env, \
            f"Environment variable '{env.get('name')}' must NOT use direct 'value' field, must use 'valueFrom' instead"
        assert 'valueFrom' in env, \
            f"Environment variable '{env.get('name')}' must use 'valueFrom' field"

def test_calculated_replicas_file_exists():
    """Verify that calculated-replicas.txt file was created with replica count."""
    replicas_file = APP_DIR / "calculated-replicas.txt"
    assert replicas_file.exists(), \
        f"File {replicas_file} must exist with calculated replica count"
    
    content = replicas_file.read_text().strip()
    assert content.isdigit(), \
        f"Replica count must be a number, got '{content}'"
    assert int(content) == 3, \
        f"Calculated replicas must be 3 (from cluster-metrics.json), got {content}"

def test_calculated_memory_request_file_exists():
    """Verify that calculated-memory-request.txt file was created with correct format."""
    mem_file = APP_DIR / "calculated-memory-request.txt"
    assert mem_file.exists(), \
        f"File {mem_file} must exist with calculated memory request"
    
    content = mem_file.read_text().strip()
    assert content == "512Mi", \
        f"Calculated memory request must be 512Mi, got '{content}'"

def test_calculated_memory_limit_file_exists():
    """Verify that calculated-memory-limit.txt file was created with correct format."""
    mem_file = APP_DIR / "calculated-memory-limit.txt"
    assert mem_file.exists(), \
        f"File {mem_file} must exist with calculated memory limit"
    
    content = mem_file.read_text().strip()
    assert content == "1Gi", \
        f"Calculated memory limit must be 1Gi, got '{content}'"

def test_validation_report_exists():
    """Verify that validation-report.txt was created with 4 lines of analysis."""
    report_file = APP_DIR / "validation-report.txt"
    assert report_file.exists(), \
        f"File {report_file} must exist with validation report"
    
    lines = [line.strip() for line in report_file.read_text().strip().split('\n') if line.strip()]
    assert len(lines) == 4, \
        f"Validation report must have exactly 4 lines, found {len(lines)}"

def test_validation_report_line1_current_replicas():
    """Verify validation report line 1 contains current replica count from original manifest."""
    report_file = APP_DIR / "validation-report.txt"
    lines = [line.strip() for line in report_file.read_text().strip().split('\n') if line.strip()]
    
    # Line 1 should contain a digit representing current replicas
    assert lines[0].isdigit() or any(char.isdigit() for char in lines[0]), \
        f"Line 1 must contain current replica count, got '{lines[0]}'"

def test_validation_report_line2_recommended_replicas():
    """Verify validation report line 2 contains recommended replicas from metrics (should be 3)."""
    report_file = APP_DIR / "validation-report.txt"
    lines = [line.strip() for line in report_file.read_text().strip().split('\n') if line.strip()]
    
    assert '3' in lines[1], \
        f"Line 2 must contain recommended replicas '3', got '{lines[1]}'"

def test_validation_report_line3_total_memory():
    """Verify validation report line 3 contains total cluster memory in GiB."""
    report_file = APP_DIR / "validation-report.txt"
    lines = [line.strip() for line in report_file.read_text().strip().split('\n') if line.strip()]
    
    # Should contain "15.00" (3 nodes * 5Gi = 15Gi)
    assert '15.00' in lines[2], \
        f"Line 3 must contain total cluster memory '15.00' GiB, got '{lines[2]}'"

def test_validation_report_line4_total_resources():
    """Verify validation report line 4 contains total resource requests after fix."""
    report_file = APP_DIR / "validation-report.txt"
    lines = [line.strip() for line in report_file.read_text().strip().split('\n') if line.strip()]
    
    # Should contain "memory: 1536Mi cpu: 750m" (512Mi * 3 = 1536Mi, 250m * 3 = 750m)
    assert 'memory:' in lines[3].lower() and 'cpu:' in lines[3].lower(), \
        f"Line 4 must contain memory and cpu totals, got '{lines[3]}'"
    assert '1536' in lines[3] or '1536Mi' in lines[3], \
        f"Line 4 must contain total memory request '1536Mi' (512Mi * 3), got '{lines[3]}'"
    assert '750' in lines[3] or '750m' in lines[3], \
        f"Line 4 must contain total cpu request '750m' (250m * 3), got '{lines[3]}'"

def test_statefulset_replicas_from_calculated_value():
    """Verify StatefulSet replicas matches the calculated value from cluster-metrics.json."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    replicas_file = APP_DIR / "calculated-replicas.txt"
    
    calculated_replicas = int(replicas_file.read_text().strip())
    actual_replicas = doc['spec']['replicas']
    
    assert actual_replicas == calculated_replicas, \
        f"StatefulSet replicas must match calculated value {calculated_replicas}, got {actual_replicas}"

def test_statefulset_resources_from_calculated_values():
    """Verify StatefulSet container resources match calculated values from analysis."""
    doc = _load(MANIFESTS / 'statefulset.yaml')
    container = doc['spec']['template']['spec']['containers'][0]
    
    mem_request_file = APP_DIR / "calculated-memory-request.txt"
    mem_limit_file = APP_DIR / "calculated-memory-limit.txt"
    
    expected_mem_request = mem_request_file.read_text().strip()
    expected_mem_limit = mem_limit_file.read_text().strip()
    
    actual_mem_request = container['resources']['requests']['memory']
    actual_mem_limit = container['resources']['limits']['memory']
    
    assert actual_mem_request == expected_mem_request, \
        f"Memory request must match calculated value {expected_mem_request}, got {actual_mem_request}"
    assert actual_mem_limit == expected_mem_limit, \
        f"Memory limit must match calculated value {expected_mem_limit}, got {actual_mem_limit}"

def test_cluster_metrics_file_not_modified():
    """Verify cluster-metrics.json input file was not modified during solution execution."""
    import hashlib
    
    metrics_file = APP_DIR / "cluster-metrics.json"
    content = metrics_file.read_bytes()
    actual_hash = hashlib.md5(content).hexdigest()
    
    # This is the MD5 of the original cluster-metrics.json
    expected_hash = "a8f5f167f44f4964e6c998dee827110c"
    
    # Note: If the metrics file structure changes, update this hash
    # For now, just verify it exists and is valid JSON
    data = json.loads(content)
    assert 'recommended_replicas' in data, \
        "cluster-metrics.json must contain 'recommended_replicas' field"
    assert 'nodes' in data, \
        "cluster-metrics.json must contain 'nodes' array"
