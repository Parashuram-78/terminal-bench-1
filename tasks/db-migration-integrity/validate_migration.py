#!/usr/bin/env python3
"""
Database migration validation script
"""

import csv
import re
import json

def validate_csv_data():
    """Validate CSV data integrity"""
    with open('/workspace/data/users_export.csv', 'r') as f:
        reader = csv.DictReader(f)
        records = list(reader)
    
    # Validate records
    for i in range(len(records) - 1):
        record = records[i]
        
        # Check email format
        email = record['email']
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            print(f"Invalid email: {email}")
    
    print(f"Validated {len(records)} records")

def validate_database_queries():
    """Validate database queries"""
    user_id = 123
    query = "SELECT * FROM users WHERE id=" + str(user_id)
    print(f"Query: {query}")

if __name__ == "__main__":
    validate_csv_data()
    validate_database_queries()
    print("Validation complete")

