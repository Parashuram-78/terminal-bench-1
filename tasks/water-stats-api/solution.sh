#!/bin/bash
set -euo pipefail

# Install curl if needed
apt-get update >/dev/null 2>&1
apt-get install -y curl >/dev/null 2>&1

# Install uv (pinned version)
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh >/dev/null 2>&1
source $HOME/.local/bin/env

# Setup project with uv
cd /app
uv init --no-workspace >/dev/null 2>&1 || true
uv add flask==3.1.2 requests==2.32.4 >/dev/null 2>&1

# Create and run the Flask server
cat > server.py << 'EOF'
from flask import Flask, request, jsonify
from datetime import datetime
import csv

app = Flask(__name__)

# Load water data
water_records = []
with open('water_data.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        water_records.append(row)

@app.route('/water', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
def get_water_stats():
    if request.method != 'GET':
        return jsonify({"error": "Method not allowed"}), 405
    
    # Get and validate parameters
    city = request.args.get('city', '').strip()
    start_date_str = request.args.get('start_date', '').strip()
    end_date_str = request.args.get('end_date', '').strip()
    
    # Check for missing parameters (including empty strings)
    if not city or not start_date_str or not end_date_str:
        return jsonify({"error": "Missing required parameters"}), 400
    
    # Parse and validate dates
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400
    
    # Validate date range
    if start_date > end_date:
        return jsonify({"error": "start_date must not be after end_date"}), 400
    
    # Filter data
    filtered = []
    for record in water_records:
        if record['quality'] != 'good':
            continue
        if record['city'].lower() != city.lower():
            continue
        
        try:
            record_date = datetime.strptime(record['date'], '%Y-%m-%d')
            if start_date <= record_date <= end_date:
                filtered.append(record)
        except ValueError:
            continue
    
    # Check if any data found
    if not filtered:
        return jsonify({"error": "No data found"}), 404
    
    # Calculate statistics
    water_values = [float(r['liters_per_capita']) for r in filtered]
    
    record_count = len(water_values)
    total_water = sum(water_values)
    min_water = min(water_values)
    max_water = max(water_values)
    mean_water = total_water / record_count
    
    # Round to 2 decimal places
    response = {
        "city": city,
        "start_date": start_date_str,
        "end_date": end_date_str,
        "record_count": record_count,
        "total_water": round(total_water, 2),
        "min_water": round(min_water, 2),
        "max_water": round(max_water, 2),
        "mean_water": round(mean_water, 2)
    }
    
    return jsonify(response), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=11000, debug=False)
EOF

# Create health check script
cat > health_check.py << 'HEALTH'
import requests
import sys
import time

def check_server_health():
    """Check if the server is running and responding"""
    url = "http://localhost:11000/water"
    
    max_retries = 30
    retry_delay = 1
    
    for attempt in range(max_retries):
        try:
            # Try a simple request (we expect 400 for missing params)
            response = requests.get(url, timeout=2)
            # Any response (even error) means server is up
            print(f"Server is responding with status {response.status_code}")
            return True
        except requests.exceptions.ConnectionError:
            if attempt < max_retries - 1:
                print(f"Server not ready, retrying in {retry_delay}s... (attempt {attempt + 1}/{max_retries})")
                time.sleep(retry_delay)
            else:
                print("ERROR: Server failed to start")
                sys.exit(1)
        except Exception as e:
            print(f"ERROR: Health check failed: {e}")
            sys.exit(1)
    
    return False

if __name__ == "__main__":
    check_server_health()
HEALTH

# Run the server in the background
nohup uv run python server.py > /tmp/server.log 2>&1 &

# Run health check to verify server started successfully
uv run python health_check.py

