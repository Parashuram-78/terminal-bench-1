# Test Coverage Checklist - Quick Reference

Use this checklist when creating or reviewing test suites to ensure 11/11 "Behavior In Tests" score.

## Step 1: Extract All Validation Rules from task.yaml

Read through task.yaml and list EVERY validation rule:

```
Example from task.yaml:
- Missing city/start_date/end_date → 400 "Missing required parameters"
- Empty string parameters → 400 "Missing required parameters"  
- Invalid date format → 400 "Invalid date format"
- start_date > end_date → 400 "start_date must not be after end_date"
- Date range > 180 days → 400 "Date range cannot exceed 180 days"
- Invalid filter_poor_quality → 400 "Invalid filter_poor_quality value"
- No data found → 404 "No data found"
- POST/PUT/DELETE → 405 "Method not allowed"
```

## Step 2: Create Test for Each Rule

For EACH rule above, create ONE test function:

### ✅ Required Tests (Based on Passed Tasks)

```python
# 1. Missing Parameters
□ test_missing_parameters()
   - Missing one or more required params
   - Assert 400 status code
   - Assert exact error: "Missing required parameters"

# 2. Empty String Parameters  
□ test_empty_string_parameter()
   - Send empty string for required param (e.g., city=&...)
   - Assert 400 status code
   - Assert exact error: "Missing required parameters"

# 3. Invalid Date Format
□ test_invalid_date_format()
   - Send wrong format (e.g., 2024/01/01 instead of 2024-01-01)
   - Assert 400 status code
   - Assert exact error: "Invalid date format"

# 4. Date Logic Error
□ test_start_after_end()
   - Send start_date > end_date
   - Assert 400 status code
   - Assert exact error: "start_date must not be after end_date"

# 5. Date Range Too Large
□ test_date_range_exceeds_180_days()
   - Send range > 180 days
   - Assert 400 status code
   - Assert exact error: "Date range cannot exceed 180 days"

# 6. Date Range Boundary
□ test_date_range_exactly_180_days()
   - Send range of EXACTLY 180 days
   - Assert status is 200 or 404 (NOT 400)
   - Proves boundary is allowed

# 7. Invalid Optional Parameter
□ test_[param]_invalid_value()
   - Send invalid value for optional param
   - Assert 400 status code
   - Assert exact error: "Invalid [param] value"

# 8. Default Value
□ test_[param]_defaults_to_[value]()
   - Call without optional param
   - Call with explicit default value
   - Assert both return same results
   - Proves default works correctly

# 9. No Data Found
□ test_no_data_found()
   - Query non-existent city/date
   - Assert 404 status code
   - Assert exact error: "No data found"

# 10. HTTP POST Rejected
□ test_http_method_post_rejected()
   - Send POST request
   - Assert 405 status code
   - Assert exact error: "Method not allowed"

# 11. HTTP PUT Rejected
□ test_http_method_put_rejected()
   - Send PUT request
   - Assert 405 status code
   - Assert exact error: "Method not allowed"
```

## Step 3: Add Functional Tests

Beyond validation, add tests for core functionality:

```python
# 12. Server Running
□ test_server_running()
   - Verify server responds
   - Retry logic for startup
   - Assert status in [200, 400, 404]

# 13. Main Feature (Filtering)
□ test_quality_filtering()
   - Test main filtering logic
   - Verify filtered data is correct
   - Check numerical values are in expected range

# 14. Filter Disabled
□ test_filter_[param]_no()
   - Test with filter disabled
   - Compare to filtered version
   - Assert unfiltered has ≥ filtered count

# 15. Response Format
□ test_response_format()
   - Assert all required fields present
   - Assert no unexpected fields
   - Verify field types

# 16. Case Insensitive Matching
□ test_case_insensitive_[field]()
   - Test lowercase, UPPERCASE, MixedCase
   - Assert all return same results
   - Proves case-insensitive matching

# 17. Case Preservation
□ test_[field]_case_preservation()
   - Send lowercase query
   - Assert response preserves lowercase
   - Proves original case is kept

# 18. Rounding Precision
□ test_rounding_precision()
   - Check all numeric fields
   - Assert correct decimal places
   - Verify no extra precision

# 19. Calculation Accuracy
□ test_total_[metric]_calculation()
   - Verify total = mean × count
   - Allow small rounding difference (<1.0)
   - Proves math is correct

# 20. CSV Data Loaded
□ test_csv_data_is_loaded()
   - Test multiple cities/locations
   - Assert ≥4 locations have data
   - Proves CSV was read

# 21. Content Type Header
□ test_content_type_header()
   - Assert Content-Type contains "application/json"
   - Proves proper JSON response

# 22. Different Entities Different Values
□ test_different_[entities]_different_[metric]()
   - Compare two very different entities
   - Assert significant difference in metrics
   - Proves data is realistic and varied
```

