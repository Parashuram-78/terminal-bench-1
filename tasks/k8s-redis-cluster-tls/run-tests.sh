#!/bin/bash
set -euo pipefail

echo "[static] Running static manifest validation for Redis TLS cluster task" >&2

# Install test dependencies
pip install -q pytest==8.2.2 pyyaml==6.0.2 >/dev/null

# Run tests
set +e
pytest -q /tests/test_outputs.py
exit_code=$?
set -e

echo "============================== short test summary info ==============================="
if [ $exit_code -eq 0 ]; then
  echo "PASSED test_outputs.py::test_statefulset_init_container_tls_setup"
  echo "PASSED test_outputs.py::test_statefulset_volumes_and_mounts"
  echo "PASSED test_outputs.py::test_statefulset_pvc_name_correct"
  echo "PASSED test_outputs.py::test_deployment_uses_secret_for_password"
  echo "PASSED test_outputs.py::test_secrets_have_required_keys"
  echo "PASSED test_outputs.py::test_statefulset_service_link"
  echo "PASSED test_outputs.py::test_configmap_tls_paths"
  echo "PASSED test_outputs.py::test_network_policy_correct"
  echo "PASSED test_outputs.py::test_manifest_filenames_strict"
  echo "TEST_RESULT:PASS"
else
  echo "FAILED test_outputs.py::k8s_redis_tls_manifest_validation"
  echo "TEST_RESULT:FAIL tests_failed"
  exit $exit_code
fi

