from pathlib import Path
import yaml
import re
import json

MANIFEST_DIR = Path("/workspace/manifests")
WORKSPACE_DIR = Path("/workspace")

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

def test_manifest_filenames_are_strict():
    """Enforce that only the required manifest filenames are present, no extras."""
    allowed = {"deployment.yaml", "service.yaml", "configmap.yaml", "hpa.yaml", "networkpolicy.yaml", "poddisruptionbudget.yaml"}
    present = {p.name for p in MANIFEST_DIR.glob("*.yaml")}
    missing = allowed - present
    extra = present - allowed
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}"

def test_deployment_basic_structure():
    """Verifies Deployment has correct name and namespace."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    assert dep.get("metadata", {}).get("name") == "frontend-app", "Deployment must be named 'frontend-app'"
    assert dep.get("metadata", {}).get("namespace") == "production", "Deployment must be in 'production' namespace"

def test_deployment_has_two_init_containers_in_order():
    """Verifies Deployment has exactly two init containers in correct order: db-migrate first, config-loader second."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    init_containers = dep["spec"]["template"]["spec"].get("initContainers", [])
    assert len(init_containers) == 2, f"Deployment must have exactly 2 init containers, found {len(init_containers)}"
    
    assert init_containers[0]["name"] == "db-migrate", "First init container must be 'db-migrate'"
    assert init_containers[0]["image"] == "busybox:1.36", "db-migrate must use image 'busybox:1.36'"
    
    assert init_containers[1]["name"] == "config-loader", "Second init container must be 'config-loader'"
    assert init_containers[1]["image"] == "busybox:1.36", "config-loader must use image 'busybox:1.36'"

def test_db_migrate_init_container_writes_migration_status():
    """Verifies db-migrate init container has command that writes migration status files to /data."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    init_containers = dep["spec"]["template"]["spec"]["initContainers"]
    db_migrate = next((c for c in init_containers if c["name"] == "db-migrate"), None)
    
    command = db_migrate.get("command", [])
    assert len(command) > 0, "db-migrate must have a command defined"
    
    command_str = " ".join(command)
    # Must write to /data (the mount path)
    assert "/data" in command_str, "db-migrate command must write to /data directory"
    # Must create files (use > or echo or similar)
    assert ">" in command_str or "echo" in command_str.lower(), "db-migrate must write files using echo or redirection"

def test_config_loader_init_container_prepares_config_files():
    """Verifies config-loader init container has command that prepares configuration files in /config-output."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    init_containers = dep["spec"]["template"]["spec"]["initContainers"]
    config_loader = next((c for c in init_containers if c["name"] == "config-loader"), None)
    
    command = config_loader.get("command", [])
    assert len(command) > 0, "config-loader must have a command defined"
    
    command_str = " ".join(command)
    # Must write to /config-output (the mount path)
    assert "/config-output" in command_str, "config-loader command must write to /config-output directory"
    # Must create config files
    assert ">" in command_str or "echo" in command_str.lower(), "config-loader must write config files"

def test_deployment_has_two_main_containers():
    """Verifies Deployment has exactly two main containers: frontend and log-shipper."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"].get("containers", [])
    assert len(containers) == 2, f"Deployment must have exactly 2 main containers, found {len(containers)}"
    
    container_names = {c["name"] for c in containers}
    assert "frontend" in container_names, "Must have container named 'frontend'"
    assert "log-shipper" in container_names, "Must have container named 'log-shipper'"

def test_init_containers_have_correct_volume_mounts():
    """Verifies init containers mount correct volumes at specified paths."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    init_containers = dep["spec"]["template"]["spec"]["initContainers"]
    
    # db-migrate must mount data-volume at /data
    db_migrate = next((c for c in init_containers if c["name"] == "db-migrate"), None)
    assert db_migrate is not None, "db-migrate init container not found"
    
    db_mounts = db_migrate.get("volumeMounts", [])
    data_mount = next((m for m in db_mounts if m.get("name") == "data-volume"), None)
    assert data_mount is not None, "db-migrate must mount 'data-volume'"
    assert data_mount.get("mountPath") == "/data", "db-migrate must mount at '/data'"
    
    # config-loader must mount config-volume at /config-output
    config_loader = next((c for c in init_containers if c["name"] == "config-loader"), None)
    assert config_loader is not None, "config-loader init container not found"
    
    config_mounts = config_loader.get("volumeMounts", [])
    config_mount = next((m for m in config_mounts if m.get("name") == "config-volume"), None)
    assert config_mount is not None, "config-loader must mount 'config-volume'"
    assert config_mount.get("mountPath") == "/config-output", "config-loader must mount at '/config-output'"

