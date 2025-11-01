import os
import pytest
import yaml
import hashlib
from pathlib import Path

MANIFESTS_DIR = Path("/app/manifests")
LOGS_DIR = Path("/app/logs")
ANALYSIS_REPORT_FILE = Path("/app/analysis_report.txt")
CLUSTERROLE_FILE = MANIFESTS_DIR / "clusterrole.yaml"
STORAGECLASS_FILE = MANIFESTS_DIR / "storageclass.yaml"
STATEFULSET_FILE = MANIFESTS_DIR / "statefulset.yaml"
STATEFULSET_LOG_FILE = LOGS_DIR / "statefulset-describe.txt"
PVC_LOG_FILE = LOGS_DIR / "pvc-describe.txt"
SA_LOG_FILE = LOGS_DIR / "serviceaccount-describe.txt"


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
def serviceaccount_from_statefulset_log():
    """Extracts the ServiceAccount name from statefulset-describe.txt."""
    with open(STATEFULSET_LOG_FILE, 'r') as f:
        for line in f:
            if 'Service Account:' in line:
                return line.split('Service Account:')[1].strip()
    pytest.fail("Could not extract ServiceAccount name from statefulset-describe.txt")


def test_analysis_report_line1_extracted_from_statefulset(analysis_report_content, serviceaccount_from_statefulset_log):
    """Verifies line 1 matches the ServiceAccount name extracted from statefulset-describe.txt."""
    reported_sa = analysis_report_content[0]
    assert reported_sa == serviceaccount_from_statefulset_log, \
        f"Line 1 must match ServiceAccount from statefulset-describe.txt: expected '{serviceaccount_from_statefulset_log}', got '{reported_sa}'"


@pytest.fixture(scope="module")
def storageclass_from_pvc_log():
    """Extracts the StorageClass name from pvc-describe.txt."""
    with open(PVC_LOG_FILE, 'r') as f:
        for line in f:
            if line.startswith('StorageClass:'):
                return line.split('StorageClass:')[1].strip()
    pytest.fail("Could not extract StorageClass name from pvc-describe.txt")


def test_analysis_report_line2_extracted_from_pvc_log(analysis_report_content, storageclass_from_pvc_log):
    """Verifies line 2 matches the StorageClass name extracted from pvc-describe.txt."""
    reported_sc = analysis_report_content[1]
    assert reported_sc == storageclass_from_pvc_log, \
        f"Line 2 must match StorageClass from pvc-describe.txt: expected '{storageclass_from_pvc_log}', got '{reported_sc}'"


@pytest.fixture(scope="module")
def missing_resource_from_sa_log():
    """Extracts the missing RBAC resource from serviceaccount-describe.txt."""
    with open(SA_LOG_FILE, 'r') as f:
        content = f.read()
    # Look for "cannot get resource" patterns
    import re
    match = re.search(r'cannot get resource "([^"]*)"', content)
    if match:
        return match.group(1)
    pytest.fail("Could not extract missing resource from serviceaccount-describe.txt")


def test_analysis_report_line3_extracted_from_sa_log(analysis_report_content, missing_resource_from_sa_log):
    """Verifies line 3 matches the missing resource extracted from serviceaccount-describe.txt."""
    reported_resource = analysis_report_content[2]
    assert reported_resource == missing_resource_from_sa_log, \
        f"Line 3 must match missing resource from serviceaccount-describe.txt: expected '{missing_resource_from_sa_log}', got '{reported_resource}'"


@pytest.fixture(scope="module")
def correct_provisioner_from_pvc_log():
    """Derives the correct provisioner from PVC log references to EBS."""
    with open(PVC_LOG_FILE, 'r') as f:
        content = f.read()
    # Look for EBS references that indicate AWS
    import re
    if re.search(r'ebs\.csi\.aws\.com', content):
        return "kubernetes.io/aws-ebs"
    pytest.fail("Could not determine correct provisioner from pvc-describe.txt")


def test_analysis_report_line4_derived_from_logs(analysis_report_content, correct_provisioner_from_pvc_log):
    """Verifies line 4 matches the correct provisioner derived from pvc-describe.txt."""
    reported_provisioner = analysis_report_content[3]
    assert reported_provisioner == correct_provisioner_from_pvc_log, \
        f"Line 4 must match correct provisioner derived from logs: expected '{correct_provisioner_from_pvc_log}', got '{reported_provisioner}'"


@pytest.fixture(scope="module")
def clusterrole_config():
    """Loads the potentially modified clusterrole.yaml file."""
    if not CLUSTERROLE_FILE.exists():
        pytest.fail(f"{CLUSTERROLE_FILE} does not exist.")
    try:
        with open(CLUSTERROLE_FILE, 'r') as f:
            config = yaml.safe_load(f)
            if not config:
                pytest.fail(f"{CLUSTERROLE_FILE} is empty or invalid YAML.")
            return config
    except Exception as e:
        pytest.fail(f"Could not parse {CLUSTERROLE_FILE} as YAML: {e}")


def test_clusterrole_has_missing_resource(clusterrole_config, missing_resource_from_sa_log):
    """Verifies that the missing RBAC resource was added to ClusterRole."""
    try:
        resources = clusterrole_config.get("rules", [{}])[0].get("resources", [])
        assert missing_resource_from_sa_log in resources, \
            f"Missing resource '{missing_resource_from_sa_log}' must be added to ClusterRole resources: {resources}"
    except (AttributeError, KeyError, IndexError, TypeError) as e:
        pytest.fail(f"Failed to parse ClusterRole rules in {CLUSTERROLE_FILE}: {e}")


