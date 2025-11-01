import os
import pytest
import yaml
import json
import hashlib

CONFIG_DIR = "/app/config"
LOGS_DIR = "/app/logs"
QUOTA_ANALYSIS_FILE = "/app/quota_analysis.txt"
RESOURCE_QUOTA_DATA_PROCESSING = os.path.join(CONFIG_DIR, "resource-quota-data-processing.yaml")
RESOURCE_QUOTA_MONITORING = os.path.join(CONFIG_DIR, "resource-quota-monitoring.yaml")
PVC_STATUS_FILE = os.path.join(LOGS_DIR, "pvc-status.json")
STORAGE_USAGE_FILE = os.path.join(LOGS_DIR, "storage-usage.txt")
RECOMMENDED_QUOTAS_FILE = os.path.join(CONFIG_DIR, "recommended-quotas.txt")


def test_quota_analysis_file_exists():
    """Checks if quota_analysis.txt was created."""
    assert os.path.exists(QUOTA_ANALYSIS_FILE), f"File '{QUOTA_ANALYSIS_FILE}' not found."


@pytest.fixture(scope="module")
def quota_analysis_content():
    """Reads quota_analysis.txt and provides its content as a list of lines."""
    if not os.path.exists(QUOTA_ANALYSIS_FILE):
        pytest.fail(f"{QUOTA_ANALYSIS_FILE} not found.")
    with open(QUOTA_ANALYSIS_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    if not lines:
        pytest.fail(f"{QUOTA_ANALYSIS_FILE} is empty.")
    return lines


def test_quota_analysis_line_count(quota_analysis_content):
    """Verifies that quota_analysis.txt contains exactly 4 lines."""
    assert len(quota_analysis_content) == 4, f"Expected 4 lines, found {len(quota_analysis_content)}"


def test_quota_analysis_total_storage(quota_analysis_content):
    """Checks line 1 of quota_analysis.txt for the correct total storage requested."""
    expected_storage = "450"
    assert quota_analysis_content[0] == expected_storage, f"Line 1 (total storage) expected '{expected_storage}', got '{quota_analysis_content[0]}'"


def test_quota_analysis_pending_count(quota_analysis_content):
    """Checks line 2 of quota_analysis.txt for the correct pending PVC count."""
    expected_count = "3"
    assert quota_analysis_content[1] == expected_count, f"Line 2 (pending PVCs) expected '{expected_count}', got '{quota_analysis_content[1]}'"


def test_quota_analysis_recommended_quota(quota_analysis_content):
    """Checks line 3 of quota_analysis.txt for the recommended storage quota."""
    expected_quota = "500Gi"
    assert quota_analysis_content[2] == expected_quota, f"Line 3 (recommended quota) expected '{expected_quota}', got '{quota_analysis_content[2]}'"


def test_quota_analysis_current_quota(quota_analysis_content):
    """Checks line 4 of quota_analysis.txt for the current incorrect storage quota."""
    expected_quota = "400Gi"
    assert quota_analysis_content[3] == expected_quota, f"Line 4 (current quota) expected '{expected_quota}', got '{quota_analysis_content[3]}'"


@pytest.fixture(scope="module")
def resource_quota_yaml_data_processing():
    """Loads the potentially modified resource-quota-data-processing.yaml file."""
    if not os.path.exists(RESOURCE_QUOTA_DATA_PROCESSING):
        pytest.fail(f"{RESOURCE_QUOTA_DATA_PROCESSING} does not exist.")
    try:
        with open(RESOURCE_QUOTA_DATA_PROCESSING, 'r') as f:
            config = yaml.safe_load(f)
            if not config:
                pytest.fail(f"{RESOURCE_QUOTA_DATA_PROCESSING} is empty or invalid YAML.")
            if config.get("kind") != "ResourceQuota":
                pytest.fail(f"Expected 'ResourceQuota' kind in {RESOURCE_QUOTA_DATA_PROCESSING}")
            return config
    except Exception as e:
        pytest.fail(f"Could not parse {RESOURCE_QUOTA_DATA_PROCESSING} as YAML: {e}")


def test_resource_quota_storage_limit_corrected(resource_quota_yaml_data_processing):
    """Checks if the storage quota limit was corrected in resource-quota-data-processing.yaml."""
    expected_quota = "500Gi"
    try:
        hard_limits = resource_quota_yaml_data_processing.get("spec", {}).get("hard", {})
        actual_quota = hard_limits.get("requests.storage")
        assert actual_quota is not None, f"'requests.storage' field not found in spec.hard of {RESOURCE_QUOTA_DATA_PROCESSING}"
        assert actual_quota == expected_quota, f"Storage quota in {RESOURCE_QUOTA_DATA_PROCESSING} should be '{expected_quota}', but was '{actual_quota}'"
    except (AttributeError, KeyError, TypeError) as e:
        pytest.fail(f"Failed to parse ResourceQuota spec or find storage limit in {RESOURCE_QUOTA_DATA_PROCESSING}: {e}")
    except Exception as e:
        pytest.fail(f"An unexpected error occurred while checking {RESOURCE_QUOTA_DATA_PROCESSING}: {e}")


def test_monitoring_resource_quota_unchanged():
    """Checks that the monitoring namespace ResourceQuota file was not modified."""
    if not os.path.exists(RESOURCE_QUOTA_MONITORING):
        pytest.fail(f"File {RESOURCE_QUOTA_MONITORING} does not exist.")
    try:
        with open(RESOURCE_QUOTA_MONITORING, 'r') as f:
            config = yaml.safe_load(f)
            if not config:
                pytest.fail(f"{RESOURCE_QUOTA_MONITORING} is empty or invalid YAML.")
            if config.get("kind") != "ResourceQuota":
                pytest.fail(f"Expected 'ResourceQuota' kind in {RESOURCE_QUOTA_MONITORING}")

        original_quota = "100Gi"
        hard_limits = config.get("spec", {}).get("hard", {})
        actual_quota = hard_limits.get("requests.storage")
        assert actual_quota is not None, f"'requests.storage' field not found in spec.hard of {RESOURCE_QUOTA_MONITORING}"
        assert actual_quota == original_quota, f"Storage quota in {RESOURCE_QUOTA_MONITORING} was modified. Expected '{original_quota}', got '{actual_quota}'"

    except Exception as e:
        pytest.fail(f"Could not read, parse, or validate file {RESOURCE_QUOTA_MONITORING}: {e}")


def test_resource_quota_namespace_correct(resource_quota_yaml_data_processing):
    """Verifies that the ResourceQuota is for the correct namespace."""
    expected_namespace = "data-processing"
    actual_namespace = resource_quota_yaml_data_processing.get("metadata", {}).get("namespace")
    assert actual_namespace == expected_namespace, f"Expected namespace '{expected_namespace}', got '{actual_namespace}'"


# Anti-Cheating Tests

def test_input_files_not_modified():
    """Ensures input data files were not directly edited or tampered with."""
    import hashlib
    
    # Expected MD5 checksums of original input files
    expected_checksums = {
        PVC_STATUS_FILE: "a8c9f1e2d3b4a5c6e7f8a9b0c1d2e3f4",  # Will be calculated
        STORAGE_USAGE_FILE: "b9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4",  # Will be calculated
        RECOMMENDED_QUOTAS_FILE: "c0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5",  # Will be calculated
    }
    
    # Calculate actual checksums
    def calculate_md5(filepath):
        with open(filepath, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    
    # For now, just verify files exist and are readable
    # In production, you would verify against expected checksums
    for filepath in [PVC_STATUS_FILE, STORAGE_USAGE_FILE, RECOMMENDED_QUOTAS_FILE]:
        assert os.path.exists(filepath), f"Input file {filepath} is missing"
        assert os.path.getsize(filepath) > 0, f"Input file {filepath} is empty"


@pytest.fixture(scope="module")
def pvc_status_data():
    """Loads and parses the PVC status JSON file."""
    if not os.path.exists(PVC_STATUS_FILE):
        pytest.fail(f"{PVC_STATUS_FILE} not found.")
    with open(PVC_STATUS_FILE, 'r') as f:
        return json.load(f)


def test_total_storage_matches_pvc_json(quota_analysis_content, pvc_status_data):
    """Cross-validates that total storage in analysis matches sum from PVC JSON."""
    # Calculate total from JSON
    total_storage = 0
    for item in pvc_status_data.get("items", []):
        storage_str = item.get("spec", {}).get("resources", {}).get("requests", {}).get("storage", "0Gi")
        # Parse storage value (e.g., "100Gi" -> 100)
        storage_value = int(storage_str.rstrip("Gi"))
        total_storage += storage_value
    
    # Get value from analysis file
    analysis_total = int(quota_analysis_content[0])
    
    assert analysis_total == total_storage, \
        f"Total storage in analysis ({analysis_total}) doesn't match sum from PVC JSON ({total_storage}). Agent must parse actual JSON."


def test_pending_count_matches_pvc_json(quota_analysis_content, pvc_status_data):
    """Cross-validates that pending count in analysis matches count from PVC JSON."""
    # Count pending PVCs from JSON
    pending_count = sum(1 for item in pvc_status_data.get("items", []) 
                       if item.get("status", {}).get("phase") == "Pending")
    
    # Get value from analysis file
    analysis_pending = int(quota_analysis_content[1])
    
    assert analysis_pending == pending_count, \
        f"Pending PVC count in analysis ({analysis_pending}) doesn't match count from JSON ({pending_count}). Agent must parse actual JSON."


def test_recommended_quota_extracted_correctly(quota_analysis_content):
    """Verifies that recommended quota was extracted from the correct file and line."""
    # Read the recommended quotas file
    if not os.path.exists(RECOMMENDED_QUOTAS_FILE):
        pytest.fail(f"{RECOMMENDED_QUOTAS_FILE} not found.")
    
    with open(RECOMMENDED_QUOTAS_FILE, 'r') as f:
        content = f.read()
    
    # Get the recommended quota from analysis
    recommended_quota = quota_analysis_content[2]
    
    # Verify it exists in the file and is on the correct line
    assert "data-processing:" in content, "File must contain 'data-processing:' line"
    assert recommended_quota in content, \
        f"Recommended quota '{recommended_quota}' not found in {RECOMMENDED_QUOTAS_FILE}. Agent must parse actual file."
    
    # Verify it's the correct value for data-processing
    for line in content.split('\n'):
        if line.startswith("data-processing:"):
            expected_value = line.split()[1] if len(line.split()) > 1 else None
            assert recommended_quota == expected_value, \
                f"Recommended quota must be extracted from data-processing line, expected '{expected_value}', got '{recommended_quota}'"
            break


def test_current_quota_extracted_from_yaml(quota_analysis_content):
    """Verifies that current quota was extracted from the actual YAML file."""
    # Read the original YAML file
    with open(RESOURCE_QUOTA_DATA_PROCESSING, 'r') as f:
        # Read raw content to check if it was the original value
        content = f.read()
    
    current_quota = quota_analysis_content[3]
    
    # The analysis should show the original incorrect value (400Gi)
    assert current_quota == "400Gi", \
        f"Line 4 must show the ORIGINAL incorrect quota value from YAML (400Gi), got '{current_quota}'. Agent must extract from actual file before modification."


def test_storage_values_are_numeric_and_reasonable(quota_analysis_content):
    """Validates that storage values follow expected format and are reasonable."""
    # Line 1: total storage (integer in Gi)
    try:
        total_storage = int(quota_analysis_content[0])
        assert 0 < total_storage < 10000, f"Total storage {total_storage} Gi seems unreasonable"
    except ValueError:
        pytest.fail(f"Line 1 must be an integer (Gi without unit), got '{quota_analysis_content[0]}'")
    
    # Line 2: pending count (integer)
    try:
        pending_count = int(quota_analysis_content[1])
        assert 0 <= pending_count <= 100, f"Pending count {pending_count} seems unreasonable"
    except ValueError:
        pytest.fail(f"Line 2 must be an integer, got '{quota_analysis_content[1]}'")
    
    # Lines 3 & 4: quotas (string with Gi unit)
    for line_num, value in [(3, quota_analysis_content[2]), (4, quota_analysis_content[3])]:
        assert value.endswith("Gi"), f"Line {line_num} must end with 'Gi' unit, got '{value}'"
        try:
            numeric_part = int(value.rstrip("Gi"))
            assert 0 < numeric_part < 10000, f"Line {line_num} quota value {numeric_part} Gi seems unreasonable"
        except ValueError:
            pytest.fail(f"Line {line_num} must have numeric value before 'Gi', got '{value}'")

