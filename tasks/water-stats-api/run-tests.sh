#!/bin/bash
set -euxo pipefail

# Install curl if needed (for uv installation)
apt-get update
apt-get install -y curl

# Install uv (pinned version)
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

# Create virtual environment and install test dependencies
uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.3.4 requests==2.32.4

# Run tests
uv run pytest $TEST_DIR/test_outputs.py -rA