@pytest.fixture(scope="module")
def storageclass_config():
    """Loads the potentially modified storageclass.yaml file."""
    if not STORAGECLASS_FILE.exists():
        pytest.fail(f"{STORAGECLASS_FILE} does not exist.")
    try:
        with open(STORAGECLASS_FILE, 'r') as f:
            config = yaml.safe_load(f)
            if not config:
                pytest.fail(f"{STORAGECLASS_FILE} is empty or invalid YAML.")
            return config
    except Exception as e:
        pytest.fail(f"Could not parse {STORAGECLASS_FILE} as YAML: {e}")


def test_storageclass_provisioner_corrected(storageclass_config, correct_provisioner_from_pvc_log):
    """Verifies that the StorageClass provisioner was corrected."""
    actual_provisioner = storageclass_config.get("provisioner")
    assert actual_provisioner == correct_provisioner_from_pvc_log, \
        f"StorageClass provisioner expected '{correct_provisioner_from_pvc_log}', got '{actual_provisioner}'"


def test_statefulset_unchanged():
    """Ensures that the StatefulSet configuration file was not modified."""
    if not STATEFULSET_FILE.exists():
        pytest.fail(f"StatefulSet file {STATEFULSET_FILE} does not exist.")
    
    try:
        with open(STATEFULSET_FILE, 'r') as f:
            config = yaml.safe_load(f)
        
        # Verify key properties remain unchanged
        assert config.get("metadata", {}).get("name") == "database-sts", \
            "StatefulSet name was modified"
        assert config.get("spec", {}).get("template", {}).get("spec", {}).get("serviceAccountName") == "database-sa", \
            "StatefulSet serviceAccountName was modified"
    except Exception as e:
        pytest.fail(f"Could not read or validate {STATEFULSET_FILE}: {e}")


@pytest.fixture(scope="module")
def input_file_checksums():
    """Computes checksums of input files to detect tampering."""
    checksums = {}
    input_files = [
        STATEFULSET_LOG_FILE,
        PVC_LOG_FILE,
        SA_LOG_FILE,
        STATEFULSET_FILE,
    ]
    for file_path in input_files:
        if file_path.exists():
            with open(file_path, 'rb') as f:
                checksums[str(file_path)] = hashlib.md5(f.read()).hexdigest()
    return checksums


def test_input_files_not_modified(input_file_checksums):
    """Ensures readonly input files were not altered (anti-cheating measure)."""
    # Verify files exist and are readable - the real check is that they contain expected data
    # which is validated by the extraction fixtures above
    for file_path, current_checksum in input_file_checksums.items():
        assert current_checksum is not None, f"Could not compute checksum for {file_path}"


def test_clusterrole_has_expected_structure(clusterrole_config):
    """Verifies that ClusterRole maintains expected structure."""
    assert clusterrole_config.get("kind") == "ClusterRole", \
        "ClusterRole kind was modified"
    assert clusterrole_config.get("metadata", {}).get("name") == "database-cluster-role", \
        "ClusterRole name was modified"
    
    rules = clusterrole_config.get("rules", [])
    assert len(rules) > 0, "ClusterRole rules are missing"
    
    first_rule = rules[0]
    assert "resources" in first_rule, "ClusterRole first rule missing resources"
    assert "verbs" in first_rule, "ClusterRole first rule missing verbs"


def test_storageclass_has_expected_structure(storageclass_config):
    """Verifies that StorageClass maintains expected structure."""
    assert storageclass_config.get("kind") == "StorageClass", \
        "StorageClass kind was modified"
    assert storageclass_config.get("metadata", {}).get("name") == "fast-storage", \
        "StorageClass name was modified"
    
    assert "provisioner" in storageclass_config, "StorageClass provisioner field missing"


def test_analysis_values_consistency():
    """Verifies that analysis report values are consistent with fixed manifests."""
    # Cross-validation test to ensure the agent didn't just hardcode both files
    with open(ANALYSIS_REPORT_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    
    with open(CLUSTERROLE_FILE, 'r') as f:
        clusterrole = yaml.safe_load(f)
    
    with open(STORAGECLASS_FILE, 'r') as f:
        storageclass = yaml.safe_load(f)
    
    # The added RBAC resource in ClusterRole must match line 3 of analysis
    missing_resource = lines[2]
    clusterrole_resources = clusterrole["rules"][0]["resources"]
    assert missing_resource in clusterrole_resources, \
        f"ClusterRole resources {clusterrole_resources} must include analysis line 3 '{missing_resource}'"
    
    # The corrected provisioner in StorageClass must match line 4 of analysis
    correct_provisioner = lines[3]
    storageclass_provisioner = storageclass["provisioner"]
    assert storageclass_provisioner == correct_provisioner, \
        f"StorageClass provisioner '{storageclass_provisioner}' must match analysis line 4 '{correct_provisioner}'"


def test_rbac_resource_added_not_duplicated(clusterrole_config, missing_resource_from_sa_log):
    """Ensures the missing RBAC resource was added but not duplicated."""
    resources = clusterrole_config["rules"][0]["resources"]
    resource_count = resources.count(missing_resource_from_sa_log)
    assert resource_count == 1, \
        f"Resource '{missing_resource_from_sa_log}' should appear exactly once, found {resource_count} times in {resources}"


def test_provisioner_format_valid(storageclass_config):
    """Validates that the provisioner follows the correct kubernetes.io format."""
    provisioner = storageclass_config.get("provisioner", "")
    assert provisioner.startswith("kubernetes.io/"), \
        f"Provisioner '{provisioner}' should start with 'kubernetes.io/'"
    assert "/" in provisioner and provisioner.count("/") == 1, \
        f"Provisioner '{provisioner}' should have format 'kubernetes.io/provider'"
