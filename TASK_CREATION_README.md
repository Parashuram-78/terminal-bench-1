# Terminal-Bench Task Creation Resources

This directory contains comprehensive resources for creating high-quality Terminal-Bench tasks that pass validation on the first attempt.

---

## 📚 Available Resources

### 1. **`.cursorrules`** - Comprehensive Cursor Rules
**What it is**: Exhaustive, detailed guide with every rule, pattern, and best practice for task creation.

**When to use**: 
- As the authoritative reference for all task creation
- When you need detailed explanations of any requirement
- When debugging complex validation issues
- For understanding the "why" behind each rule

**Key sections**:
- 12-point validation checklist with detailed explanations
- Complete 8-phase workflow with examples
- Test coverage patterns and anti-cheating techniques
- Common pitfalls and how to avoid them
- Code examples for every scenario

---

### 2. **`TASK_CREATION_GUIDE.md`** - Quick Reference Guide
**What it is**: Condensed, action-oriented guide for rapid task creation.

**When to use**:
- When actively creating a task (keep open in split screen)
- For quick lookups of requirements
- As a step-by-step checklist during development
- When you need to recall the correct format/pattern

**Key sections**:
- 11-point validation checklist (condensed)
- 8-step workflow with code templates
- Common pitfalls with quick fixes
- Test pattern examples
- Pre-submission verification commands

---

### 3. **`VALIDATION_CHECKLIST.md`** - Pre-Submission Checklist
**What it is**: Printable checklist format for final validation.

**When to use**:
- Before submitting any task
- As a final review checklist
- For systematic verification of all requirements
- When preparing for team review

**Key sections**:
- Checkbox format for all validation rules
- File-by-file quality checks
- Agent testing verification
- Final command verification
- Common issues reference

---

### 4. **`scripts_bash/validate-task-quality.sh`** - Automated Validation Script
**What it is**: Executable script that automatically checks task quality.

**When to use**:
- Before running Oracle/Null agent tests
- After making any significant changes
- Before submitting for review
- To catch common issues quickly

**Usage**:
```bash
./scripts_bash/validate-task-quality.sh <task-id>

# Example:
./scripts_bash/validate-task-quality.sh k8s-cni-network
```

**What it checks**:
- Required files exist
- No non-ASCII characters
- Dockerfile doesn't copy solution/tests
- Test count ≥ 6
- All tests have docstrings
- Solution complexity adequate
- No test dependencies in Dockerfile
- And more...

---

## 🚀 Recommended Workflow

### For First-Time Task Creators

1. **Read** `.cursorrules` in full (30-45 minutes)
   - Understand the validation requirements
   - Study the examples
   - Note the common pitfalls

2. **Keep open** `TASK_CREATION_GUIDE.md` as reference

3. **Follow** the 8-step workflow:
   ```bash
   # Step 1: Create skeleton
   uv run tb tasks create
   
   # Step 2-6: Develop task (refer to guide)
   
   # Step 7: Validate with script
   ./scripts_bash/validate-task-quality.sh YOUR-TASK-ID
   
   # Step 8: Run agent tests
   uv run tb run --agent oracle --task-id YOUR-TASK-ID
   uv run tb run --agent nop --task-id YOUR-TASK-ID
   ```

4. **Use** `VALIDATION_CHECKLIST.md` before submission

---

### For Experienced Task Creators

1. **Quick reference** to `TASK_CREATION_GUIDE.md` for patterns

2. **Run validation script** frequently during development:
   ```bash
   ./scripts_bash/validate-task-quality.sh YOUR-TASK-ID
   ```

3. **Use** `VALIDATION_CHECKLIST.md` for final review

4. **Refer to** `.cursorrules` for edge cases or clarifications

---

## 🎯 12 Critical Validation Rules

All tasks MUST pass these 12 rules. Quick summary:

1. ✅ **behavior_in_task_description**: Every test maps to task.yaml requirement
2. ✅ **behavior_in_tests**: Every task.yaml requirement has test coverage
3. ✅ **informative_test_docstrings**: All tests have descriptive docstrings
4. ✅ **anti_cheating_measures**: Prevent simple data manipulation
5. ✅ **structured_data_schema**: Define exact schema for structured outputs
6. ✅ **pinned_dependencies**: ALL versions pinned (no `latest`)
7. ✅ **typos**: Zero tolerance for typos
8. ✅ **tests_or_solution_in_image**: Dockerfile must NOT copy solution/tests
9. ✅ **test_deps_in_image**: Test dependencies only in run-tests.sh
10. ✅ **hardcoded_solution**: Solution must compute, not hardcode
11. ✅ **file_reference_mentioned**: Exact paths stated in task.yaml
12. ✅ **impactful_commands**: ≥10 impactful commands in solution

See `.cursorrules` for detailed explanations of each rule.

---

## 🛠️ Essential Commands

### Task Creation
```bash
# Create new task
uv run tb tasks create

# Interactive debug
uv run tb tasks interact -t TASK-ID
```

### Validation
```bash
# Automated quality check
./scripts_bash/validate-task-quality.sh TASK-ID

# Oracle agent (must be 100%)
uv run tb run --agent oracle --task-id TASK-ID

# Null agent (must be 0%)
uv run tb run --agent nop --task-id TASK-ID

# Optional: LLM agent
uv run tb run --agent terminus-1 --task-id TASK-ID
```

### Quick Checks
```bash
# Check for non-ASCII
grep -P '[^\x00-\x7F]' tasks/TASK-ID/task.yaml
grep -P '[^\x00-\x7F]' tasks/TASK-ID/tests/test_outputs.py

# Verify no forbidden COPY
grep 'solution\|tests/' tasks/TASK-ID/Dockerfile

# Count tests (≥6)
grep '^def test_' tasks/TASK-ID/tests/test_outputs.py | wc -l

# Verify all tests have docstrings
grep -A1 '^def test_' tasks/TASK-ID/tests/test_outputs.py | grep '"""'
```

---

## 📖 Example Tasks to Study

Learn from existing high-quality tasks:

- **`tasks/k8s-cni-network/`**
  - Log analysis + configuration remediation
  - Multi-step analysis with exact output format
  - Good example of anti-cheating (must parse actual files)

- **`tasks/k8s-service-mesh/`**
  - Multi-domain (K8s + Istio + certificates)
  - Complex requirements clearly specified
  - Certificate validation with OpenSSL

- **`tasks/k8s-persistence-policy/`**
  - Multiple interconnected components
  - Relationship testing (StatefulSet ↔ Service)
  - Exact manifest filename enforcement

- **`tasks/k8s-cross-namespace/`**
  - NetworkPolicy configuration
  - DNS resolution requirements
  - Clear spec for each component

---

## 🎓 Learning Path

### Beginner (Never created a task)
1. Read `.cursorrules` sections 1-4 (validation rules)
2. Study one example task end-to-end (`k8s-cni-network`)
3. Read `TASK_CREATION_GUIDE.md` workflow section
4. Create a simple medium-difficulty task
5. Use `VALIDATION_CHECKLIST.md` thoroughly

### Intermediate (Created 1-2 tasks)
1. Use `TASK_CREATION_GUIDE.md` as primary reference
2. Run validation script frequently
3. Study anti-cheating patterns in `.cursorrules`
4. Create medium-to-hard difficulty tasks
5. Review validation checklist before submission

### Advanced (Created 5+ tasks)
1. Quick reference to guide for patterns
2. Automated validation script as primary tool
3. Focus on novel anti-cheating measures
4. Create hard multi-domain tasks
5. Contribute improvements to these resources

---

## 🔍 Common Scenarios

### Scenario: Task times out during Oracle test
**Resources to check**:
- `.cursorrules` → Phase 8: Common Fixes → Timeout Issues
- `TASK_CREATION_GUIDE.md` → Common Pitfalls → Timeouts

**Quick fix**:
```yaml
# In task.yaml
max_agent_timeout_sec: 900    # Increase from 600
max_test_timeout_sec: 120     # Increase from 60
```

---

### Scenario: Null agent passes some tests
**Resources to check**:
- `.cursorrules` → Anti-Cheating Techniques
- `TASK_CREATION_GUIDE.md` → Anti-Cheating Techniques

