#!/bin/bash
set -euxo pipefail

# Install test dependencies (NOT in Dockerfile)
pip install --no-cache-dir \
    pytest==8.0.0 \
    pytest-timeout==2.2.0 \
    pyyaml==6.0.1

# Navigate to workspace directory
cd /workspace

# Run tests with verbose output
pytest tests/ -v --tb=short
