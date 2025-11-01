# Task Validation Checklist

Use this checklist before submitting any Terminal-Bench task. Check off each item as you verify it.

---

## Pre-Submission Validation

### 📋 Required Files
- [ ] `task.yaml` exists
- [ ] `Dockerfile` exists
- [ ] `docker-compose.yaml` exists
- [ ] `solution.sh` or `solution.yaml` exists
- [ ] `run-tests.sh` exists
- [ ] `tests/test_outputs.py` exists
- [ ] `requirements.txt` exists (if Python dependencies needed)

---

## 🔍 Critical Validation Rules (Must All Pass)

### 1. behavior_in_task_description
- [ ] Every test assertion maps to explicit requirement in `task.yaml`
- [ ] Expected values documented in `task.yaml`
- [ ] File paths explicitly stated
- [ ] Output formats clearly defined

### 2. behavior_in_tests
- [ ] Every `task.yaml` requirement has test coverage
- [ ] Minimum 6 tests exist
- [ ] Each major requirement has at least one test
- [ ] Tests cover completeness, edges, and failures

### 3. informative_test_docstrings
- [ ] Every test function has docstring
- [ ] Docstrings explain WHAT is tested
- [ ] Docstrings start with action verbs (Checks, Verifies, Validates)

### 4. anti_cheating_measures
- [ ] Agent cannot grep solution from file
- [ ] Agent cannot echo hardcoded values
- [ ] Tests verify process, not just output
- [ ] MD5 checksums or multiple inputs used (where applicable)

### 5. structured_data_schema
- [ ] If output is JSON/YAML/CSV, exact schema defined in `task.yaml`
- [ ] Field names, types, and ordering specified
- [ ] N/A if task has no structured output

### 6. pinned_dependencies
- [ ] Base image pinned: `FROM ubuntu:22.04`
- [ ] All apt packages pinned: `jq=1.6-2.1`
- [ ] All Python packages pinned: `pytest==8.0.0`
- [ ] No `latest` tags used

### 7. typos
- [ ] No typos in `task.yaml`
- [ ] No typos in `tests/test_outputs.py`
- [ ] No typos in filenames
- [ ] Variable names consistent across files

### 8. tests_or_solution_in_image
- [ ] Dockerfile does NOT copy `solution.sh`
- [ ] Dockerfile does NOT copy `solution.yaml`
- [ ] Dockerfile does NOT copy `tests/` directory

### 9. test_deps_in_image
- [ ] Dockerfile does NOT install pytest
- [ ] Dockerfile does NOT install boto3, requests, etc.
- [ ] Test dependencies only in `run-tests.sh`

### 10. hardcoded_solution
- [ ] `solution.sh` performs real computation
- [ ] No `echo "hardcoded_value" > output.txt`
- [ ] Solution uses grep, jq, yq, awk, sed, etc.

### 11. file_reference_mentioned
- [ ] All required filenames explicitly listed in `task.yaml`
- [ ] Exact paths stated (e.g., `/app/analysis_summary.txt`)
- [ ] No vague references like "create an output file"

### 12. impactful_commands
- [ ] Solution has ≥10 impactful commands
- [ ] Commands directly contribute to solving task
- [ ] Not counting: cd, pwd, ls, cp (unless part of task)

---

## 📄 task.yaml Quality Checks

### Structure
- [ ] Uses natural flowing paragraphs (not step-by-step)
- [ ] Clear context provided
- [ ] Problem statement well-defined
- [ ] Larger goal explained

### Completeness
- [ ] All filenames and paths explicitly stated
- [ ] Expected output format clearly defined
- [ ] All assumptions documented
- [ ] Multiple valid approaches possible

### Metadata
- [ ] `author_name` filled
- [ ] `author_email` filled
- [ ] `difficulty: medium` or `hard`
- [ ] `category` set appropriately
- [ ] `tags` from relevant domain
- [ ] `parser_name: pytest`
- [ ] `max_agent_timeout_sec` set (300-1200)
- [ ] `max_test_timeout_sec` set (30-120)