**Quick fix**: Add process verification, checksums, or multiple inputs

---

### Scenario: Oracle fails with path errors
**Resources to check**:
- `.cursorrules` → Phase 8: Common Fixes → Path Issues
- `TASK_CREATION_GUIDE.md` → Path inconsistencies

**Quick fix**: Ensure paths consistent in Dockerfile, task.yaml, tests, solution

---

### Scenario: Need to understand what makes a good test
**Resources to check**:
- `.cursorrules` → Phase 5: Build Test Suite
- `TASK_CREATION_GUIDE.md` → Test Coverage Patterns

---

### Scenario: Unsure if task description is good enough
**Resources to check**:
- `.cursorrules` → Phase 2: Craft Task Description
- `.cursorrules` → Examples of Excellent Tasks
- `TASK_CREATION_GUIDE.md` → Task Description Best Practices

---

## 📊 Quality Metrics

High-quality tasks typically have:

- **Oracle Success**: 100% (all tests pass)
- **Null Success**: 0% (all tests fail)
- **LLM Success**: 40-80% (depending on difficulty)
- **Test Count**: 6-12 tests
- **Impactful Commands**: 10-25 in solution
- **Validation Script**: All checks pass
- **Review Iterations**: 1-2 (should pass on first or second review)

---

## 🚨 Red Flags

If you see any of these, stop and fix:

❌ **In Dockerfile**:
- `COPY solution.sh` or `COPY tests/`
- `FROM ubuntu:latest` (no version pin)
- `RUN pip install pytest` (test dep in image)

❌ **In task.yaml**:
- Step-by-step instructions
- "Create an output file" (no exact path)
- No required filenames list
- Typos or grammar errors

❌ **In solution.sh**:
- `echo "60" > output.txt` (hardcoded)
- Fewer than 10 impactful commands
- No `set -e` error handling

❌ **In tests/test_outputs.py**:
- Fewer than 6 tests
- Missing docstrings
- No anti-cheating measures
- Vague assertion messages

---

## 💡 Pro Tips

1. **Start with task.yaml** - Get description right before implementing
2. **Copy patterns** - Use existing tasks as templates
3. **Validate early, validate often** - Run script after each major change
4. **Think like an agent** - Would LLM understand from task.yaml alone?
5. **Anti-cheat last** - Add after basic functionality works
6. **Test incrementally** - Don't write all tests at once
7. **Use fixtures** - Share test data loading logic
8. **Document everything** - Over-specify rather than under-specify
9. **Study examples** - Learn from existing high-quality tasks
10. **Ask for review** - Share task.yaml draft early

---

## 🔗 Quick Links

- **Create task**: `uv run tb tasks create`
- **Interactive debug**: `uv run tb tasks interact -t TASK-ID`
- **Validate**: `./scripts_bash/validate-task-quality.sh TASK-ID`
- **Oracle test**: `uv run tb run --agent oracle --task-id TASK-ID`
- **Null test**: `uv run tb run --agent nop --task-id TASK-ID`

---

## 📞 Getting Help

- **Check example tasks**: Browse `/tasks/k8s-*` directories
- **Read documentation**: `/resources/README_DATASET_CARD.md`
- **CLI help**: `uv run tb tasks --help`
- **Interactive debug**: `uv run tb tasks interact -t TASK-ID`
- **Review resources**: Re-read relevant sections of `.cursorrules`

---

## 🎯 Success Criteria

Your task is ready for submission when:

✅ Validation script passes with no failures
✅ Oracle agent achieves 100% success
✅ Null agent achieves 0% success
✅ All 12 validation rules satisfied
✅ Validation checklist fully checked off
✅ No linter errors
✅ All tests have informative docstrings
✅ Task description is clear and complete

---

## 📈 Continuous Improvement

These resources will evolve based on:
- Common issues discovered during reviews
- New validation rules added
- Best practices identified from high-quality tasks
- Feedback from task creators

Suggest improvements by documenting patterns you discover during task creation.

---

**Remember**: Quality over speed. A well-designed task that passes validation on first try is worth the extra time investment. Use these resources systematically, and you'll create excellent tasks that provide valuable benchmarking data.

**Happy task creating! 🚀**