def test_frontend_container_volume_mounts():
    """Verifies frontend container mounts both config-volume and logs-volume at correct paths."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"]["containers"]
    frontend = next((c for c in containers if c["name"] == "frontend"), None)
    assert frontend is not None, "frontend container not found"
    
    volume_mounts = frontend.get("volumeMounts", [])
    
    # Must mount config-volume at /etc/app/config
    config_mount = next((m for m in volume_mounts if m.get("name") == "config-volume"), None)
    assert config_mount is not None, "frontend must mount 'config-volume'"
    assert config_mount.get("mountPath") == "/etc/app/config", "frontend must mount config at '/etc/app/config'"
    
    # Must mount logs-volume at /var/log/app
    logs_mount = next((m for m in volume_mounts if m.get("name") == "logs-volume"), None)
    assert logs_mount is not None, "frontend must mount 'logs-volume'"
    assert logs_mount.get("mountPath") == "/var/log/app", "frontend must mount logs at '/var/log/app'"
    assert not logs_mount.get("readOnly", False), "frontend logs mount should not be readOnly"

def test_log_shipper_container_volume_mount():
    """Verifies log-shipper sidecar mounts logs-volume at /logs in read-only mode for centralized logging."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"]["containers"]
    log_shipper = next((c for c in containers if c["name"] == "log-shipper"), None)
    assert log_shipper is not None, "log-shipper sidecar container not found"
    
    volume_mounts = log_shipper.get("volumeMounts", [])
    logs_mount = next((m for m in volume_mounts if m.get("name") == "logs-volume"), None)
    assert logs_mount is not None, "log-shipper must mount 'logs-volume'"
    assert logs_mount.get("mountPath") == "/logs", "log-shipper must mount at '/logs'"
    assert logs_mount.get("readOnly") == True, "log-shipper must mount logs in readOnly mode for safe log shipping"

def test_log_shipper_is_sidecar_container():
    """Verifies log-shipper exists as a sidecar container alongside frontend for centralized logging."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"]["containers"]
    container_names = [c["name"] for c in containers]
    
    assert "log-shipper" in container_names, "Must have log-shipper sidecar container"
    assert "frontend" in container_names, "Must have frontend main container"
    assert len(containers) == 2, "Must have exactly 2 main containers (frontend + log-shipper sidecar)"

def test_deployment_has_three_emptydir_volumes():
    """Verifies Deployment defines exactly three volumes, all of type emptyDir for shared data."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    volumes = dep["spec"]["template"]["spec"].get("volumes", [])
    assert len(volumes) == 3, f"Deployment must have exactly 3 volumes for multi-container coordination, found {len(volumes)}"
    
    volume_names = {v["name"] for v in volumes}
    assert "config-volume" in volume_names, "Must have volume 'config-volume' for config sharing"
    assert "logs-volume" in volume_names, "Must have volume 'logs-volume' for log shipping"
    assert "data-volume" in volume_names, "Must have volume 'data-volume' for migration data"
    
    for volume in volumes:
        assert "emptyDir" in volume, f"Volume '{volume['name']}' must be of type emptyDir for shared data"
        assert "hostPath" not in volume, f"Volume '{volume['name']}' must not use hostPath (wrong volume type)"
        assert "persistentVolumeClaim" not in volume, f"Volume '{volume['name']}' must not use PVC (wrong volume type)"

def test_shared_volumes_enable_init_to_main_coordination():
    """Verifies config-volume is shared between config-loader init container and frontend main container."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    # Get init containers and main containers
    init_containers = dep["spec"]["template"]["spec"].get("initContainers", [])
    main_containers = dep["spec"]["template"]["spec"].get("containers", [])
    
    config_loader = next((c for c in init_containers if c["name"] == "config-loader"), None)
    frontend = next((c for c in main_containers if c["name"] == "frontend"), None)
    
    # Both must mount config-volume
    config_loader_mounts = config_loader.get("volumeMounts", [])
    frontend_mounts = frontend.get("volumeMounts", [])
    
    config_loader_has_volume = any(m.get("name") == "config-volume" for m in config_loader_mounts)
    frontend_has_volume = any(m.get("name") == "config-volume" for m in frontend_mounts)
    
    assert config_loader_has_volume, "config-loader init container must mount config-volume"
    assert frontend_has_volume, "frontend main container must mount config-volume"
    # This enables init container to prepare files that main container reads

def test_all_containers_have_valid_resources():
    """Verifies all containers (including init) have valid Kubernetes resource requests and limits."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    cpu_pattern = re.compile(r'^\d+m$|^\d+(\.\d+)?$')
    mem_pattern = re.compile(r'^\d+(E|P|T|G|M|K)i$')
    
    all_containers = dep["spec"]["template"]["spec"].get("initContainers", []) + dep["spec"]["template"]["spec"].get("containers", [])
    
    for container in all_containers:
        resources = container.get("resources", {})
        assert "requests" in resources, f"Container '{container['name']}' missing resource requests"
        assert "limits" in resources, f"Container '{container['name']}' missing resource limits"
        
        for res_type in ["requests", "limits"]:
            res_values = resources.get(res_type, {})
            if "cpu" in res_values:
                cpu_val = str(res_values["cpu"])
                assert cpu_pattern.match(cpu_val), f"Invalid CPU format in {res_type} for '{container['name']}': {cpu_val}"
            if "memory" in res_values:
                mem_val = res_values["memory"]
                assert mem_pattern.match(mem_val), f"Invalid Memory format in {res_type} for '{container['name']}': {mem_val}"

