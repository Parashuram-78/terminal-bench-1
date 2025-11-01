#!/bin/bash
# Terminal-Bench Task Quality Validation Script
# Run this before submitting any task to catch common issues

set -e

TASK_ID="$1"

if [ -z "$TASK_ID" ]; then
    echo "Usage: $0 <task-id>"
    echo "Example: $0 k8s-cni-network"
    exit 1
fi

TASK_DIR="tasks/${TASK_ID}"

if [ ! -d "$TASK_DIR" ]; then
    echo "❌ Error: Task directory '$TASK_DIR' not found"
    exit 1
fi

echo "🔍 Validating task: $TASK_ID"
echo "================================"
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PASS_COUNT=0
FAIL_COUNT=0
WARN_COUNT=0

pass() {
    echo -e "${GREEN}✅ PASS${NC}: $1"
    ((PASS_COUNT++))
}

fail() {
    echo -e "${RED}❌ FAIL${NC}: $1"
    ((FAIL_COUNT++))
}

warn() {
    echo -e "${YELLOW}⚠️  WARN${NC}: $1"
    ((WARN_COUNT++))
}

# Check 1: Required files exist
echo "📁 Checking required files..."
REQUIRED_FILES=(
    "task.yaml"
    "Dockerfile"
    "docker-compose.yaml"
    "run-tests.sh"
    "tests/test_outputs.py"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$TASK_DIR/$file" ]; then
        pass "Required file exists: $file"
    else
        fail "Missing required file: $file"
    fi
done
echo ""

# Check 2: Solution file exists (sh or yaml)
echo "📄 Checking solution file..."
if [ -f "$TASK_DIR/solution.sh" ] || [ -f "$TASK_DIR/solution.yaml" ]; then
    pass "Solution file exists"
else
    fail "No solution.sh or solution.yaml found"
fi
echo ""

# Check 3: No non-ASCII characters
echo "🔤 Checking for non-ASCII characters..."
NON_ASCII_COUNT=0

for file in task.yaml tests/test_outputs.py solution.sh; do
    if [ -f "$TASK_DIR/$file" ]; then
        if grep -qP '[^\x00-\x7F]' "$TASK_DIR/$file"; then
            fail "Non-ASCII characters found in $file"
            ((NON_ASCII_COUNT++))
        fi
    fi
done

if [ $NON_ASCII_COUNT -eq 0 ]; then
    pass "No non-ASCII characters found"
fi
echo ""

# Check 4: Dockerfile doesn't copy solution or tests
echo "🐳 Checking Dockerfile..."
if grep -qE 'COPY.*solution\.(sh|yaml)|ADD.*solution\.(sh|yaml)' "$TASK_DIR/Dockerfile"; then
    fail "Dockerfile copies solution.sh or solution.yaml (forbidden)"
elif grep -qE 'COPY.*tests/|ADD.*tests/' "$TASK_DIR/Dockerfile"; then
    fail "Dockerfile copies tests/ directory (forbidden)"
else
    pass "Dockerfile doesn't copy solution or tests"
fi

# Check 5: Dockerfile has pinned base image
if grep -q '^FROM.*:.*' "$TASK_DIR/Dockerfile"; then
    pass "Dockerfile uses pinned base image"
else
    fail "Dockerfile base image not pinned (use FROM image:version)"
fi

# Check 6: Dockerfile has WORKDIR
if grep -q '^WORKDIR' "$TASK_DIR/Dockerfile"; then
    pass "Dockerfile sets WORKDIR"
else
    warn "Dockerfile doesn't set WORKDIR (recommended: /app or /workspace)"
fi
echo ""

# Check 7: Test count (minimum 6)
echo "🧪 Checking test coverage..."
if [ -f "$TASK_DIR/tests/test_outputs.py" ]; then
    TEST_COUNT=$(grep -c '^def test_' "$TASK_DIR/tests/test_outputs.py" || echo "0")
    if [ "$TEST_COUNT" -ge 6 ]; then
        pass "Test count: $TEST_COUNT (minimum 6)"
    else
        fail "Test count: $TEST_COUNT (minimum 6 required)"
    fi
else
    fail "tests/test_outputs.py not found"
fi

# Check 8: All tests have docstrings
if [ -f "$TASK_DIR/tests/test_outputs.py" ]; then
    DOCSTRING_COUNT=$(grep -A1 '^def test_' "$TASK_DIR/tests/test_outputs.py" | grep -c '"""' || echo "0")
    if [ "$DOCSTRING_COUNT" -eq "$TEST_COUNT" ]; then
        pass "All $TEST_COUNT tests have docstrings"
    else
        fail "Only $DOCSTRING_COUNT of $TEST_COUNT tests have docstrings"
    fi
fi
echo ""

# Check 9: Solution has impactful commands (≥10)
echo "🔧 Checking solution complexity..."
if [ -f "$TASK_DIR/solution.sh" ]; then
    # Count lines that aren't comments, empty, or simple navigation
    IMPACTFUL_COUNT=$(grep -vE '^\s*#|^\s*$|^\s*(cd|pwd|ls|cp|echo\s+")|^set\s+' "$TASK_DIR/solution.sh" | \
                      grep -cE '^\s*\w+|\|' || echo "0")
    
    if [ "$IMPACTFUL_COUNT" -ge 10 ]; then
        pass "Solution has $IMPACTFUL_COUNT impactful commands (minimum 10)"
    else
        warn "Solution has $IMPACTFUL_COUNT impactful commands (minimum 10 recommended)"
    fi
else
    warn "solution.sh not found (checking solution.yaml instead...)"
fi
echo ""

# Check 10: task.yaml has required fields
echo "📋 Checking task.yaml metadata..."
REQUIRED_FIELDS=(
    "instruction"
    "author_name"
    "author_email"
    "difficulty"
    "category"
    "parser_name"
    "max_agent_timeout_sec"
    "max_test_timeout_sec"
)

for field in "${REQUIRED_FIELDS[@]}"; do
    if grep -q "^${field}:" "$TASK_DIR/task.yaml"; then
        pass "task.yaml has field: $field"
    else
        fail "task.yaml missing field: $field"
    fi
done
echo ""

# Check 11: task.yaml lists required files
echo "📝 Checking task.yaml content..."
if grep -qi "required.*filename\|required.*file\|manifest.*filename" "$TASK_DIR/task.yaml"; then
    pass "task.yaml lists required filenames"
else
    warn "task.yaml should explicitly list required filenames"
fi

if grep -qi "required spec\|expected output\|deliverable" "$TASK_DIR/task.yaml"; then
    pass "task.yaml specifies expected outputs"
else
    warn "task.yaml should specify expected outputs/deliverables"
fi
echo ""

# Check 12: run-tests.sh has proper structure
echo "🧪 Checking run-tests.sh..."
if [ -f "$TASK_DIR/run-tests.sh" ]; then
    if grep -q 'set -e' "$TASK_DIR/run-tests.sh"; then
        pass "run-tests.sh uses 'set -e' for error handling"
    else
        warn "run-tests.sh should use 'set -e' or 'set -euxo pipefail'"
    fi
    
    if grep -q 'pytest' "$TASK_DIR/run-tests.sh"; then
        pass "run-tests.sh runs pytest"
    else
        warn "run-tests.sh should run pytest"
    fi
fi
echo ""

# Check 13: No typos in common words (basic check)
echo "✍️  Checking for common typos..."
TYPO_PATTERNS=(
    "seperator:separator"
    "occured:occurred"
    "recieve:receive"
    "teh:the"
    "kuberentes:kubernetes"
)

TYPO_FOUND=0
for pattern in "${TYPO_PATTERNS[@]}"; do
    TYPO=$(echo "$pattern" | cut -d':' -f1)
    if grep -qiE "$TYPO" "$TASK_DIR/task.yaml" "$TASK_DIR/tests/test_outputs.py" 2>/dev/null; then
        CORRECT=$(echo "$pattern" | cut -d':' -f2)
        warn "Possible typo: '$TYPO' (should be '$CORRECT'?)"
        ((TYPO_FOUND++))
    fi
done

if [ $TYPO_FOUND -eq 0 ]; then
    pass "No common typos detected"
fi
echo ""

# Check 14: Dockerfile test dependencies
echo "📦 Checking for test dependencies in Dockerfile..."
if grep -qE 'pytest|boto3|requests.*==' "$TASK_DIR/Dockerfile"; then
    fail "Test dependencies found in Dockerfile (should be in run-tests.sh)"
else
    pass "No test dependencies in Dockerfile"
fi
echo ""

# Check 15: Solution doesn't hardcode outputs
echo "🔐 Checking for hardcoded solutions..."
if [ -f "$TASK_DIR/solution.sh" ]; then
    # Look for suspicious echo patterns with simple strings
    if grep -qE 'echo\s+"[0-9]+"\s*>|echo\s+[0-9]+\s*>' "$TASK_DIR/solution.sh"; then
        warn "Possible hardcoded output detected (verify solution computes results)"
    else
        pass "No obvious hardcoded outputs detected"
    fi
fi
echo ""

# Summary
echo "================================"
echo "📊 VALIDATION SUMMARY"
echo "================================"
echo -e "${GREEN}Passed: $PASS_COUNT${NC}"
echo -e "${YELLOW}Warnings: $WARN_COUNT${NC}"
echo -e "${RED}Failed: $FAIL_COUNT${NC}"
echo ""

if [ $FAIL_COUNT -gt 0 ]; then
    echo -e "${RED}❌ Task validation FAILED${NC}"
    echo "Please fix the issues above before submitting."
    echo ""
    echo "Next steps:"
    echo "1. Fix all FAIL items"
    echo "2. Review WARN items"
    echo "3. Run: uv run tb run --agent oracle --task-id $TASK_ID"
    echo "4. Run: uv run tb run --agent nop --task-id $TASK_ID"
    exit 1
elif [ $WARN_COUNT -gt 5 ]; then
    echo -e "${YELLOW}⚠️  Task has multiple warnings${NC}"
    echo "Consider addressing warnings before submitting."
    echo ""
    echo "Next steps:"
    echo "1. Review all WARN items"
    echo "2. Run: uv run tb run --agent oracle --task-id $TASK_ID"
    echo "3. Run: uv run tb run --agent nop --task-id $TASK_ID"
    exit 0
else
    echo -e "${GREEN}✅ Task validation PASSED${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Run: uv run tb run --agent oracle --task-id $TASK_ID (must be 100%)"
    echo "2. Run: uv run tb run --agent nop --task-id $TASK_ID (must be 0%)"
    echo "3. If both pass, task is ready for submission!"
    exit 0
fi


