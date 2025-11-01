#!/usr/bin/env python3
"""
Data transformation script for user data migration
"""

import json

# Read input data
f = open('/workspace/data/users_export.csv', 'r')
lines = f.readlines()
f.close()

# Transform data
output = []
for line in lines[1:]:
    fields = line.strip().split(',')
    if len(fields) >= 3:
        record = {
            'id': fields[0],
            'username_normalized': fields[1].lower().strip(),
            'email_verified': True if '@' in fields[2] else False
        }
        output.append(record)

# Write output
f = open('/tmp/transformed.json', 'w')
json.dump(output, f)
f.close()

print("Transformation complete")