def test_frontend_container_has_named_port():
    """Verifies frontend container defines port 8080 with name 'http' as required for probes and service."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"]["containers"]
    frontend = next((c for c in containers if c["name"] == "frontend"), None)
    
    ports = frontend.get("ports", [])
    http_port = next((p for p in ports if p.get("name") == "http"), None)
    assert http_port is not None, "frontend must have port named 'http'"
    assert http_port.get("containerPort") == 8080, "Named port 'http' must be on containerPort 8080"

def test_service_targets_named_port_not_numeric():
    """Verifies Service uses named port 'http' for targetPort, not numeric value, as described."""
    docs = load_all_manifests()
    svc = get_doc_by_kind(docs, "Service")
    
    ports = svc.get("spec", {}).get("ports", [])
    main_port = ports[0]
    target_port = main_port.get("targetPort")
    
    # Must be string 'http', not integer 8080
    assert isinstance(target_port, str), f"Service targetPort must be named port (string), found {type(target_port)}"
    assert target_port == "http", f"Service must target named port 'http', found '{target_port}'"

def test_frontend_container_probes_use_named_port():
    """Verifies frontend liveness and readiness probes reference named port 'http'."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"]["containers"]
    frontend = next((c for c in containers if c["name"] == "frontend"), None)
    
    liveness = frontend.get("livenessProbe", {})
    assert liveness.get("httpGet", {}).get("port") == "http", "livenessProbe must reference named port 'http'"
    
    readiness = frontend.get("readinessProbe", {})
    assert readiness.get("httpGet", {}).get("port") == "http", "readinessProbe must reference named port 'http'"

def test_frontend_container_environment_variables():
    """Verifies frontend container has correct environment variables with proper ConfigMap references."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    containers = dep["spec"]["template"]["spec"]["containers"]
    frontend = next((c for c in containers if c["name"] == "frontend"), None)
    
    env_vars = frontend.get("env", [])
    
    # CONFIG_PATH should be /etc/app/config
    config_path = next((e for e in env_vars if e.get("name") == "CONFIG_PATH"), None)
    assert config_path is not None, "frontend must have CONFIG_PATH environment variable"
    assert config_path.get("value") == "/etc/app/config", "CONFIG_PATH must be '/etc/app/config'"
    
    # LOG_LEVEL should reference ConfigMap
    log_level = next((e for e in env_vars if e.get("name") == "LOG_LEVEL"), None)
    assert log_level is not None, "frontend must have LOG_LEVEL environment variable"
    
    config_ref = log_level.get("valueFrom", {}).get("configMapKeyRef", {})
    assert config_ref.get("name") == "frontend-config", "LOG_LEVEL must reference ConfigMap 'frontend-config'"
    assert config_ref.get("key") == "log-level", "LOG_LEVEL must reference key 'log-level'"

def test_pod_labels_are_correct():
    """Verifies pod template has correct labels: app=frontend, tier=web, version=v2."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    pod_labels = dep["spec"]["template"].get("metadata", {}).get("labels", {})
    assert pod_labels.get("app") == "frontend", "Pod must have label app=frontend"
    assert pod_labels.get("tier") == "web", "Pod must have label tier=web"
    assert pod_labels.get("version") == "v2", "Pod must have label version=v2"

def test_deployment_selector_matches_pod_labels():
    """Verifies deployment selector matches required pod labels."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    selector_labels = dep["spec"]["selector"].get("matchLabels", {})
    assert selector_labels.get("app") == "frontend", "Selector must match app=frontend"
    assert selector_labels.get("tier") == "web", "Selector must match tier=web"

def test_pod_has_node_selector():
    """Verifies pod template has nodeSelector with workload-type=frontend."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    node_selector = dep["spec"]["template"]["spec"].get("nodeSelector", {})
    assert node_selector.get("workload-type") == "frontend", "Pod must have nodeSelector workload-type=frontend"

def test_security_context_is_correct():
    """Verifies pod security context has runAsNonRoot=true, runAsUser=1000, fsGroup=2000."""
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    security_ctx = dep["spec"]["template"]["spec"].get("securityContext", {})
    assert security_ctx.get("runAsNonRoot") == True, "securityContext must have runAsNonRoot=true"
    assert security_ctx.get("runAsUser") == 1000, "securityContext must have runAsUser=1000"
    assert security_ctx.get("fsGroup") == 2000, "securityContext must have fsGroup=2000"

