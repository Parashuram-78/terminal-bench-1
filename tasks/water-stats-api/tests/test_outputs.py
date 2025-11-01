"""Tests for water consumption statistics API server."""

import pytest
import requests
import time

BASE_URL = "http://localhost:11000"

@pytest.fixture(scope="module")
def wait_for_server():
    """Waits for the server to be ready before running tests."""
    max_retries = 30
    for i in range(max_retries):
        try:
            response = requests.get(f"{BASE_URL}/water", params={
                "city": "Singapore",
                "start_date": "2024-09-01",
                "end_date": "2024-09-30"
            }, timeout=2)
            if response.status_code in [200, 400, 404, 405]:
                return
        except requests.exceptions.RequestException:
            if i < max_retries - 1:
                time.sleep(1)
            else:
                raise
    pytest.fail("Server did not start within expected time")

def test_server_health(wait_for_server):
    """Verifies the server is running and responding to requests."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code in [200, 400, 404, 405], "Server should respond with valid status code"

def test_missing_required_parameters(wait_for_server):
    """Checks 400 error when required parameters are missing."""
    response = requests.get(f"{BASE_URL}/water")
    assert response.status_code == 400, "Should return 400 for missing parameters"
    data = response.json()
    assert "error" in data, "Response should contain error field"
    assert "Missing required parameters" in data["error"]

def test_missing_all_parameters(wait_for_server):
    """Verifies 400 error when no parameters are provided."""
    response = requests.get(f"{BASE_URL}/water")
    assert response.status_code == 400
    data = response.json()
    assert "error" in data, "Response should contain error field"

def test_empty_string_parameter(wait_for_server):
    """Checks 400 error when parameters are empty strings."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 400
    data = response.json()
    assert "error" in data, "Response should contain error field"
    assert "Missing required parameters" in data["error"]

def test_invalid_date_format(wait_for_server):
    """Verifies 400 error for invalid date format."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "09-01-2024",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 400
    data = response.json()
    assert "error" in data, "Response should contain error field"
    assert "Invalid date format" in data["error"]

def test_start_after_end(wait_for_server):
    """Checks 400 error when start_date is after end_date."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-10-01",
        "end_date": "2024-09-01"
    })
    assert response.status_code == 400
    data = response.json()
    assert "error" in data, "Response should contain error field"
    assert "start_date must not be after end_date" in data["error"]

def test_no_data_found(wait_for_server):
    """Verifies 404 error when no data matches the filter criteria."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "NonExistentCity",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 404
    data = response.json()
    assert "error" in data, "Response should contain error field"
    assert "No data found" in data["error"]

def test_http_method_post_rejected(wait_for_server):
    """Ensures POST requests are rejected with 405 status."""
    response = requests.post(f"{BASE_URL}/water", data={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 405
    data = response.json()
    assert "error" in data, "Response should contain error field"

def test_http_method_put_rejected(wait_for_server):
    """Ensures PUT requests are rejected with 405 status."""
    response = requests.put(f"{BASE_URL}/water", data={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 405
    data = response.json()
    assert "error" in data, "Response should contain error field"

def test_http_method_delete_rejected(wait_for_server):
    """Ensures DELETE requests are rejected with 405 status."""
    response = requests.delete(f"{BASE_URL}/water")
    assert response.status_code == 405
    data = response.json()
    assert "error" in data, "Response should contain error field"

def test_http_method_patch_rejected(wait_for_server):
    """Ensures PATCH requests are rejected with 405 status."""
    response = requests.patch(f"{BASE_URL}/water", data={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 405
    data = response.json()
    assert "error" in data, "Response should contain error field"

def test_case_insensitive_city_match(wait_for_server):
    """Verifies that city parameter is case-insensitive."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "singapore", "Should preserve original case from request"
    assert data["record_count"] > 0

def test_response_has_all_fields(wait_for_server):
    """Checks that response contains all required fields."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 200
    data = response.json()
    
    required_fields = ["city", "start_date", "end_date", "record_count", 
                      "total_water", "min_water", "max_water", "mean_water"]
    for field in required_fields:
        assert field in data, f"Response missing required field: {field}"

def test_content_type_json(wait_for_server):
    """Verifies that response has Content-Type: application/json."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert "application/json" in response.headers.get("Content-Type", "")

def test_singapore_september_water(wait_for_server):
    """Tests accurate statistics for Singapore in September 2024."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Should have: 145, 148, 142, 150, 146, 140 (6 good records in Sept)
    assert data["record_count"] == 6
    assert data["min_water"] == 140.0
    assert data["max_water"] == 150.0
    assert data["total_water"] == 871.0
    assert data["mean_water"] == round(871.0 / 6, 2)

def test_dubai_water_consumption(wait_for_server):
    """Tests Dubai's high water consumption statistics."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Dubai",
        "start_date": "2024-09-01",
        "end_date": "2024-09-30"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Dubai should have high water consumption (above 250)
    assert data["mean_water"] > 250.0
    assert data["record_count"] == 5

def test_copenhagen_low_water_consumption(wait_for_server):
    """Tests Copenhagen's low water consumption (efficient usage)."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Copenhagen",
        "start_date": "2024-09-01",
        "end_date": "2024-10-31"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Copenhagen should have low consumption (efficient)
    assert data["mean_water"] < 120.0
    assert data["record_count"] > 0

def test_mumbai_developing_economy_water(wait_for_server):
    """Tests Mumbai's water consumption pattern (developing economy)."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Mumbai",
        "start_date": "2024-09-01",
        "end_date": "2024-10-31"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Mumbai should have lower consumption
    assert data["mean_water"] < 110.0
    assert data["record_count"] > 0

def test_las_vegas_desert_water(wait_for_server):
    """Tests Las Vegas' extremely high water consumption (desert climate)."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "LasVegas",
        "start_date": "2024-09-01",
        "end_date": "2024-10-31"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Las Vegas should have very high consumption (desert + tourism)
    assert data["mean_water"] > 300.0
    assert data["min_water"] > 300.0

def test_multi_month_date_range(wait_for_server):
    """Verifies correct filtering across multiple months."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Tokyo",
        "start_date": "2024-09-01",
        "end_date": "2024-11-30"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Tokyo should have records across Sept, Oct, Nov
    assert data["record_count"] > 10
    assert data["mean_water"] > 160.0

def test_single_day_range(wait_for_server):
    """Tests query with start_date equal to end_date."""
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-09-05",
        "end_date": "2024-09-05"
    })
    assert response.status_code == 200
    data = response.json()
    
    assert data["record_count"] == 1
    assert data["total_water"] == 145.0
    assert data["min_water"] == 145.0
    assert data["max_water"] == 145.0
    assert data["mean_water"] == 145.0

def test_quality_filtering_excludes_poor_records(wait_for_server):
    """Verifies that poor quality records are excluded from results."""
    # Date range includes poor quality records for Singapore
    response = requests.get(f"{BASE_URL}/water", params={
        "city": "Singapore",
        "start_date": "2024-09-20",
        "end_date": "2024-09-25"
    })
    assert response.status_code == 200
    data = response.json()
    
    # Should only include: 150 (Sept 20), 146 (Sept 25)
    # Sept 22 has -20 with "poor" quality - should be excluded
    assert data["record_count"] == 2
    assert data["min_water"] >= 0, "Negative values should be excluded"

