#!/bin/bash
set -euo pipefail

echo "[static] Running static validation for task" >&2

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq 2>&1 >/dev/null || true
apt-get install -y -qq \
    python3 \
    python3-pip \
    openssl \
    2>&1 >/dev/null || true

pip install -q pytest==8.2.2 pyyaml==6.0.1 2>&1 >/dev/null || true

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