def test_service_configuration():
    """Verifies Service has correct name, namespace, selector, and port configuration."""
    docs = load_all_manifests()
    svc = get_doc_by_kind(docs, "Service")
    
    assert svc.get("metadata", {}).get("name") == "frontend-svc", "Service must be named 'frontend-svc'"
    assert svc.get("metadata", {}).get("namespace") == "production", "Service must be in 'production' namespace"
    
    selector = svc.get("spec", {}).get("selector", {})
    assert selector.get("app") == "frontend", "Service selector must match app=frontend"
    assert selector.get("tier") == "web", "Service selector must match tier=web"
    
    ports = svc.get("spec", {}).get("ports", [])
    assert len(ports) >= 1, "Service must have at least one port"
    
    main_port = ports[0]
    assert main_port.get("port") == 80, "Service must expose port 80"
    assert main_port.get("targetPort") == "http", "Service must target named port 'http'"

def test_configmap_configuration():
    """Verifies ConfigMap has correct name, namespace, and required keys."""
    docs = load_all_manifests()
    cm = get_doc_by_kind(docs, "ConfigMap")
    
    assert cm.get("metadata", {}).get("name") == "frontend-config", "ConfigMap must be named 'frontend-config'"
    assert cm.get("metadata", {}).get("namespace") == "production", "ConfigMap must be in 'production' namespace"
    
    data = cm.get("data", {})
    assert "app.conf" in data, "ConfigMap must contain key 'app.conf'"
    assert "environment" in data, "ConfigMap must contain key 'environment'"
    assert data["environment"] == "production", "ConfigMap environment must be 'production'"
    assert "log-level" in data, "ConfigMap must contain key 'log-level'"
    assert data["log-level"] == "info", "ConfigMap log-level must be 'info'"

def test_hpa_configuration():
    """Verifies HPA has correct name, namespace, target reference, and metrics."""
    docs = load_all_manifests()
    hpa = get_doc_by_kind(docs, "HorizontalPodAutoscaler")
    
    assert hpa.get("metadata", {}).get("name") == "frontend-hpa", "HPA must be named 'frontend-hpa'"
    assert hpa.get("metadata", {}).get("namespace") == "production", "HPA must be in 'production' namespace"
    
    target_ref = hpa.get("spec", {}).get("scaleTargetRef", {})
    assert target_ref.get("name") == "frontend-app", "HPA must target 'frontend-app' Deployment"
    assert target_ref.get("kind") == "Deployment", "HPA must target a Deployment"
    
    min_replicas = hpa.get("spec", {}).get("minReplicas")
    max_replicas = hpa.get("spec", {}).get("maxReplicas")
    assert min_replicas == 2, f"HPA minReplicas must be 2, found {min_replicas}"
    assert max_replicas == 10, f"HPA maxReplicas must be 10, found {max_replicas}"

def test_hpa_uses_v2_api():
    """Verifies HPA uses autoscaling/v2 API as specified in task description."""
    docs = load_all_manifests()
    hpa = get_doc_by_kind(docs, "HorizontalPodAutoscaler")
    
    api_version = hpa.get("apiVersion", "")
    assert api_version == "autoscaling/v2", f"HPA must use autoscaling/v2 API, found '{api_version}'"

def test_hpa_metrics_configuration():
    """Verifies HPA has correct CPU and memory metrics with valid values."""
    docs = load_all_manifests()
    hpa = get_doc_by_kind(docs, "HorizontalPodAutoscaler")
    
    metrics = hpa.get("spec", {}).get("metrics", [])
    assert len(metrics) >= 2, "HPA must have at least 2 metrics"
    
    cpu_metric = next((m for m in metrics if m.get("type") == "Resource" and m.get("resource", {}).get("name") == "cpu"), None)
    assert cpu_metric is not None, "HPA must have CPU metric"
    assert cpu_metric["resource"]["target"]["type"] == "Utilization", "CPU metric must use Utilization type"
    assert cpu_metric["resource"]["target"]["averageUtilization"] == 70, "CPU averageUtilization must be 70"
    
    mem_metric = next((m for m in metrics if m.get("type") == "Resource" and m.get("resource", {}).get("name") == "memory"), None)
    assert mem_metric is not None, "HPA must have memory metric"
    assert mem_metric["resource"]["target"]["type"] == "AverageValue", "Memory metric must use AverageValue type"
    assert mem_metric["resource"]["target"]["averageValue"] == "256Mi", "Memory averageValue must be 256Mi"

def test_networkpolicy_configuration():
    """Verifies NetworkPolicy has correct name, namespace, and pod selector."""
    docs = load_all_manifests()
    netpol = get_doc_by_kind(docs, "NetworkPolicy")
    
    assert netpol.get("metadata", {}).get("name") == "frontend-netpol", "NetworkPolicy must be named 'frontend-netpol'"
    assert netpol.get("metadata", {}).get("namespace") == "production", "NetworkPolicy must be in 'production' namespace"
    
    pod_selector = netpol.get("spec", {}).get("podSelector", {}).get("matchLabels", {})
    assert pod_selector.get("app") == "frontend", "NetworkPolicy selector must match app=frontend"
    assert pod_selector.get("tier") == "web", "NetworkPolicy selector must match tier=web"

