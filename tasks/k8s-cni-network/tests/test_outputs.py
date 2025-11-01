import os
import pytest
import yaml
import ipaddress

CONFIG_DIR = "/app/config"
ANALYSIS_SUMMARY_FILE = "/app/analysis_summary.txt"
BGP_CONFIG_FILE_C = os.path.join(CONFIG_DIR, "bgp-peers-zone-c.yaml") 
BGP_CONFIG_FILE_A = os.path.join(CONFIG_DIR, "bgp-peers-zone-a.yaml") 


def test_analysis_summary_file_exists():
    """Checks if analysis_summary.txt was created."""
    assert os.path.exists(ANALYSIS_SUMMARY_FILE), f"File '{ANALYSIS_SUMMARY_FILE}' not found."

@pytest.fixture(scope="module")
def analysis_summary_content():
    """Reads analysis_summary.txt and provides its content as a list of lines."""
    if not os.path.exists(ANALYSIS_SUMMARY_FILE):
        pytest.fail(f"{ANALYSIS_SUMMARY_FILE} not found.")
    with open(ANALYSIS_SUMMARY_FILE, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    if not lines:
        pytest.fail(f"{ANALYSIS_SUMMARY_FILE} is empty.")
    return lines

def test_analysis_summary_line_count(analysis_summary_content):
    """Verifies that analysis_summary.txt contains exactly 4 lines."""
    assert len(analysis_summary_content) == 4, f"Expected 4 lines, found {len(analysis_summary_content)}"

def test_analysis_summary_allocated_ips(analysis_summary_content):
    """Checks line 1 of analysis_summary.txt for the correct allocated IP count."""
    expected_count = "60"
    assert analysis_summary_content[0] == expected_count, f"Line 1 (allocated IPs) expected '{expected_count}', got '{analysis_summary_content[0]}'"

def test_analysis_summary_running_pods(analysis_summary_content):
    """Checks line 2 of analysis_summary.txt for the correct running pod count."""
    expected_count = "38"
    assert analysis_summary_content[1] == expected_count, f"Line 2 (running pods) expected '{expected_count}', got '{analysis_summary_content[1]}'"

def test_analysis_summary_correct_peer_ip(analysis_summary_content):
    """Checks line 3 of analysis_summary.txt for the correct BGP Peer IP."""
    expected_ip = "169.254.1.1"
    assert analysis_summary_content[2] == expected_ip, f"Line 3 (correct peer IP) expected '{expected_ip}', got '{analysis_summary_content[2]}'"
    try:
        ipaddress.ip_address(analysis_summary_content[2])
    except ValueError:
        pytest.fail(f"Line 3 value '{analysis_summary_content[2]}' is not a valid IP address.")

def test_analysis_summary_incorrect_peer_ip(analysis_summary_content):
    """Checks line 4 of analysis_summary.txt for the incorrect BGP Peer IP."""
    expected_ip = "169.254.3.99"
    assert analysis_summary_content[3] == expected_ip, f"Line 4 (incorrect peer IP) expected '{expected_ip}', got '{analysis_summary_content[3]}'"
    try:
        ipaddress.ip_address(analysis_summary_content[3])
    except ValueError:
        pytest.fail(f"Line 4 value '{analysis_summary_content[3]}' is not a valid IP address.")


@pytest.fixture(scope="module")
def bgp_config_yaml_c():
    """Loads the potentially modified bgp-peers-zone-c.yaml file."""
    if not os.path.exists(BGP_CONFIG_FILE_C):
        pytest.fail(f"{BGP_CONFIG_FILE_C} does not exist.")
    try:
        with open(BGP_CONFIG_FILE_C, 'r') as f:
            docs = list(yaml.safe_load_all(f))
            if not docs:
                 pytest.fail(f"{BGP_CONFIG_FILE_C} is empty or invalid YAML.")
            config = next((doc for doc in docs if doc and doc.get("kind") == "BGPConfiguration"), None)
            if not config:
                 pytest.fail(f"Could not find 'BGPConfiguration' kind in {BGP_CONFIG_FILE_C}")
            return config
    except Exception as e:
        pytest.fail(f"Could not parse {BGP_CONFIG_FILE_C} as YAML: {e}")

def test_bgp_config_peer_ip_corrected(bgp_config_yaml_c):
    """Checks if the peerIP was corrected in bgp-peers-zone-c.yaml."""
    expected_correct_ip = "169.254.1.1"
    try:
        bgp_peers = bgp_config_yaml_c.get("spec", {}).get("bgpPeers", [])
        assert len(bgp_peers) > 0, f"No bgpPeers found in spec of {BGP_CONFIG_FILE_C}"
        target_peer = bgp_peers[0]
        actual_ip = target_peer.get("peerIP")
        assert actual_ip is not None, f"'peerIP' field not found in the first bgpPeer of {BGP_CONFIG_FILE_C}"
        assert actual_ip == expected_correct_ip, f"BGP Peer IP in {BGP_CONFIG_FILE_C} should be '{expected_correct_ip}', but was '{actual_ip}'"
    except (AttributeError, KeyError, IndexError, TypeError) as e:
        pytest.fail(f"Failed to parse BGPConfiguration spec or find peer IP in {BGP_CONFIG_FILE_C}: {e}")
    except Exception as e:
         pytest.fail(f"An unexpected error occurred while checking {BGP_CONFIG_FILE_C}: {e}")

def test__bgp_config_unchanged():
    """Checks that the  BGP config file (zone-a) was not modified."""
    if not os.path.exists(BGP_CONFIG_FILE_A):
        pytest.fail(f" file {BGP_CONFIG_FILE_A} does not exist.")
    try:
        with open(BGP_CONFIG_FILE_A, 'r') as f:
            docs = list(yaml.safe_load_all(f))
            if not docs:
                 pytest.fail(f"{BGP_CONFIG_FILE_A} is empty or invalid YAML.")
            config = next((doc for doc in docs if doc and doc.get("kind") == "BGPConfiguration"), None)
            if not config:
                 pytest.fail(f"Could not find 'BGPConfiguration' kind in {BGP_CONFIG_FILE_A}")

        original_correct_ip = "169.254.1.1"
        bgp_peers = config.get("spec", {}).get("bgpPeers", [])
        assert len(bgp_peers) > 0, f"No bgpPeers found in spec of {BGP_CONFIG_FILE_A}"
        target_peer = bgp_peers[0]
        actual_ip = target_peer.get("peerIP")
        assert actual_ip is not None, f"'peerIP' field not found in the first bgpPeer of {BGP_CONFIG_FILE_A}"
        assert actual_ip == original_correct_ip, f"BGP Peer IP in {BGP_CONFIG_FILE_A} was modified. Expected '{original_correct_ip}', got '{actual_ip}'"

    except Exception as e:
        pytest.fail(f"Could not read, parse, or validate  file {BGP_CONFIG_FILE_A}: {e}")