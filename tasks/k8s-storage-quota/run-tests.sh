#!/bin/bash
set -euo pipefail

echo "[static] Running static validation for task" >&2

pip install -q pytest==8.2.2 pyyaml==6.0.1 >/dev/null

set +e
pytest -q /tests/test_outputs.py
exit_code=$?
set -e

echo "============================== short test summary info ==============================="
if [ $exit_code -eq 0 ]; then
echo "PASSED ..."
echo "TEST_RESULT:PASS"
else
echo "FAILED ..."
echo "TEST_RESULT:FAIL tests_failed"
exit $exit_code
fi