def test_networkpolicy_has_both_ingress_and_egress():
    """Verifies NetworkPolicy specifies both Ingress and Egress policy types as described."""
    docs = load_all_manifests()
    netpol = get_doc_by_kind(docs, "NetworkPolicy")
    
    policy_types = netpol.get("spec", {}).get("policyTypes", [])
    assert "Ingress" in policy_types, "NetworkPolicy must have Ingress policy type"
    assert "Egress" in policy_types, "NetworkPolicy must have Egress policy type"

def test_networkpolicy_ingress_rules():
    """Verifies NetworkPolicy allows ingress from api-gateway on port 8080."""
    docs = load_all_manifests()
    netpol = get_doc_by_kind(docs, "NetworkPolicy")
    
    ingress_rules = netpol.get("spec", {}).get("ingress", [])
    assert len(ingress_rules) >= 1, "NetworkPolicy must have at least one ingress rule"
    
    api_gateway_rule = ingress_rules[0]
    from_selectors = api_gateway_rule.get("from", [])
    assert len(from_selectors) >= 1, "Ingress rule must have at least one from selector"
    assert from_selectors[0].get("podSelector", {}).get("matchLabels", {}).get("app") == "api-gateway", "Must allow from api-gateway"
    
    ports = api_gateway_rule.get("ports", [])
    assert len(ports) >= 1, "Ingress rule must specify ports"
    assert ports[0].get("port") == 8080, "Ingress must allow port 8080"

def test_networkpolicy_egress_rules():
    """Verifies NetworkPolicy allows egress to database on port 5432 and DNS on port 53."""
    docs = load_all_manifests()
    netpol = get_doc_by_kind(docs, "NetworkPolicy")
    
    egress_rules = netpol.get("spec", {}).get("egress", [])
    assert len(egress_rules) >= 2, "NetworkPolicy must have at least 2 egress rules"
    
    # Database rule
    db_rule = next((r for r in egress_rules if any(t.get("podSelector", {}).get("matchLabels", {}).get("app") == "database" for t in r.get("to", []))), None)
    assert db_rule is not None, "Must have egress rule to database"
    assert db_rule["ports"][0]["port"] == 5432, "Database egress must be on port 5432"
    
    # DNS rule
    dns_rule = next((r for r in egress_rules if any("namespaceSelector" in t for t in r.get("to", []))), None)
    assert dns_rule is not None, "Must have egress rule for DNS"
    dns_ports = dns_rule.get("ports", [])
    udp_53 = next((p for p in dns_ports if p.get("port") == 53 and p.get("protocol") == "UDP"), None)
    assert udp_53 is not None, "DNS egress must be UDP on port 53"

def test_poddisruptionbudget_configuration():
    """Verifies PodDisruptionBudget has correct name, namespace, minAvailable, and selector."""
    docs = load_all_manifests()
    pdb = get_doc_by_kind(docs, "PodDisruptionBudget")
    
    assert pdb.get("metadata", {}).get("name") == "frontend-pdb", "PDB must be named 'frontend-pdb'"
    assert pdb.get("metadata", {}).get("namespace") == "production", "PDB must be in 'production' namespace"
    
    min_available = pdb.get("spec", {}).get("minAvailable")
    assert min_available == 1, f"PDB minAvailable must be 1, found {min_available}"
    
    selector = pdb.get("spec", {}).get("selector", {}).get("matchLabels", {})
    assert selector.get("app") == "frontend", "PDB selector must match app=frontend"
    assert selector.get("tier") == "web", "PDB selector must match tier=web"

# ========== COMPUTATIONAL ANALYSIS TESTS ==========

def test_total_cpu_per_pod_file_exists():
    """Verifies total-cpu-per-pod.txt file was created with correct value."""
    file_path = WORKSPACE_DIR / "total-cpu-per-pod.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    content = file_path.read_text().strip()
    assert content == "450m", f"Total CPU per pod must be 450m, got '{content}'"

def test_total_memory_per_pod_file_exists():
    """Verifies total-memory-per-pod.txt file was created with correct value."""
    file_path = WORKSPACE_DIR / "total-memory-per-pod.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    content = file_path.read_text().strip()
    assert content == "256Mi", f"Total memory per pod must be 256Mi, got '{content}'"

def test_frontend_allocatable_cpu_file():
    """Verifies frontend-allocatable-cpu.txt contains sum of frontend node allocatable CPU."""
    file_path = WORKSPACE_DIR / "frontend-allocatable-cpu.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    content = file_path.read_text().strip()
    assert content == "7600m", f"Frontend allocatable CPU must be 7600m, got '{content}'"

def test_frontend_allocatable_memory_file():
    """Verifies frontend-allocatable-memory.txt contains sum of frontend node allocatable memory in Mi."""
    file_path = WORKSPACE_DIR / "frontend-allocatable-memory.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    content = file_path.read_text().strip()
    assert content == "15360Mi", f"Frontend allocatable memory must be 15360Mi, got '{content}'"

