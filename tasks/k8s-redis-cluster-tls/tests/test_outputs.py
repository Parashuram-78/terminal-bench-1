from pathlib import Path
import yaml
import base64

MANIFEST_DIR = Path("/workspace/manifests")

def load_all():
    """Loads all non-empty YAML documents from the manifests directory."""
    docs = []
    for p in MANIFEST_DIR.glob("*.yaml"):
        with p.open() as f:
            for obj in yaml.safe_load_all(f):
                if obj:
                    docs.append(obj)
    return docs

def by_kind(docs, kind):
    """Filters documents by their 'kind'."""
    return [d for d in docs if d.get("kind") == kind]

def test_statefulset_init_container_tls_setup():
    """StatefulSet must have an initContainer named 'tls-setup' that copies TLS certificates."""
    docs = load_all()
    sts_list = by_kind(docs, "StatefulSet")
    assert sts_list, "StatefulSet is missing"
    sts = sts_list[0]
    
    pod_spec = sts["spec"]["template"]["spec"]
    init_containers = pod_spec.get("initContainers", [])
    assert len(init_containers) >= 1, "StatefulSet must have at least one initContainer"
    
    init_container = next((c for c in init_containers if c.get("name") == "tls-setup"), None)
    assert init_container is not None, "initContainer must be named 'tls-setup'"
    assert init_container.get("image") == "busybox:1.36", "tls-setup container must use busybox:1.36"
    
    command_str = " ".join(init_container.get("command", []))
    assert "cp /tls-source/tls.crt /tls-config/tls.crt" in command_str, "initContainer must copy tls.crt from /tls-source to /tls-config"
    assert "cp /tls-source/tls.key /tls-config/tls.key" in command_str, "initContainer must copy tls.key from /tls-source to /tls-config"

def test_statefulset_volumes_and_mounts():
    """StatefulSet must define correct volumes and volumeMounts for TLS setup."""
    docs = load_all()
    sts = by_kind(docs, "StatefulSet")[0]
    
    pod_spec = sts["spec"]["template"]["spec"]
    volumes = {v["name"]: v for v in pod_spec.get("volumes", [])}
    
    # Check tls-certs volume from Secret
    assert "tls-certs" in volumes, "StatefulSet must define volume 'tls-certs'"
    tls_certs_vol = volumes["tls-certs"]
    assert "secret" in tls_certs_vol, "Volume 'tls-certs' must be sourced from a Secret"
    assert tls_certs_vol["secret"].get("secretName") == "redis-tls-secret", "tls-certs volume must reference 'redis-tls-secret'"
    
    # Check tls-config emptyDir volume
    assert "tls-config" in volumes, "StatefulSet must define emptyDir volume 'tls-config'"
    assert "emptyDir" in volumes["tls-config"], "Volume 'tls-config' must be an emptyDir"
    
    # Check init container mounts
    init_container = pod_spec["initContainers"][0]
    init_mounts = {m["name"]: m for m in init_container.get("volumeMounts", [])}
    assert init_mounts.get("tls-certs", {}).get("mountPath") == "/tls-source", "initContainer must mount tls-certs at /tls-source"
    assert init_mounts.get("tls-config", {}).get("mountPath") == "/tls-config", "initContainer must mount tls-config at /tls-config"
    
    # Check main container mounts
    main_container = pod_spec["containers"][0]
    main_mounts = {m["name"]: m for m in main_container.get("volumeMounts", [])}
    assert main_mounts.get("tls-config", {}).get("mountPath") == "/tls-config", "Main Redis container must mount tls-config at /tls-config"

def test_statefulset_pvc_name_correct():
    """StatefulSet must use the correct volumeClaimTemplate name 'redis-data-claim' without typos."""
    docs = load_all()
    sts = by_kind(docs, "StatefulSet")[0]
    
    volumes = sts.get("spec", {}).get("template", {}).get("spec", {}).get("volumes", [])
    assert not any("emptyDir" in v and v.get("name") == "redis-storage" for v in volumes), "StatefulSet should not use legacy emptyDir for persistence"
    
    vct = sts.get("spec", {}).get("volumeClaimTemplates", [])
    assert vct, "StatefulSet must have volumeClaimTemplates"
    assert vct[0].get("metadata", {}).get("name") == "redis-data-claim", "volumeClaimTemplate must be named 'redis-data-claim' (not 'redis-date-claim')"

def test_deployment_uses_secret_for_password():
    """Deployment 'redis-client' must source REDIS_PASSWORD from Secret 'redis-auth-secret'."""
    docs = load_all()
    dep_list = by_kind(docs, "Deployment")
    assert dep_list, "Deployment 'redis-client' is missing"
    dep = dep_list[0]
    
    container = dep["spec"]["template"]["spec"]["containers"][0]
    env_vars = {e["name"]: e for e in container.get("env", [])}
    assert "REDIS_PASSWORD" in env_vars, "REDIS_PASSWORD environment variable must be defined"
    
    pass_source = env_vars["REDIS_PASSWORD"].get("valueFrom", {}).get("secretKeyRef")
    assert pass_source, "REDIS_PASSWORD must be sourced from a Secret (secretKeyRef), not ConfigMap"
    assert pass_source.get("name") == "redis-auth-secret", "REDIS_PASSWORD must source from 'redis-auth-secret'"
    assert pass_source.get("key") == "redis_password", "REDIS_PASSWORD must use the key 'redis_password'"

