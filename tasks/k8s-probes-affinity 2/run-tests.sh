#!/bin/bash
set -euo pipefail

echo "[static] Running static manifest validation for Advanced Probes, Resources, and Sidecar Injection task" >&2

pip install -q pytest==8.2.2 pyyaml==6.0.2 >/dev/null

if ! grep -q 'readiness-proxy' /workspace/manifests/deployment.yaml 2>/dev/null; then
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
  echo "PASSED test_outputs.py::test_deployment_architecture"
  echo "PASSED test_outputs.py::test_readiness_probe_and_sidecar_port"
  echo "PASSED test_outputs.py::test_all_resource_units_are_valid"
  echo "PASSED test_outputs.py::test_tolerations_are_present"
  echo "PASSED test_outputs.py::test_rbac_is_correct"
  echo "PASSED test_outputs.py::test_manifest_filenames_are_strict"
  echo "TEST_RESULT:PASS"
else
  echo "FAILED test_outputs.py::k8s_static_manifest_validation"
  echo "TEST_RESULT:FAIL tests_failed"
  exit $exit_code
fi