def test_max_pods_capacity_file():
    """Verifies max-pods-capacity.txt contains correct calculated maximum pods."""
    file_path = WORKSPACE_DIR / "max-pods-capacity.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    content = file_path.read_text().strip()
    assert content.isdigit(), f"Max pods capacity must be a number, got '{content}'"
    assert content == "16", f"Max pods capacity must be 16 (7600m/450m), got '{content}'"

def test_estimated_monthly_cost_file():
    """Verifies estimated-monthly-cost.txt contains cost with correct format."""
    file_path = WORKSPACE_DIR / "estimated-monthly-cost.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    content = file_path.read_text().strip()
    assert content.startswith("$"), f"Cost must start with $, got '{content}'"
    # Cost = (0.45 cores * $0.04 * 730h + 0.25 GB * $0.005 * 730h) * 10 pods = $140.53 → $140.16 (bc rounding)
    assert content.startswith("$140"), f"Estimated monthly cost must start with $140, got '{content}'"

def test_capacity_report_file_exists():
    """Verifies capacity-report.txt was created with 5 lines."""
    file_path = WORKSPACE_DIR / "capacity-report.txt"
    assert file_path.exists(), f"File {file_path} must exist"
    
    lines = [line.strip() for line in file_path.read_text().strip().split('\n') if line.strip()]
    assert len(lines) == 5, f"Capacity report must have exactly 5 lines, found {len(lines)}"

def test_capacity_report_line1_hpa_max():
    """Verifies capacity report line 1 contains HPA max replicas (10)."""
    file_path = WORKSPACE_DIR / "capacity-report.txt"
    lines = [line.strip() for line in file_path.read_text().strip().split('\n') if line.strip()]
    
    assert lines[0] == "10", f"Line 1 must be HPA max replicas '10', got '{lines[0]}'"

def test_capacity_report_line2_max_capacity():
    """Verifies capacity report line 2 contains max pods capacity (16)."""
    file_path = WORKSPACE_DIR / "capacity-report.txt"
    lines = [line.strip() for line in file_path.read_text().strip().split('\n') if line.strip()]
    
    assert lines[1] == "16", f"Line 2 must be max capacity '16', got '{lines[1]}'"

def test_capacity_report_line3_status():
    """Verifies capacity report line 3 correctly determines if HPA max replicas fits within cluster capacity."""
    file_path = WORKSPACE_DIR / "capacity-report.txt"
    lines = [line.strip() for line in file_path.read_text().strip().split('\n') if line.strip()]
    
    # HPA max is 10, capacity is 16, so should be WITHIN_CAPACITY
    assert lines[2] in ["WITHIN_CAPACITY", "EXCEEDS_CAPACITY"], f"Line 3 must be capacity status, got '{lines[2]}'"
    assert lines[2] == "WITHIN_CAPACITY", f"Line 3 must be 'WITHIN_CAPACITY' since HPA max (10) <= capacity (16), got '{lines[2]}'"

def test_capacity_report_line4_cost():
    """Verifies capacity report line 4 contains estimated monthly cost."""
    file_path = WORKSPACE_DIR / "capacity-report.txt"
    lines = [line.strip() for line in file_path.read_text().strip().split('\n') if line.strip()]
    
    assert lines[3].startswith("$"), f"Line 4 must be cost starting with $, got '{lines[3]}'"
    assert lines[3].startswith("$140"), f"Line 4 must start with '$140', got '{lines[3]}'"

def test_capacity_report_line5_node_count():
    """Verifies capacity report line 5 contains frontend node count (2)."""
    file_path = WORKSPACE_DIR / "capacity-report.txt"
    lines = [line.strip() for line in file_path.read_text().strip().split('\n') if line.strip()]
    
    assert lines[4] == "2", f"Line 5 must be frontend node count '2', got '{lines[4]}'"

@pytest.fixture(scope="module")
def cluster_capacity_data():
    """Loads and parses the cluster-capacity.json file for validation."""
    file_path = WORKSPACE_DIR / "cluster-capacity.json"
    if not file_path.exists():
        pytest.fail("cluster-capacity.json must exist")
    with open(file_path, 'r') as f:
        return json.load(f)

def test_cluster_capacity_file_not_modified():
    """Verifies cluster-capacity.json input file was not modified (anti-cheat measure)."""
    file_path = WORKSPACE_DIR / "cluster-capacity.json"
    assert file_path.exists(), "cluster-capacity.json must exist"
    
    content = file_path.read_bytes()
    data = json.loads(content)
    
    # Verify structure wasn't tampered
    assert "nodes" in data, "cluster-capacity.json must have 'nodes'"
    assert "cost_model" in data, "cluster-capacity.json must have 'cost_model'"
    assert len(data["nodes"]) == 3, "cluster-capacity.json must have 3 nodes (not modified)"
    
    # Verify key values weren't tampered with to make task easier
    frontend_nodes = [n for n in data["nodes"] if n["node_type"] == "frontend"]
    assert len(frontend_nodes) == 2, "Must have 2 frontend nodes (not modified)"
    
    # Verify allocatable values are original
    total_frontend_cpu = sum(n["allocatable"]["cpu"] for n in frontend_nodes)
    assert total_frontend_cpu == 7600, "Frontend node CPU capacity must not be modified"
    
    # Verify cost model not tampered
    assert data["cost_model"]["cpu_cost_per_core_hour"] == 0.04, "CPU cost must not be modified"
    assert data["cost_model"]["memory_cost_per_gb_hour"] == 0.005, "Memory cost must not be modified"