### Content Quality
- [ ] No grammar errors
- [ ] No spelling mistakes
- [ ] No references to `solution.sh`
- [ ] Solvable from `task.yaml` alone

---

## 🐳 Dockerfile Quality Checks

### Base Image
- [ ] Uses Ubuntu/Debian base
- [ ] Version pinned (e.g., `FROM ubuntu:22.04`)
- [ ] Not using `latest` tag

### Dependencies
- [ ] All apt packages have pinned versions
- [ ] Uses `--no-install-recommends`
- [ ] Cleans apt cache: `rm -rf /var/lib/apt/lists/*`
- [ ] No test dependencies installed

### File Operations
- [ ] Sets `WORKDIR /app` or `/workspace`
- [ ] Only copies INPUT files (data, configs)
- [ ] Does NOT copy `solution.sh`
- [ ] Does NOT copy `tests/`
- [ ] File permissions set if needed

---

## 🔧 solution.sh Quality Checks

### Structure
- [ ] Uses `#!/bin/bash` shebang
- [ ] Has `set -euo pipefail` or `set -e`
- [ ] Optionally has `set -x` for debugging

### Complexity
- [ ] Has ≥10 impactful commands
- [ ] Uses modern tools (jq, yq, awk, sed)
- [ ] Chains commands with pipes where appropriate
- [ ] Stores intermediate values in variables

### Quality
- [ ] No hardcoded outputs
- [ ] Performs actual computation
- [ ] Includes error checking/validation
- [ ] Commands are idempotent where possible
- [ ] 100% pass rate when run as Oracle

---

## 🧪 tests/test_outputs.py Quality Checks

### Coverage
- [ ] Minimum 6 tests
- [ ] All `task.yaml` requirements tested
- [ ] File existence tested
- [ ] Structure validation tested
- [ ] Content accuracy tested
- [ ] Format validation tested

### Quality
- [ ] All tests have informative docstrings
- [ ] Uses pytest fixtures for shared data
- [ ] Informative assertion messages
- [ ] Tests are deterministic (no randomness)
- [ ] Flexible to multiple approaches
- [ ] No implementation details not in `task.yaml`

### Anti-Cheating
- [ ] Checksums used where appropriate
- [ ] Process verification, not just output
- [ ] Multiple varied inputs tested (if applicable)
- [ ] File immutability checked (if applicable)

---

## 🏃 run-tests.sh Quality Checks

- [ ] Uses `#!/bin/bash` shebang
- [ ] Has `set -euxo pipefail`
- [ ] Installs test dependencies with pinned versions
- [ ] Navigates to correct directory (`/workspace` or `/app`)
- [ ] Runs pytest with `-v` flag
- [ ] No solution execution

---

## 🧹 Code Quality Checks

### File Paths
- [ ] Paths consistent across all files
- [ ] Dockerfile WORKDIR matches test paths
- [ ] `task.yaml` paths match test paths
- [ ] `solution.sh` paths match test paths

### Networking (if multi-container)
- [ ] Uses service names, not `localhost`
- [ ] Ports properly exposed in `docker-compose.yaml`
- [ ] Network defined in `docker-compose.yaml`

### Character Encoding
- [ ] No non-ASCII characters in `task.yaml`
- [ ] No non-ASCII characters in `tests/test_outputs.py`
- [ ] No non-ASCII characters in `solution.sh`

---

## 🤖 Local Agent Testing

### Oracle Agent (Must be 100%)
```bash
uv run tb run --agent oracle --task-id YOUR-TASK-ID
```
- [ ] Oracle passes all tests (100%)
- [ ] No timeout errors
- [ ] No path errors
- [ ] No parsing errors