def test_secrets_have_required_keys():
    """Secrets must contain the required keys for TLS and authentication."""
    docs = load_all()
    secrets = {s.get("metadata", {}).get("name"): s for s in by_kind(docs, "Secret")}
    
    # Check redis-tls-secret
    assert "redis-tls-secret" in secrets, "Secret 'redis-tls-secret' is missing"
    tls_secret = secrets["redis-tls-secret"]
    assert "tls.crt" in tls_secret.get("data", {}), "redis-tls-secret must have 'tls.crt' key"
    assert "tls.key" in tls_secret.get("data", {}), "redis-tls-secret must have 'tls.key' key"
    
    # Verify TLS cert is not empty
    cert_data = tls_secret["data"]["tls.crt"]
    assert base64.b64decode(cert_data.encode()).decode(), "TLS certificate must not be empty"
    
    # Check redis-auth-secret
    assert "redis-auth-secret" in secrets, "Secret 'redis-auth-secret' is missing"
    auth_secret = secrets["redis-auth-secret"]
    assert "redis_password" in auth_secret.get("data", {}), "redis-auth-secret must have 'redis_password' key"
    assert "password" not in auth_secret.get("data", {}), "Old secret key 'password' should be renamed to 'redis_password'"

def test_statefulset_service_link():
    """StatefulSet's serviceName must match the name of an existing headless Service."""
    docs = load_all()
    sts = by_kind(docs, "StatefulSet")[0]
    svc_list = by_kind(docs, "Service")
    
    sts_service_name = sts["spec"].get("serviceName")
    assert sts_service_name, "StatefulSet must have a serviceName defined"
    assert sts_service_name == "redis-cluster-svc", "StatefulSet serviceName must be 'redis-cluster-svc'"
    
    matching_service = next((s for s in svc_list if s.get("metadata", {}).get("name") == sts_service_name), None)
    assert matching_service is not None, f"The service '{sts_service_name}' referenced by the StatefulSet does not exist"
    assert matching_service["spec"].get("clusterIP") == "None", f"The service '{sts_service_name}' must be headless (clusterIP: None)"

def test_configmap_tls_paths():
    """ConfigMap must specify correct TLS certificate and key paths matching the mounted location."""
    docs = load_all()
    cm_list = by_kind(docs, "ConfigMap")
    assert cm_list, "ConfigMap 'redis-config' is missing"
    cm = cm_list[0]
    
    redis_conf = cm.get("data", {}).get("redis.conf", "")
    assert redis_conf, "ConfigMap must contain 'redis.conf' data"
    
    assert "tls-cert-file /tls-config/tls.crt" in redis_conf or "tls-cert-file=/tls-config/tls.crt" in redis_conf, \
        "redis.conf must specify tls-cert-file=/tls-config/tls.crt (not /etc/ssl/redis/tls.crt)"
    assert "tls-key-file /tls-config/tls.key" in redis_conf or "tls-key-file=/tls-config/tls.key" in redis_conf, \
        "redis.conf must specify tls-key-file=/tls-config/tls.key (not /etc/ssl/redis/tls.key)"

def test_network_policy_correct():
    """NetworkPolicy must allow ingress from 'tier=application' pods on port 6379."""
    docs = load_all()
    np_list = by_kind(docs, "NetworkPolicy")
    assert np_list, "NetworkPolicy is missing"
    np = np_list[0]
    spec = np["spec"]
    
    assert spec["podSelector"]["matchLabels"]["app"] == "redis", "NetworkPolicy must select pods with 'app=redis'"
    
    ingress_rule = spec["ingress"][0]
    from_selector = ingress_rule["from"][0]["podSelector"]["matchLabels"]
    assert from_selector.get("tier") == "application", "Ingress must be from pods with 'tier=application' (not 'role=client')"
    assert "role" not in from_selector, "Incorrect 'role' label selector should be removed"
    
    port = ingress_rule["ports"][0]
    assert port.get("port") == 6379, "NetworkPolicy must allow traffic on port 6379 (not 6380)"

def test_manifest_filenames_strict():
    """Enforce exact required manifest filenames and forbid extraneous .yaml files."""
    allowed = {
        "statefulset.yaml",
        "deployment.yaml",
        "service.yaml",
        "secret.yaml",
        "configmap.yaml",
        "networkpolicy.yaml",
        "pvc.yaml",
    }
    present = {p.name for p in MANIFEST_DIR.glob("*.yaml")}
    missing = allowed - present
    extra = present - allowed
    assert not missing, f"Missing required manifest files: {missing}"
    assert not extra, f"Unexpected extra manifest files present: {extra}"

