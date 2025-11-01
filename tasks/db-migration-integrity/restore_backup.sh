#!/bin/bash
# Backup restoration script
# This file has incorrect permissions (will be set to 0666 in Dockerfile)

echo "Restoring database backup..."

# Check if backup file exists
if [ ! -f "/backup/database.sql" ]; then
    echo "Error: Backup file not found"
    exit 1
fi

# Restore database
psql -U admin -d migration_db < /backup/database.sql

echo "Backup restored successfully"

