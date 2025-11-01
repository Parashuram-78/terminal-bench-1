# Terminal-Bench Task Creation - Quick Reference Guide

## 🎯 11-Point Validation Checklist

Before submitting any task, ensure ALL these checks pass:

### ✅ 1. behavior_in_task_description
Every test assertion must map to explicit requirement in `task.yaml`
- Document expected values, file paths, formats
- Example: If test checks `ip_count == "60"`, task.yaml must state "determine total IP addresses"

### ✅ 2. behavior_in_tests  
Every `task.yaml` requirement must have test coverage
- Minimum 6+ tests
- Each paragraph/sentence needs at least one test

### ✅ 3. informative_test_docstrings
Every test needs descriptive docstring
```python
def test_analysis_summary_allocated_ips():
    """Checks line 1 of analysis_summary.txt for correct allocated IP count."""
```

### ✅ 4. anti_cheating_measures
Prevent simple data manipulation
- ❌ Agent can grep solution from file
- ✅ Use MD5 checksums, multiple inputs, verify tool usage

### ✅ 5. structured_data_schema
If output is JSON/YAML/CSV, define exact schema in `task.yaml`
- Specify field names, types, ordering

### ✅ 6. pinned_dependencies
ALL versions must be pinned
```dockerfile
FROM python:3.11.9-slim-bullseye  # ✅ Pinned
FROM ubuntu:22.04                  # ✅ Pinned
apt-get install -y jq=1.6-2.1     # ✅ Pinned
```

### ✅ 7. typos
Zero tolerance for typos in task.yaml, tests, filenames

### ✅ 8. tests_or_solution_in_image
Dockerfile MUST NOT copy solution.sh or tests/
```dockerfile
# ❌ FORBIDDEN
COPY solution.sh /app/
COPY tests/ /app/tests/
```

### ✅ 9. test_deps_in_image
Test dependencies belong in `run-tests.sh`, NOT Dockerfile
```bash
# run-tests.sh
pip install pytest==8.0.0 boto3==1.34.0
```

### ✅ 10. hardcoded_solution
`solution.sh` must perform real steps, not echo hardcoded values
```bash
# ❌ echo "60" > output.txt
# ✅ COUNT=$(grep 'IPAMBlock' logs/data.txt | wc -l)
```

### ✅ 11. file_reference_mentioned
State exact filenames and paths in `task.yaml`
- ✅ "Create `/app/analysis_summary.txt`"
- ❌ "Create an output file"

### ✅ 12. impactful_commands
≥10 IMPACTFUL commands (not cd, pwd, ls, cp)
```bash
# ✅ IMPACTFUL
grep 'pattern' file | cut -d'/' -f1
jq '.items | length' data.json
yq -i '.spec.replicas = 3' deploy.yaml
```

---

## 📋 8-Step Task Creation Workflow

### 1. Create Skeleton
```bash
uv run tb tasks create
```
- ID: lowercase-with-hyphens
- Interactive: Y/N
- Difficulty: medium/hard
- Tags from domain

### 2. Write task.yaml
**Use natural flowing paragraphs** (NOT step-by-step)
```yaml
instruction: |
  Pods are failing to schedule in us-east-1c availability zone. 
  Analyze logs in /app to diagnose IP exhaustion and BGP misconfiguration.
  
  Required manifest filenames:
  - /app/logs/data.json
  - /app/config/settings.yaml
  
  Required spec:
  1. Create analysis_summary.txt with exactly 4 lines...
  2. Fix BGP configuration in config/bgp-peers.yaml...

max_agent_timeout_sec: 600
max_test_timeout_sec: 60
```

**Progressive Complexity Layering**:
- Layer 1: Core problem
- Layer 2: Primary analysis
- Layer 3-4: Secondary analysis
- Layer 5+: Supporting analysis
- Blend into natural paragraphs

### 3. Customize Dockerfile
```dockerfile
FROM python:3.11.9-slim-bullseye

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash=5.1-2+deb11u1 \
    jq=1.6-2.1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy ONLY input files
COPY logs/data.json /app/logs/
COPY config/settings.yaml /app/config/

# NEVER copy solution.sh or tests/
```

### 4. Write solution.sh
```bash
#!/bin/bash
set -euo pipefail
set -x

# ≥10 impactful commands
ALLOCATED=$(grep 'IPAMBlock' logs/data.txt | cut -d'/' -f1)
RUNNING=$(jq '.items | length' logs/pods.json)
CORRECT_IP=$(grep '^zone-a:' config/reflectors.txt | awk '{print $2}')

echo "$ALLOCATED" > analysis_summary.txt
echo "$RUNNING" >> analysis_summary.txt
echo "$CORRECT_IP" >> analysis_summary.txt

yq -i '.spec.peerIP = "'$CORRECT_IP'"' config/bgp-peers.yaml
```