### Null Agent (Must be 0%)
```bash
uv run tb run --agent nop --task-id YOUR-TASK-ID
```
- [ ] Null fails all tests (0%)
- [ ] Task requires actual work
- [ ] No default correct state
- [ ] Anti-cheating measures working

### Interactive Testing
```bash
uv run tb tasks interact -t YOUR-TASK-ID
```
- [ ] Can execute solution manually
- [ ] All files accessible
- [ ] All tools available
- [ ] Paths correct

---

## 🔬 Automated Validation Script

Run the automated validation script:
```bash
./scripts_bash/validate-task-quality.sh YOUR-TASK-ID
```

- [ ] All required files check passes
- [ ] No non-ASCII characters
- [ ] Dockerfile checks pass
- [ ] Test count ≥ 6
- [ ] All tests have docstrings
- [ ] Solution complexity adequate
- [ ] `task.yaml` metadata complete
- [ ] No test dependencies in Dockerfile

---

## 📊 Final Verification Commands

```bash
# 1. Check for non-ASCII
grep -P '[^\x00-\x7F]' tasks/YOUR-TASK-ID/task.yaml
grep -P '[^\x00-\x7F]' tasks/YOUR-TASK-ID/tests/test_outputs.py

# 2. Verify no forbidden COPY
grep 'solution\|tests/' tasks/YOUR-TASK-ID/Dockerfile

# 3. Verify pinned dependencies
grep '^FROM\|apt-get install' tasks/YOUR-TASK-ID/Dockerfile | grep -v '[:=]'

# 4. Count tests (≥6)
grep '^def test_' tasks/YOUR-TASK-ID/tests/test_outputs.py | wc -l

# 5. Count docstrings (should equal test count)
grep '"""' tasks/YOUR-TASK-ID/tests/test_outputs.py | wc -l

# 6. Count impactful commands (≥10)
grep -vE '^#|^$|cd |pwd|ls ' tasks/YOUR-TASK-ID/solution.sh | wc -l
```

- [ ] All verification commands pass

---

## ✅ Submission Ready

When ALL items above are checked:

1. **Run final validation**:
   ```bash
   ./scripts_bash/validate-task-quality.sh YOUR-TASK-ID
   ```

2. **Run Oracle agent** (must be 100%):
   ```bash
   uv run tb run --agent oracle --task-id YOUR-TASK-ID
   ```

3. **Run Null agent** (must be 0%):
   ```bash
   uv run tb run --agent nop --task-id YOUR-TASK-ID
   ```

4. **Optional: Run LLM agent** (reasonable pass rate):
   ```bash
   uv run tb run --agent terminus-1 --task-id YOUR-TASK-ID
   ```

5. **Submit task** when all tests pass

---

## 🚨 Common Issues & Fixes

### Issue: Oracle fails
**Fixes**:
- Verify solution.sh logic
- Check file paths consistency
- Ensure all dependencies installed

### Issue: Null passes tests
**Fixes**:
- Add anti-cheating measures
- Remove default correct states
- Verify files need modification

### Issue: Timeouts
**Fixes**:
- Increase `max_agent_timeout_sec`
- Increase `max_test_timeout_sec`
- Optimize solution efficiency

### Issue: Path errors
**Fixes**:
- Verify WORKDIR in Dockerfile
- Check paths in task.yaml
- Update paths in tests
- Fix paths in solution.sh

---

## 📚 Resources

- **Comprehensive Guide**: See `.cursorrules`
- **Quick Reference**: See `TASK_CREATION_GUIDE.md`
- **Example Tasks**: Browse `/tasks/k8s-*` directories
- **Validation Script**: `./scripts_bash/validate-task-quality.sh`
- **Interactive Debug**: `uv run tb tasks interact -t TASK-ID`

---

**Remember**: A task that passes all these checks on first submission saves review time and provides high-quality benchmarking data.

Date Checked: ___________
Reviewer: ___________
Task ID: ___________


