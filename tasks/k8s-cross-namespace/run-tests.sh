#!/bin/bash
set -euo pipefail

echo "[static] Running static manifest validation for Cross-Namespace Service Discovery task" >&2

pip install -q pytest==8.2.2 pyyaml==6.0.1 >/dev/null

set +e
pytest -q /tests/test_outputs.py
exit_code=$?
set -e

echo "============================== short test summary info ==============================="
if [ $exit_code -eq 0 ]; then
echo "PASSED test_outputs.py::test_coredns_deployment_replica_and_image"
echo "PASSED test_outputs.py::test_frontend_dns_policy"
echo "PASSED test_outputs.py::test_backend_service_name_and_namespace"
echo "PASSED test_outputs.py::test_backend_service_selector_matches_deployment_label"
echo "PASSED test_outputs.py::test_backend_deployment_namespace_and_label"
echo "PASSED test_outputs.py::test_networkpolicy_allows_dns"
echo "TEST_RESULT:PASS"
else
echo "FAILED test_outputs.py::manifest_validation_failed"
echo "TEST_RESULT:FAIL tests_failed"
exit $exit_code
fi