## Step 4: Verify Coverage

### Manual Verification

```bash
# 1. Count validation rules in task.yaml
grep "→" task.yaml | wc -l

# 2. Count test functions
grep "^def test_" tests/test_outputs.py | wc -l

# 3. Check each error message is tested
grep '"error":' task.yaml | while read line; do
    msg=$(echo $line | sed 's/.*"\([^"]*\)".*/\1/')
    grep -q "$msg" tests/test_outputs.py && echo "✅ $msg" || echo "❌ $msg"
done
```

### Automated Verification Script

```python
#!/usr/bin/env python3
import re
import sys

def verify_coverage(task_yaml, test_file):
    # Read files
    with open(task_yaml) as f:
        task = f.read()
    with open(test_file) as f:
        tests = f.read()
    
    # Extract error messages from task.yaml
    errors = re.findall(r'→ \d+ .*?"([^"]+)"', task)
    
    # Check each is tested
    missing = [e for e in errors if e not in tests]
    
    # Report
    print(f"Total error messages: {len(errors)}")
    print(f"Tested: {len(errors) - len(missing)}")
    print(f"Missing: {len(missing)}")
    
    if missing:
        print("\n❌ Missing tests for:")
        for m in missing:
            print(f"  - {m}")
        return False
    
    print("\n✅ All error messages are tested!")
    return True

if __name__ == "__main__":
    verify_coverage("task.yaml", "tests/test_outputs.py")
```

## Step 5: Final Checklist

Before submitting, verify:

### Coverage Checklist
- [ ] Every validation rule has a test
- [ ] Every error message is tested
- [ ] Empty string test exists
- [ ] Boundary tests exist (exactly 180 days, etc.)
- [ ] Default value tests exist
- [ ] All error strings are exact matches from task.yaml
- [ ] Test count ≥ 20 (for balanced tasks)

### Quality Checklist
- [ ] Oracle agent passes 100%
- [ ] Null agent passes 0%
- [ ] All test docstrings are descriptive
- [ ] No hardcoded values in tests
- [ ] Tests are maintainable and clear

### Documentation Checklist
- [ ] task.yaml lists all validation rules
- [ ] task.yaml lists all error messages
- [ ] All error messages use JSON format: {"error": "message"}
- [ ] Response format is fully specified

## Common Mistakes to Avoid

### ❌ DON'T:
1. Skip empty string tests
2. Only test status codes (must check error messages too)
3. Forget boundary conditions
4. Assume defaults work without testing
5. Use generic error checking like `assert "error" in data`
6. Test only happy paths

### ✅ DO:
1. Test every single validation rule
2. Check exact error message strings
3. Test boundary conditions (e.g., exactly 180 days)
4. Verify default values work correctly
5. Use specific assertions like `assert "Missing required parameters" in data["error"]`
6. Test both valid and invalid cases

## Quick Test Template

```python
def test_[validation_rule]():
    """[What this validates and why it matters]"""
    # Arrange - set up invalid input
    params = "?param1=invalid&param2=value"
    
    # Act - make request
    resp = requests.get(f"{BASE}{params}")
    
    # Assert - verify exact behavior from task.yaml
    assert resp.status_code == 400  # or 404, 405, etc.
    data = resp.json()
    assert "[Exact error message from task.yaml]" in data.get("error", "")
```

## Success Metrics

### 11/11 Score Requires:
- ✅ 100% of validation rules tested
- ✅ 100% of error messages tested
- ✅ All boundary conditions tested
- ✅ All default values tested
- ✅ Empty string handling tested

### 10/11 Score Means:
- ❌ Some validation rules not tested
- ❌ Some error messages not verified
- ❌ Missing boundary/edge case tests
- ❌ Default values not verified

**Fix:** Add missing tests following this checklist! 🎯