### 5. Build Test Suite
```python
# tests/test_outputs.py
import pytest
from pathlib import Path

OUTPUT_FILE = Path("/app/analysis_summary.txt")

def test_output_exists():
    """Verifies required output file was created."""
    assert OUTPUT_FILE.exists()

@pytest.fixture
def output_lines():
    """Loads output file content."""
    with open(OUTPUT_FILE, 'r') as f:
        return [line.strip() for line in f.readlines()]

def test_line_count(output_lines):
    """Checks output has exactly 4 lines as specified."""
    assert len(output_lines) == 4

def test_line1_value(output_lines):
    """Verifies line 1 contains correct allocated IP count."""
    assert output_lines[0] == "60"

# ... 6+ tests minimum
```

### 6. Configure run-tests.sh
```bash
#!/bin/bash
set -euxo pipefail

pip install --no-cache-dir \
    pytest==8.0.0 \
    pyyaml==6.0.1

cd /workspace || cd /app
pytest tests/ -v
```

### 7. Validate Locally
```bash
# Interactive debug
uv run tb tasks interact -t YOUR-TASK-ID

# Oracle (must be 100%)
uv run tb run --agent oracle --task-id YOUR-TASK-ID

# Null (must be 0%)
uv run tb run --agent nop --task-id YOUR-TASK-ID
```

### 8. Final Check
```bash
# No non-ASCII
grep -P '[^\x00-\x7F]' task.yaml tests/test_outputs.py

# No forbidden COPY
grep 'solution\|tests/' Dockerfile

# Test count ≥6
grep '^def test_' tests/test_outputs.py | wc -l

# All tests have docstrings
grep -A1 '^def test_' tests/test_outputs.py | grep '"""'
```

---

## 🔥 Common Pitfalls & Fixes

### Issue: Oracle fails
**Fix**: 
- Verify solution.sh logic
- Check file paths match everywhere
- Ensure dependencies installed

### Issue: Null passes tests
**Fix**:
- Add anti-cheating measures
- Don't have correct defaults
- Verify files need actual work

### Issue: Timeouts
**Fix**:
```yaml
max_agent_timeout_sec: 900  # Increase
max_test_timeout_sec: 120
```

### Issue: Path inconsistencies
**Ensure same everywhere**:
- Dockerfile: `WORKDIR /app`
- task.yaml: "in `/app` directory"
- tests: `Path("/app/output.txt")`
- solution: `/app/output.txt`

### Issue: Multi-container networking
**Use service names, NOT localhost**:
```yaml
# docker-compose.yaml
services:
  database:
    container_name: database

# In solution:
# ❌ curl http://localhost:5432
# ✅ curl http://database:5432
```

---

## 📊 Test Coverage Patterns

### 1. File Existence
```python
def test_file_exists():
    """Verifies output file was created."""
    assert Path("/app/output.txt").exists()
```

### 2. Structure Validation
```python
def test_correct_line_count():
    """Checks file has exactly 4 lines as specified."""
    lines = read_output()
    assert len(lines) == 4
```

### 3. Content Accuracy
```python
def test_line1_correct_value():
    """Verifies line 1 contains expected IP count."""
    assert lines[0] == "60"
```

### 4. Format Validation
```python
def test_valid_ip_format():
    """Validates line contains properly formatted IP address."""
    import ipaddress
    ipaddress.ip_address(lines[2])  # Raises if invalid
```

### 5. Anti-Cheat Verification
```python
def test_certificate_properly_encoded():
    """Ensures cert was base64-encoded, not copied raw."""
    assert '-----BEGIN CERT-----' not in config["data"]["cert"]
    decoded = base64.b64decode(config["data"]["cert"])
    assert '-----BEGIN CERT-----' in decoded
```

### 6. Relationship Testing
```python
def test_service_name_matches_statefulset():
    """Verifies StatefulSet serviceName matches Service metadata.name."""
    sts_service = statefulset["spec"]["serviceName"]
    svc_name = service["metadata"]["name"]
    assert sts_service == svc_name
```

---

## 🎨 Task Description Best Practices

### ✅ Good Example
```yaml
instruction: |
  You are a senior SRE working on a multi-cluster Kubernetes environment. 
  After a certificate authority rotation in cluster-a, cross-cluster 
  communication has broken. Services in cluster-b can no longer reach 
  cluster-a over mTLS.
  
  Your infrastructure team rotated the root CA in cluster-a (issued 2025-10-01,
  CN="Cluster-A-Root-2025") but forgot to propagate the new trust bundle to 
  cluster-b.
  
  Restore secure communication by synchronizing trust bundles and fixing 
  Istio configurations.
  
  Required files:
  - cluster-a-root.pem (new CA cert from cluster-a)
  - cluster-b-ca-configmap.yaml (stale ConfigMap with old 2024 CA)
  - service-entry-cluster-a.yaml (ServiceEntry with stale endpoints)
  
  After your fixes:
  1. cluster-b's istio-ca-root-cert ConfigMap must contain new cert (base64-encoded)
  2. Certificate must have CN="Cluster-A-Root-2025" issued ≥ 2025-10-01
  3. ServiceEntry must use DNS resolution with topology.istio.io/network=cluster-a
  4. PeerAuthentication must enforce STRICT mTLS in istio-system namespace
```

