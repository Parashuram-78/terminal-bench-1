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

def test_statefulset_pvc_and_init_container():
    """StatefulSet must use a PVC and have a correctly configured initContainer."""
    docs = load_all()
    sts_list = by_kind(docs, "StatefulSet")
    assert sts_list, "StatefulSet is missing"
    sts = sts_list[0]
    
    volumes = sts.get("spec", {}).get("template", {}).get("spec", {}).get("volumes", [])
    assert not any("emptyDir" in v and v.get("name") == "db-storage" for v in volumes), "StatefulSet must not use legacy emptyDir for persistence"
    vct = sts.get("spec", {}).get("volumeClaimTemplates", [])
    assert vct, "StatefulSet must have volumeClaimTemplates"
    assert vct[0].get("metadata", {}).get("name") == "db-data-claim", "volumeClaimTemplate must be named 'db-data-claim'"
    
    pod_spec = sts["spec"]["template"]["spec"]
    init_containers = pod_spec.get("initContainers", [])
    assert len(init_containers) == 1, "StatefulSet must have exactly one initContainer"
    init_container = init_containers[0]
    assert init_container.get("name") == "password-init", "initContainer must be named 'password-init'"
    
    init_env = {e["name"]: e for e in init_container.get("env", [])}
    assert "DB_PASS" in init_env, "initContainer must have DB_PASS env var"
    env_source = init_env["DB_PASS"].get("valueFrom", {}).get("configMapKeyRef", {})
    assert env_source.get("name") == "db-config" and env_source.get("key") == "DB_PASS", "initContainer must source DB_PASS from db-config ConfigMap"
    
    command_str = " ".join(init_container.get("command", []))
    assert "echo -n \"$DB_PASS\" > /password-vol/password" in command_str, "initContainer command is incorrect"

    pod_volumes = {v["name"]: v for v in pod_spec.get("volumes", [])}
    assert "password-vol" in pod_volumes and "emptyDir" in pod_volumes["password-vol"], "A shared emptyDir volume named 'password-vol' must exist"
    
    init_mounts = {m["name"]: m for m in init_container.get("volumeMounts", [])}
    assert init_mounts.get("password-vol", {}).get("mountPath") == "/password-vol", "initContainer must mount 'password-vol'"
    
    main_container = pod_spec["containers"][0]
    main_mounts = {m["name"]: m for m in main_container.get("volumeMounts", [])}
    assert main_mounts.get("password-vol", {}).get("mountPath") == "/password-vol", "Main container must mount 'password-vol'"
    main_env = {e["name"]: e for e in main_container.get("env", [])}
    assert main_env.get("POSTGRES_PASSWORD_FILE", {}).get("value") == "/password-vol/password", "POSTGRES_PASSWORD_FILE must point to the file in the shared volume"

def test_backend_sources_secret_env():
    """Deployment 'backend-app' must source DB_PASSWORD env var from the 'database-secret' Secret."""
    docs = load_all()
    dep_list = by_kind(docs, "Deployment")
    assert dep_list, "Deployment 'backend-app' is missing"
    dep = dep_list[0]
    
    container = dep["spec"]["template"]["spec"]["containers"][0]
    env_vars = {e["name"]: e for e in container.get("env", [])}
    assert "DB_PASSWORD" in env_vars, "DB_PASSWORD environment variable is not defined"
    
    pass_source = env_vars["DB_PASSWORD"].get("valueFrom", {}).get("secretKeyRef")
    assert pass_source, "DB_PASSWORD must be sourced from a Secret (secretKeyRef)"
    assert pass_source.get("name") == "database-secret", "DB_PASSWORD must source from 'database-secret'"
    assert pass_source.get("key") == "db_password", "DB_PASSWORD must use the key 'db_password'"

def test_secret_has_correct_key():
    """Secret 'database-secret' must contain the key 'db_password' and not the old key."""
    docs = load_all()
    secret_list = by_kind(docs, "Secret")
    assert secret_list, "Secret 'database-secret' is missing"
    secret = secret_list[0]
    
    assert "db_password" in secret.get("data", {}), "Secret must have data key 'db_password'"
    assert "password" not in secret.get("data", {}), "Old secret key 'password' should be renamed or removed"
    value = secret["data"]["db_password"]
    assert base64.b64decode(value.encode()).decode(), "Secret value must not be empty"

def test_statefulset_service_link():
    """The StatefulSet's serviceName must match the metadata.name of an existing headless Service."""
    docs = load_all()
    sts = by_kind(docs, "StatefulSet")[0]
    svc_list = by_kind(docs, "Service")
    
    sts_service_name = sts["spec"].get("serviceName")
    assert sts_service_name, "StatefulSet must have a serviceName defined"
    
    matching_service = next((s for s in svc_list if s.get("metadata", {}).get("name") == sts_service_name), None)
    assert matching_service is not None, f"The service '{sts_service_name}' referenced by the StatefulSet does not exist"
    assert matching_service["spec"].get("clusterIP") == "None", f"The service '{sts_service_name}' must be headless (clusterIP: None)"

def test_network_policy_correct():
    """NetworkPolicy 'db-netpol' must allow ingress from 'layer=backend' on port 5432."""
    docs = load_all()
    np_list = by_kind(docs, "NetworkPolicy")
    assert np_list, "NetworkPolicy is missing"
    np = np_list[0]
    spec = np["spec"]
    
    assert spec["podSelector"]["matchLabels"]["purpose"] == "database", "NetworkPolicy must select pods with 'purpose=database'"
    
    ingress_rule = spec["ingress"][0]
    from_selector = ingress_rule["from"][0]["podSelector"]["matchLabels"]
    assert from_selector.get("layer") == "backend", "Ingress must be from pods with 'layer=backend'"
    assert "role" not in from_selector, "Incorrect 'role' label selector should be removed"
    
    port = ingress_rule["ports"][0]
    assert port.get("port") == 5432, "NetworkPolicy must allow traffic on port 5432"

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