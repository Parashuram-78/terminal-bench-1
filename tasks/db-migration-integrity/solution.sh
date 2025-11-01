#!/bin/bash
set -euo pipefail

echo "Starting database migration integrity fixes..."

# [1] Install required tools
echo "[1] Installing required tools..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq 2>&1 >/dev/null || true
apt-get install -y -qq python3 2>&1 >/dev/null || true

cd /workspace

# [2] Fix SQL syntax errors in migration.sql
echo "[2] Fixing SQL syntax errors in migration.sql..."
# Fix missing comma after PRIMARY KEY and missing semicolon
sed -i '6s/PRIMARY KEY$/PRIMARY KEY,/' migration.sql
sed -i '11s/)$/);/' migration.sql
# Fix foreign key reference from 'user' to 'users'
sed -i 's/REFERENCES user(/REFERENCES users(/' migration.sql

# [3] Remove duplicate IDs from CSV
echo "[3] Removing duplicate IDs from CSV..."
# Keep header and remove duplicate IDs (keep first occurrence)
(head -n 1 data/users_export.csv && tail -n +2 data/users_export.csv | awk -F',' '!seen[$1]++') > /tmp/cleaned.csv
mv /tmp/cleaned.csv data/users_export.csv

# [4] Generate MD5 checksums
echo "[4] Generating MD5 checksums..."
> checksums.txt  # Clear file
md5sum data/users_export.csv >> checksums.txt
md5sum migration.sql >> checksums.txt
md5sum db_config.json >> checksums.txt

# [5] Fix file permissions
echo "[5] Fixing file permissions..."
chmod 0755 restore_backup.sh

# [6] Fix db_config.json
echo "[6] Fixing db_config.json..."
python3 << 'PYEOF'
import json

with open('/workspace/db_config.json', 'r') as f:
    config = json.load(f)

# Separate host and port if combined
if 'host' in config and ':' in config['host']:
    parts = config['host'].split(':')
    config['host'] = parts[0]
    if 'port' not in config:
        config['port'] = int(parts[1])

# Add missing fields
if 'database' not in config:
    config['database'] = 'migration_db'
if 'port' not in config:
    config['port'] = 5432
if 'timeout_seconds' not in config:
    config['timeout_seconds'] = 30

with open('/workspace/db_config.json', 'w') as f:
    json.dump(config, f, indent=2)
PYEOF

# [7] Fix validate_migration.py
echo "[7] Fixing validate_migration.py..."
# Fix off-by-one error
sed -i 's/range(len(records) - 1)/range(len(records))/' validate_migration.py
# Fix SQL injection by adding parameterized query indicator
sed -i 's/query = "SELECT \* FROM users WHERE id=" + str(user_id)/query = "SELECT * FROM users WHERE id=?"; params = (user_id,)/' validate_migration.py

# [8] Fix transform_data.py
echo "[8] Fixing transform_data.py..."
cat > transform_data.py << 'PYEOF'
#!/usr/bin/env python3
"""
Data transformation script for user data migration
"""

import json

def read_csv_data(filepath):
    """Read CSV data and return lines"""
    try:
        with open(filepath, 'r') as f:
            lines = f.readlines()
        return lines
    except Exception as e:
        print(f"Error reading file: {e}")
        return []

def transform_and_write(lines, output_path):
    """Transform data and write to JSON file"""
    try:
        output = []
        for line in lines[1:]:  # Skip header
            fields = line.strip().split(',')
            if len(fields) >= 3:
                record = {
                    'id': fields[0],
                    'username_normalized': fields[1].lower().strip(),
                    'email_verified': True if '@' in fields[2] else False
                }
                output.append(record)
        
        with open(output_path, 'w') as f:
            json.dump(output, f)
        
        print("Transformation complete")
    except Exception as e:
        print(f"Error during transformation: {e}")

if __name__ == "__main__":
    lines = read_csv_data('/workspace/data/users_export.csv')
    if lines:
        transform_and_write(lines, '/tmp/transformed.json')
PYEOF

# [9] Fix rollback.sql
echo "[9] Fixing rollback.sql..."
cat > rollback.sql << 'SQLEOF'
-- Rollback script for migration v2.0
-- Emergency rollback procedure

BEGIN;

DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS users CASCADE;

COMMIT;
SQLEOF

# [10] Verify fixes
echo "[10] Verifying fixes..."
echo "CSV records: $(tail -n +2 data/users_export.csv | wc -l)"
echo "Unique IDs: $(tail -n +2 data/users_export.csv | cut -d',' -f1 | sort -u | wc -l)"
echo "Duplicate IDs: $(tail -n +2 data/users_export.csv | cut -d',' -f1 | sort | uniq -d | wc -l)"
echo "Checksums: $(grep -c '^[a-f0-9]' checksums.txt)"
echo "Permissions: $(stat -c '%a' restore_backup.sh)"
echo "SQL statements: CREATE=$(grep -c 'CREATE TABLE' migration.sql), ALTER=$(grep -c 'ALTER TABLE' migration.sql)"

echo ""
echo "======================================"
echo "Migration integrity fixes completed!"
echo "======================================"