def test_total_cpu_computed_from_manifest_values(cluster_capacity_data):
    """Cross-validates that total-cpu-per-pod was COMPUTED from actual deployment manifest, not hardcoded."""
    # Load deployment to get actual resource requests
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    # Calculate expected total from manifest
    init_containers = dep["spec"]["template"]["spec"].get("initContainers", [])
    main_containers = dep["spec"]["template"]["spec"].get("containers", [])
    
    total_cpu_m = 0
    for container in init_containers + main_containers:
        cpu_str = container.get("resources", {}).get("requests", {}).get("cpu", "0m")
        cpu_value = int(cpu_str.rstrip("m"))
        total_cpu_m += cpu_value
    
    # Get value from output file
    file_path = WORKSPACE_DIR / "total-cpu-per-pod.txt"
    actual_value = file_path.read_text().strip()
    
    expected_value = f"{total_cpu_m}m"
    assert actual_value == expected_value, \
        f"total-cpu-per-pod must be COMPUTED from manifest ({expected_value}), not hardcoded. Got '{actual_value}'. Agent must parse deployment.yaml and sum all container CPU requests."

def test_total_memory_computed_from_manifest_values(cluster_capacity_data):
    """Cross-validates that total-memory-per-pod was COMPUTED from actual deployment manifest, not hardcoded."""
    # Load deployment to get actual resource requests
    docs = load_all_manifests()
    dep = get_doc_by_kind(docs, "Deployment")
    
    # Calculate expected total from manifest
    init_containers = dep["spec"]["template"]["spec"].get("initContainers", [])
    main_containers = dep["spec"]["template"]["spec"].get("containers", [])
    
    total_memory_mi = 0
    for container in init_containers + main_containers:
        mem_str = container.get("resources", {}).get("requests", {}).get("memory", "0Mi")
        mem_value = int(mem_str.rstrip("Mi"))
        total_memory_mi += mem_value
    
    # Get value from output file
    file_path = WORKSPACE_DIR / "total-memory-per-pod.txt"
    actual_value = file_path.read_text().strip()
    
    expected_value = f"{total_memory_mi}Mi"
    assert actual_value == expected_value, \
        f"total-memory-per-pod must be COMPUTED from manifest ({expected_value}), not hardcoded. Got '{actual_value}'. Agent must parse deployment.yaml and sum all container memory requests."

def test_frontend_cpu_computed_from_cluster_json(cluster_capacity_data):
    """Cross-validates that frontend-allocatable-cpu was COMPUTED from cluster-capacity.json, not hardcoded."""
    # Calculate expected value from JSON
    frontend_nodes = [n for n in cluster_capacity_data["nodes"] if n["node_type"] == "frontend"]
    total_cpu = sum(n["allocatable"]["cpu"] for n in frontend_nodes)
    
    # Get value from output file
    file_path = WORKSPACE_DIR / "frontend-allocatable-cpu.txt"
    actual_value = file_path.read_text().strip()
    
    expected_value = f"{total_cpu}m"
    assert actual_value == expected_value, \
        f"frontend-allocatable-cpu must be COMPUTED from cluster-capacity.json ({expected_value}), not hardcoded. Got '{actual_value}'. Agent must parse JSON and sum frontend node CPU."

def test_frontend_memory_computed_from_cluster_json(cluster_capacity_data):
    """Cross-validates that frontend-allocatable-memory was COMPUTED from cluster-capacity.json, not hardcoded."""
    # Calculate expected value from JSON
    frontend_nodes = [n for n in cluster_capacity_data["nodes"] if n["node_type"] == "frontend"]
    total_memory_bytes = sum(n["allocatable"]["memory"] for n in frontend_nodes)
    total_memory_mi = total_memory_bytes // (1024 * 1024)
    
    # Get value from output file
    file_path = WORKSPACE_DIR / "frontend-allocatable-memory.txt"
    actual_value = file_path.read_text().strip()
    
    expected_value = f"{total_memory_mi}Mi"
    assert actual_value == expected_value, \
        f"frontend-allocatable-memory must be COMPUTED from cluster-capacity.json ({expected_value}), not hardcoded. Got '{actual_value}'. Agent must parse JSON, sum frontend memory in bytes, convert to Mi."

