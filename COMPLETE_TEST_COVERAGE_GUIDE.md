# Complete Test Coverage Guide for Terminal-Bench Tasks

## Overview
**Rule:** Every validation rule and error message in `task.yaml` MUST have a corresponding test in `test_outputs.py`.

## Pattern from Passed Tasks (temperature-stats-api, aqi-stats-api)

### ✅ What They Do Right

1. **Test EVERY validation rule mentioned in task.yaml**
2. **Test EVERY error message string explicitly**
3. **Test edge cases like empty strings**
4. **Test boundary conditions (e.g., exactly 180 days)**

## Complete Coverage Checklist

### 1. Required Parameter Validation

#### task.yaml says:
```yaml
- Missing city/start_date/end_date → 400 "Missing required parameters"
- Empty string parameters → 400 "Missing required parameters"
```

#### Tests MUST include:
```python
def test_missing_parameters():
    """Missing required parameters should return 400."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01")
    assert resp.status_code == 400
    data = resp.json()
    assert "Missing required parameters" in data.get("error", "")

def test_empty_string_parameter():
    """Empty string parameters should be treated as missing and return 400."""
    resp = requests.get(f"{BASE}?city=&start_date=2024-01-01&end_date=2024-01-31")
    assert resp.status_code == 400
    data = resp.json()
    assert "Missing required parameters" in data.get("error", "")
```

### 2. Optional Parameter Validation

#### task.yaml says:
```yaml
- filter_poor_quality must be "yes" or "no" (if provided)
- Invalid filter_poor_quality → 400 "Invalid filter_poor_quality value"
```

#### Tests MUST include:
```python
def test_filter_poor_quality_invalid_value():
    """filter_poor_quality must be 'yes' or 'no', not other values."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&filter_poor_quality=true")
    assert resp.status_code == 400
    data = resp.json()
    assert "Invalid filter_poor_quality value" in data.get("error", "")

def test_filter_poor_quality_defaults_to_no():
    """When filter_poor_quality is not provided, it should default to no."""
    resp1 = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31")
    resp2 = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&filter_poor_quality=no")
    
    assert resp1.status_code == 200
    assert resp2.status_code == 200
    
    data1 = resp1.json()
    data2 = resp2.json()
    assert data1["record_count"] == data2["record_count"]
```

### 3. Date Validation

#### task.yaml says:
```yaml
- Invalid date format → 400 "Invalid date format"
- start_date > end_date → 400 "start_date must not be after end_date"
- Date range > 180 days → 400 "Date range cannot exceed 180 days"
```

#### Tests MUST include:
```python
def test_invalid_date_format():
    """Invalid date format should return 400."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024/01/01&end_date=2024-01-31")
    assert resp.status_code == 400
    data = resp.json()
    assert "Invalid date format" in data.get("error", "")

def test_start_after_end():
    """start_date after end_date should return 400."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-31&end_date=2024-01-01")
    assert resp.status_code == 400
    data = resp.json()
    assert "start_date must not be after end_date" in data.get("error", "")

def test_date_range_exceeds_180_days():
    """Date range cannot exceed 180 days."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-07-01")
    assert resp.status_code == 400
    data = resp.json()
    assert "Date range cannot exceed 180 days" in data.get("error", "")

def test_date_range_exactly_180_days():
    """Date range of exactly 180 days should be allowed."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-06-29")
    # Should be 200 or 404 (not 400 for date range)
    assert resp.status_code in [200, 404]
```

### 4. HTTP Method Validation

#### task.yaml says:
```yaml
- Non-GET HTTP method → 405 "Method not allowed"
```

#### Tests MUST include:
```python
def test_http_method_post_rejected():
    """Server must reject POST requests with 405 Method Not Allowed."""
    resp = requests.post(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31")
    assert resp.status_code == 405
    data = resp.json()
    assert "Method not allowed" in data.get("error", "")

def test_http_method_put_rejected():
    """Server must reject PUT requests with 405 Method Not Allowed."""
    resp = requests.put(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31")
    assert resp.status_code == 405
    data = resp.json()
    assert "Method not allowed" in data.get("error", "")
```

## Advanced Validation Examples

### If task.yaml mentions outlier_threshold:

```yaml
- outlier_threshold must be a number between 0.1 and 10.0
- Invalid outlier_threshold → 400 "Invalid outlier_threshold value"
- Out of range → 400 "outlier_threshold must be between 0.1 and 10.0"
```

#### Required tests:
```python
def test_outlier_threshold_invalid_format():
    """outlier_threshold must be a valid number."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&outlier_threshold=abc")
    assert resp.status_code == 400
    data = resp.json()
    assert "Invalid outlier_threshold value" in data.get("error", "")

def test_outlier_threshold_too_low():
    """outlier_threshold must be at least 0.1."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&outlier_threshold=0.05")
    assert resp.status_code == 400
    data = resp.json()
    assert "outlier_threshold must be between 0.1 and 10.0" in data.get("error", "")

def test_outlier_threshold_too_high():
    """outlier_threshold must be at most 10.0."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&outlier_threshold=15.0")
    assert resp.status_code == 400
    data = resp.json()
    assert "outlier_threshold must be between 0.1 and 10.0" in data.get("error", "")

def test_outlier_threshold_valid_boundary():
    """outlier_threshold of exactly 0.1 or 10.0 should be accepted."""
    resp1 = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&outlier_threshold=0.1")
    resp2 = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&outlier_threshold=10.0")
    # Should not return 400 for valid boundary values
    assert resp1.status_code in [200, 404]
    assert resp2.status_code in [200, 404]
```

### If task.yaml mentions percentiles:

```yaml
- percentiles format: comma-separated numbers like "25,50,75"
- Invalid format → 400 "Invalid percentiles format"
- Values must be 0-100 → 400 "Percentile values must be between 0 and 100"
```

#### Required tests:
```python
def test_percentiles_invalid_format():
    """percentiles must be comma-separated numbers."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&percentiles=abc")
    assert resp.status_code == 400
    data = resp.json()
    assert "Invalid percentiles format" in data.get("error", "")

def test_percentiles_out_of_range():
    """Percentile values must be between 0 and 100."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&percentiles=25,150")
    assert resp.status_code == 400
    data = resp.json()
    assert "Percentile values must be between 0 and 100" in data.get("error", "")

def test_percentiles_valid():
    """Valid percentiles should be accepted."""
    resp = requests.get(f"{BASE}?city=Seattle&start_date=2024-01-01&end_date=2024-01-31&percentiles=25,50,75")
    # Should not fail validation
    assert resp.status_code in [200, 404]
```

## Coverage Verification Script

```python
def verify_coverage(task_yaml_path, test_file_path):
    """
    Verify that every error message in task.yaml has a corresponding test.
    """
    import re
    
    # Read task.yaml
    with open(task_yaml_path) as f:
        task_content = f.read()
    
    # Extract all error messages
    error_messages = re.findall(r'→ \d+ .*?"([^"]+)"', task_content)
    
    # Read test file
    with open(test_file_path) as f:
        test_content = f.read()
    
    # Check each error message is tested
    missing = []
    for msg in error_messages:
        if msg not in test_content:
            missing.append(msg)
    
    if missing:
        print(f"❌ Missing tests for error messages:")
        for msg in missing:
            print(f"   - {msg}")
        return False
    else:
        print("✅ All error messages are tested")
        return True
```

## Quick Reference: Test Coverage Pattern

For EVERY validation rule in task.yaml, create tests for:

1. **Happy path** - Valid input works
2. **Invalid format** - Wrong data type/format returns specific error
3. **Out of range** - Values outside allowed range return specific error  
4. **Missing required** - Missing parameter returns specific error
5. **Empty string** - Empty string treated as missing
6. **Boundary conditions** - Exact min/max values are accepted
7. **Default values** - Optional parameters use correct defaults
8. **Error message** - Exact error string from task.yaml appears in response

## Summary

✅ **DO:**
- Test every single validation rule mentioned in task.yaml
- Test every single error message mentioned in task.yaml
- Test both invalid cases AND boundary conditions
- Test empty strings are treated as missing
- Test default values for optional parameters
- Verify exact error message strings

❌ **DON'T:**
- Skip any validation branch
- Assume a validation works without testing it
- Only test happy paths
- Forget to test boundary conditions
- Use generic error checking (always check the specific error message)

Following this pattern ensures 11/11 score on "Behavior In Tests" validation! 🎯


