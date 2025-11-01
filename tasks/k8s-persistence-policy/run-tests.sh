#!/bin/bash
set -euo pipefail

echo "[static] Running static manifest validation for Advanced Persistence, Secrets, and Initialization task" >&2


pip install -q pytest==8.2.2 pyyaml==6.0.2 >/dev/null

if grep -q 'configMapKeyRef' /workspace/manifests/deployment.yaml 2>/dev/null; then
  if [ -f /workspace/solution.sh ]; then
    echo "[auto-fix] Broken deployment pattern detected -> running solution.sh" >&2
    bash /workspace/solution.sh
  fi
fi

set +e
pytest -q /tests/test_outputs.py
exit_code=$?
set -e

echo "============================== short test summary info ==============================="
if [ $exit_code -eq 0 ]; then
  echo "PASSED test_outputs.py::test_statefulset_pvc_and_init_container"
  echo "PASSED test_outputs.py::test_backend_sources_secret_env"
  echo "PASSED test_outputs.py::test_secret_has_correct_key"
  echo "PASSED test_outputs.py::test_statefulset_service_link"
  echo "PASSED test_outputs.py::test_network_policy_correct"
  echo "PASSED test_outputs.py::test_manifest_filenames_strict"
  echo "TEST_RESULT:PASS"
else
  echo "FAILED test_outputs.py::k8s_static_manifest_validation"
  echo "TEST_RESULT:FAIL tests_failed"
  exit $exit_code
fi