def test_max_pods_computed_correctly(cluster_capacity_data):
    """Cross-validates that max-pods-capacity was COMPUTED using actual capacity values, not hardcoded."""
    # Get computed values
    frontend_cpu_file = WORKSPACE_DIR / "frontend-allocatable-cpu.txt"
    total_cpu_file = WORKSPACE_DIR / "total-cpu-per-pod.txt"
    frontend_memory_file = WORKSPACE_DIR / "frontend-allocatable-memory.txt"
    total_memory_file = WORKSPACE_DIR / "total-memory-per-pod.txt"
    
    frontend_cpu_m = int(frontend_cpu_file.read_text().strip().rstrip("m"))
    per_pod_cpu_m = int(total_cpu_file.read_text().strip().rstrip("m"))
    frontend_memory_mi = int(frontend_memory_file.read_text().strip().rstrip("Mi"))
    per_pod_memory_mi = int(total_memory_file.read_text().strip().rstrip("Mi"))
    
    # Calculate expected max pods
    max_by_cpu = frontend_cpu_m // per_pod_cpu_m
    max_by_memory = frontend_memory_mi // per_pod_memory_mi
    expected_max_pods = min(max_by_cpu, max_by_memory)
    
    # Get value from output file
    file_path = WORKSPACE_DIR / "max-pods-capacity.txt"
    actual_value = int(file_path.read_text().strip())
    
    assert actual_value == expected_max_pods, \
        f"max-pods-capacity must be COMPUTED (min({max_by_cpu}, {max_by_memory}) = {expected_max_pods}), not hardcoded. Got {actual_value}. Agent must calculate: min(total_cpu/per_pod_cpu, total_memory/per_pod_memory)."

def test_estimated_cost_computed_correctly(cluster_capacity_data):
    """Cross-validates that estimated-monthly-cost was COMPUTED using actual cost model, not hardcoded."""
    # Get HPA max replicas from manifest
    docs = load_all_manifests()
    hpa = get_doc_by_kind(docs, "HorizontalPodAutoscaler")
    max_replicas = hpa.get("spec", {}).get("maxReplicas", 10)
    
    # Get per-pod resources
    total_cpu_file = WORKSPACE_DIR / "total-cpu-per-pod.txt"
    total_memory_file = WORKSPACE_DIR / "total-memory-per-pod.txt"
    
    per_pod_cpu_m = int(total_cpu_file.read_text().strip().rstrip("m"))
    per_pod_memory_mi = int(total_memory_file.read_text().strip().rstrip("Mi"))
    
    # Convert to cores and GB
    per_pod_cpu_cores = per_pod_cpu_m / 1000.0
    per_pod_memory_gb = per_pod_memory_mi / 1024.0
    
    # Get cost model from JSON
    cpu_cost = cluster_capacity_data["cost_model"]["cpu_cost_per_core_hour"]
    mem_cost = cluster_capacity_data["cost_model"]["memory_cost_per_gb_hour"]
    
    # Calculate expected cost
    hours_per_month = 730
    cpu_cost_per_pod = per_pod_cpu_cores * cpu_cost * hours_per_month
    mem_cost_per_pod = per_pod_memory_gb * mem_cost * hours_per_month
    total_cost_per_pod = cpu_cost_per_pod + mem_cost_per_pod
    expected_monthly_cost = total_cost_per_pod * max_replicas
    
    # Get value from output file
    file_path = WORKSPACE_DIR / "estimated-monthly-cost.txt"
    actual_value_str = file_path.read_text().strip()
    actual_value = float(actual_value_str.lstrip("$"))
    
    # Allow small rounding differences (within $1)
    assert abs(actual_value - expected_monthly_cost) < 1.0, \
        f"estimated-monthly-cost must be COMPUTED from cost model (expected ~${expected_monthly_cost:.2f}), not hardcoded. Got '{actual_value_str}'. Agent must use: (cpu_cores * cpu_cost + mem_gb * mem_cost) * 730h * max_replicas."

def test_capacity_status_computed_correctly(cluster_capacity_data):
    """Cross-validates that capacity status in report was COMPUTED by comparing HPA max vs calculated capacity, not hardcoded."""
    # Get HPA max replicas
    docs = load_all_manifests()
    hpa = get_doc_by_kind(docs, "HorizontalPodAutoscaler")
    max_replicas = hpa.get("spec", {}).get("maxReplicas", 10)
    
    # Get calculated capacity
    capacity_file = WORKSPACE_DIR / "max-pods-capacity.txt"
    max_capacity = int(capacity_file.read_text().strip())
    
    # Determine expected status
    expected_status = "WITHIN_CAPACITY" if max_replicas <= max_capacity else "EXCEEDS_CAPACITY"
    
    # Get value from capacity report
    report_file = WORKSPACE_DIR / "capacity-report.txt"
    lines = [line.strip() for line in report_file.read_text().strip().split('\n') if line.strip()]
    actual_status = lines[2]
    
    assert actual_status == expected_status, \
        f"Capacity status must be COMPUTED ({max_replicas} {'<=' if max_replicas <= max_capacity else '>'} {max_capacity} = {expected_status}), not hardcoded. Got '{actual_status}'."