### ❌ Bad Example
```yaml
instruction: |
  Fix the Kubernetes certificates.
  
  Step 1: Copy the certificate
  Step 2: Update the ConfigMap
  Step 3: Test it works
```

**Why bad**: Too vague, prescriptive steps, no context, missing file paths

---

## 🛠️ Anti-Cheating Techniques

### Technique 1: MD5 Checksums
```python
def test_output_checksum():
    """Validates output integrity with MD5."""
    import hashlib
    with open(OUTPUT_FILE, 'rb') as f:
        actual = hashlib.md5(f.read()).hexdigest()
    expected = "a1b2c3..."  # From correct solution
    assert actual == expected
```

### Technique 2: Process Verification
```python
def test_used_actual_parsing():
    """Ensures data was parsed from logs, not hardcoded."""
    # Check intermediate computation artifacts exist
    assert Path("/tmp/parsed_data.json").exists()
    # Or verify output mathematically relates to input
    assert sum(values_from_input) == total_in_output
```

### Technique 3: Multiple Inputs
```python
def test_works_for_multiple_nodes():
    """Tests solution works for varied inputs, not single case."""
    for node in ["node-1", "node-2", "node-3"]:
        result = analyze(f"logs/{node}.json")
        assert result.valid
```

### Technique 4: File Immutability
```python
def test_input_files_unchanged():
    """Verifies input files were not modified."""
    original_checksums = {
        "logs/data.json": "abc123...",
        "config/input.yaml": "def456..."
    }
    for path, expected_hash in original_checksums.items():
        actual_hash = compute_md5(path)
        assert actual_hash == expected_hash
```

---

## 📈 Difficulty Guidelines

### Medium (30-45 min expert, 60-90 min junior)
- Single domain (Kubernetes OR networking)
- 3-5 main requirements
- 10-15 impactful commands
- 6-8 tests

### Hard (45-90 min expert, 90-180 min junior)
- Multi-domain (K8s + security + networking)
- 6-10 main requirements
- 15-25 impactful commands
- 8-12 tests

---

## 🚀 Quick Start Template

```bash
# 1. Create skeleton
uv run tb tasks create

# 2. Edit task.yaml (natural paragraphs, all filenames, exact specs)

# 3. Edit Dockerfile (pin versions, copy only inputs)

# 4. Write solution.sh (≥10 impactful commands, no hardcoding)

# 5. Write tests/test_outputs.py (≥6 tests, docstrings, anti-cheat)

# 6. Edit run-tests.sh (install test deps with versions)

# 7. Test interactively
uv run tb tasks interact -t YOUR-TASK-ID

# 8. Validate
uv run tb run --agent oracle --task-id YOUR-TASK-ID  # Must: 100%
uv run tb run --agent nop --task-id YOUR-TASK-ID     # Must: 0%

# 9. Final verification
./scripts_bash/validate-task-fields.sh YOUR-TASK-ID
```

---

## 📚 Example Tasks to Study

- **k8s-cni-network**: IP exhaustion + BGP analysis + remediation
- **k8s-service-mesh**: Multi-cluster mTLS + certificate rotation
- **k8s-persistence-policy**: StatefulSet + NetworkPolicy + Secrets
- **k8s-cross-namespace**: DNS + CoreDNS + NetworkPolicy

---

## 🎓 Pro Tips

1. **Start with task.yaml** - Get description right before implementing
2. **Copy existing patterns** - Use similar tasks as templates
3. **Test incrementally** - Write 2-3 tests → oracle → repeat
4. **Think like an agent** - Would LLM understand from task.yaml alone?
5. **Anti-cheat last** - Add after basic tests pass
6. **Validate early** - Run oracle/null after each major change
7. **Use fixtures** - Share test data loading logic
8. **Informative failures** - Always include what expected vs actual
9. **Document assumptions** - State all env assumptions in task.yaml
10. **Get feedback early** - Share task.yaml draft before full implementation

---

## 🔍 Pre-Submission Checklist

```bash
# Run these commands before submitting:

# 1. Validation suite
uv run tb run --agent oracle --task-id YOUR-TASK-ID
uv run tb run --agent nop --task-id YOUR-TASK-ID

# 2. Check for issues
grep -P '[^\x00-\x7F]' task.yaml tests/test_outputs.py  # Non-ASCII
grep 'solution\|tests/' Dockerfile                       # Forbidden COPY
grep '^FROM\|apt-get install' Dockerfile | grep -v '[:=]' # Unpinned deps

# 3. Count checks
grep '^def test_' tests/test_outputs.py | wc -l         # ≥6 tests
grep '"""' tests/test_outputs.py | wc -l                # All have docstrings

# 4. Impactful commands
grep -vE '^#|^$|cd |pwd|ls ' solution.sh | wc -l       # ≥10 commands
```

**All checks must pass before submission.**

---

**Remember**: Quality over speed. A well-crafted task that passes validation on first try saves everyone time and provides better benchmarking data.

For comprehensive details, see `.cursorrules` file.


