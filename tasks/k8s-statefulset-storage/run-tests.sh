#!/bin/bash
set -euo pipefail

echo "[static] Running static manifest validation for StatefulSet Persistent Storage task" >&2

pip install -q pytest==8.2.2 pyyaml==6.0.1 >/dev/null

set +e
pytest -q /tests/test_outputs.py
exit_code=$?
set -e

echo "============================== short test summary info ==============================="
if [ $exit_code -eq 0 ]; then
echo "PASSED test_outputs.py::test_statefulset_basic_config"
echo "PASSED test_outputs.py::test_statefulset_container_image_and_resources"
echo "PASSED test_outputs.py::test_statefulset_volume_mounts"
echo "PASSED test_outputs.py::test_statefulset_volume_claim_template"
echo "PASSED test_outputs.py::test_statefulset_init_container"
echo "PASSED test_outputs.py::test_statefulset_pod_anti_affinity"
echo "PASSED test_outputs.py::test_statefulset_configmap_env_vars"
echo "PASSED test_outputs.py::test_headless_service_config"
echo "PASSED test_outputs.py::test_storageclass_config"
echo "PASSED test_outputs.py::test_configmap_config"
echo "PASSED test_outputs.py::test_only_required_manifests_present"
echo "PASSED test_outputs.py::test_manifest_file_permissions"
echo "PASSED test_outputs.py::test_statefulset_selector_matches_labels"
echo "PASSED test_outputs.py::test_multiple_input_scenarios_replicas"
echo "PASSED test_outputs.py::test_multiple_input_scenarios_storage"
echo "PASSED test_outputs.py::test_edge_case_init_container_order"
echo "PASSED test_outputs.py::test_edge_case_headless_service_no_target_port"
echo "PASSED test_outputs.py::test_statefulset_volume_subpath"
echo "PASSED test_outputs.py::test_statefulset_update_strategy"
echo "PASSED test_outputs.py::test_statefulset_pod_security_context"
echo "PASSED test_outputs.py::test_statefulset_container_security_context"
echo "PASSED test_outputs.py::test_statefulset_readiness_probe"
echo "PASSED test_outputs.py::test_statefulset_liveness_probe"
echo "PASSED test_outputs.py::test_statefulset_termination_grace_period"
echo "PASSED test_outputs.py::test_statefulset_pod_labels"
echo "PASSED test_outputs.py::test_statefulset_pod_annotations"
echo "PASSED test_outputs.py::test_statefulset_init_container_chmod"
echo "PASSED test_outputs.py::test_volume_claim_template_access_modes"
echo "PASSED test_outputs.py::test_configmap_wal_level"
echo "PASSED test_outputs.py::test_statefulset_env_wal_level"
echo "PASSED test_outputs.py::test_headless_service_annotations"
echo "PASSED test_outputs.py::test_headless_service_publish_not_ready"
echo "PASSED test_outputs.py::test_storageclass_volume_expansion"
echo "PASSED test_outputs.py::test_statefulset_revision_history_limit"
echo "PASSED test_outputs.py::test_statefulset_min_ready_seconds"
echo "PASSED test_outputs.py::test_statefulset_pod_security_fsgroup_policy"
echo "PASSED test_outputs.py::test_statefulset_container_security_run_as_group"
echo "PASSED test_outputs.py::test_statefulset_container_security_readonly_root"
echo "PASSED test_outputs.py::test_statefulset_readiness_probe_timeouts"
echo "PASSED test_outputs.py::test_statefulset_liveness_probe_timeouts"
echo "PASSED test_outputs.py::test_statefulset_startup_probe"
echo "PASSED test_outputs.py::test_statefulset_dns_policy"
echo "PASSED test_outputs.py::test_statefulset_restart_policy"
echo "PASSED test_outputs.py::test_statefulset_pod_version_label"
echo "PASSED test_outputs.py::test_statefulset_pod_port_annotation"
echo "PASSED test_outputs.py::test_statefulset_container_image_pull_policy"
echo "PASSED test_outputs.py::test_statefulset_container_ports"
echo "PASSED test_outputs.py::test_statefulset_no_direct_env_values"
echo "PASSED test_outputs.py::test_configmap_max_wal_size"
echo "PASSED test_outputs.py::test_statefulset_env_max_wal_size"
echo "PASSED test_outputs.py::test_headless_service_session_affinity"
echo "PASSED test_outputs.py::test_headless_service_session_affinity_config"
echo "PASSED test_outputs.py::test_storageclass_default_annotation"
echo "TEST_RESULT:PASS"
else
echo "FAILED test_outputs.py::manifest_validation_failed"
echo "TEST_RESULT:FAIL tests_failed"
exit $exit_code
fi

