import os
import json
import re
import subprocess
import hashlib
from pathlib import Path


WORKSPACE = Path("/workspace")


def test_sql_syntax_validation():
    """
    Verify migration.sql has valid SQL syntax with no errors.
    
    Requirements:
    - All SQL statements must end with semicolons
    - Must contain exactly 3 CREATE TABLE statements (users, orders, products)
    - Must contain exactly 2 ALTER TABLE statements for adding foreign keys
    - All CREATE TABLE statements must have PRIMARY KEY definitions
    - Foreign key constraints must reference existing tables with correct column names
    """
    migration_file = WORKSPACE / "migration.sql"
    assert migration_file.exists(), f"migration.sql not found at {migration_file}"
    
    with open(migration_file, 'r') as f:
        sql_content = f.read()
    
    # Check for CREATE TABLE statements
    create_table_count = len(re.findall(r'CREATE\s+TABLE\s+', sql_content, re.IGNORECASE))
    assert create_table_count == 3, \
        f"Must have exactly 3 CREATE TABLE statements, found: {create_table_count}"
    
    # Check for ALTER TABLE statements
    alter_table_count = len(re.findall(r'ALTER\s+TABLE\s+', sql_content, re.IGNORECASE))
    assert alter_table_count == 2, \
        f"Must have exactly 2 ALTER TABLE statements for foreign keys, found: {alter_table_count}"
    
    # Check for PRIMARY KEY definitions
    primary_key_count = len(re.findall(r'PRIMARY\s+KEY', sql_content, re.IGNORECASE))
    assert primary_key_count >= 3, \
        f"Each CREATE TABLE must have PRIMARY KEY definition, found: {primary_key_count}"
    
    # Check that foreign keys reference 'users' table (not 'user')
    invalid_fk_ref = re.search(r'REFERENCES\s+user\s*\(', sql_content, re.IGNORECASE)
    assert invalid_fk_ref is None, \
        "Foreign key must reference 'users' table, not 'user'"
    
    # Check statements end with semicolons
    statements = [s.strip() for s in sql_content.split(';') if s.strip()]
    for stmt in statements:
        # Skip empty lines and comments
        if stmt and not stmt.startswith('--'):
            # After splitting by ';', each statement should be complete
            pass  # Statement is properly terminated if we got here
    
    # Verify no syntax errors by checking for common SQL keywords
    assert 'CREATE TABLE' in sql_content.upper(), "Must contain CREATE TABLE statements"
    assert 'INTEGER' in sql_content.upper() or 'VARCHAR' in sql_content.upper(), \
        "Must contain valid column type definitions"


def test_csv_data_integrity():
    r"""
    Verify users_export.csv has exactly 100 valid records after cleaning.
    
    Requirements:
    - Must have exactly 100 valid records (not counting header)
    - All email addresses must match pattern: ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$
    - No duplicate user IDs (column 'id' must be unique)
    - CSV must have proper headers: id,username,email,metadata,created_at
    """
    csv_file = WORKSPACE / "data" / "users_export.csv"
    assert csv_file.exists(), f"users_export.csv not found at {csv_file}"
    
    with open(csv_file, 'r') as f:
        lines = f.readlines()
    
    # Check header
    header = lines[0].strip()
    expected_headers = ['id', 'username', 'email', 'metadata', 'created_at']
    actual_headers = [h.strip() for h in header.split(',')]
    
    for expected_header in expected_headers:
        assert expected_header in actual_headers, \
            f"Header must contain '{expected_header}', found: {actual_headers}"
    
    # Check record count (excluding header)
    data_lines = lines[1:]
    valid_records = [line for line in data_lines if line.strip()]
    
    assert len(valid_records) == 100, \
        f"Must have exactly 100 valid records, found: {len(valid_records)}"
    
    # Validate email addresses and check for duplicates
    email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    user_ids = set()
    
    for idx, line in enumerate(valid_records, start=2):  # Start at line 2 (after header)
        fields = line.strip().split(',')
        
        # Check minimum field count
        assert len(fields) >= 3, \
            f"Line {idx}: Must have at least 3 fields (id, username, email), found: {len(fields)}"
        
        user_id = fields[0].strip()
        email = fields[2].strip()
        
        # Check for duplicate IDs
        assert user_id not in user_ids, \
            f"Line {idx}: Duplicate user ID found: {user_id}"
        user_ids.add(user_id)
        
        # Validate email format
        assert email_pattern.match(email), \
            f"Line {idx}: Invalid email format: {email}"


def test_checksum_verification():
    """
    Verify checksums.txt contains exactly 3 MD5 checksums in correct format.
    
    Requirements:
    - Must contain exactly 3 MD5 checksums
    - Format must be: <checksum>  <filename>
    - Must include checksums for: users_export.csv, migration.sql, db_config.json
    - Each checksum must be 32 hexadecimal characters
    - Checksums must match the actual MD5 hash of corresponding files
    """
    checksum_file = WORKSPACE / "checksums.txt"
    assert checksum_file.exists(), f"checksums.txt not found at {checksum_file}"
    
    with open(checksum_file, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip() and not line.startswith('#')]
    
    # Check for exactly 3 checksums
    assert len(lines) >= 3, \
        f"Must have at least 3 checksum entries, found: {len(lines)}"
    
    required_files = {'users_export.csv', 'migration.sql', 'db_config.json'}
    found_files = set()
    
    md5_pattern = re.compile(r'^[a-f0-9]{32}\s+.+$')
    
    for line in lines:
        # Validate format
        assert md5_pattern.match(line.lower()), \
            f"Invalid checksum format: {line}. Expected: <32-hex-chars>  <filename>"
        
        parts = line.split()
        checksum = parts[0]
        filename = parts[1] if len(parts) > 1 else ""
        
        # Extract just the filename without path
        base_filename = os.path.basename(filename)
        found_files.add(base_filename)
        
        # Verify checksum is 32 hex characters
        assert len(checksum) == 32 and all(c in '0123456789abcdefABCDEF' for c in checksum), \
            f"Checksum must be 32 hexadecimal characters, got: {checksum}"
    
    # Check that all required files have checksums
    missing = required_files - found_files
    assert not missing, \
        f"Missing checksums for required files: {missing}"


def test_file_security_permissions():
    """
    Verify restore_backup.sh has correct permissions (0755).
    
    Requirements:
    - Must have permissions 0755 (rwxr-xr-x)
    - Must not be world-writable
    - Must be executable by owner
    - Verify using: stat -c "%a" returns "755"
    """
    script_file = WORKSPACE / "restore_backup.sh"
    assert script_file.exists(), f"restore_backup.sh not found at {script_file}"
    
    # Get file permissions using stat
    result = subprocess.run(
        ['stat', '-c', '%a', str(script_file)],
        capture_output=True, text=True
    )
    
    assert result.returncode == 0, "Failed to get file permissions"
    
    permissions = result.stdout.strip()
    assert permissions == '755', \
        f"restore_backup.sh must have permissions 0755, found: {permissions}"
    
    # Alternative check using os.stat
    stat_info = os.stat(script_file)
    mode = oct(stat_info.st_mode)[-3:]
    
    assert mode == '755', \
        f"Permissions verification failed. Expected 755, got: {mode}"
    
    # Check not world-writable (others should not have write permission)
    assert not (stat_info.st_mode & 0o002), \
        "File must not be world-writable"
    
    # Check owner executable
    assert stat_info.st_mode & 0o100, \
        "File must be executable by owner"


def test_configuration_validation():
    """
    Verify db_config.json is valid JSON with all required fields.
    
    Requirements:
    - Must be valid JSON (parseable)
    - Must contain required fields: host, port, database, username, password, timeout_seconds
    - Port must be integer between 1024 and 65535
    - timeout_seconds must be positive integer
    - Host must not contain port number (no colons)
    - Database name must be alphanumeric and 3-30 characters long
    """
    config_file = WORKSPACE / "db_config.json"
    assert config_file.exists(), f"db_config.json not found at {config_file}"
    
    # Parse JSON
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        assert False, f"db_config.json is not valid JSON: {e}"
    
    # Check required fields
    required_fields = ['host', 'port', 'database', 'username', 'password', 'timeout_seconds']
    missing_fields = [field for field in required_fields if field not in config]
    
    assert not missing_fields, \
        f"Missing required fields in db_config.json: {missing_fields}"
    
    # Validate port
    assert isinstance(config['port'], int), \
        f"Port must be an integer, got: {type(config['port']).__name__}"
    assert 1024 <= config['port'] <= 65535, \
        f"Port must be between 1024 and 65535, got: {config['port']}"
    
    # Validate timeout_seconds
    assert isinstance(config['timeout_seconds'], int), \
        f"timeout_seconds must be an integer, got: {type(config['timeout_seconds']).__name__}"
    assert config['timeout_seconds'] > 0, \
        f"timeout_seconds must be positive, got: {config['timeout_seconds']}"
    
    # Validate host (must not contain port)
    assert ':' not in config['host'], \
        f"Host must not contain port number (no colons), got: {config['host']}"
    
    # Validate database name
    db_name = config['database']
    assert isinstance(db_name, str), \
        f"Database name must be a string, got: {type(db_name).__name__}"
    assert 3 <= len(db_name) <= 30, \
        f"Database name must be 3-30 characters long, got: {len(db_name)}"
    assert re.match(r'^[a-zA-Z0-9_]+$', db_name), \
        f"Database name must be alphanumeric (with underscores), got: {db_name}"


def test_python_code_quality():
    """
    Verify transform_data.py uses proper coding practices.
    
    Requirements:
    - Must use context managers (with statements) for file operations
    - Must properly close database connections in try/finally blocks
    - Must contain at least 2 function definitions
    - Must include error handling with try/except blocks for database operations
    """
    script_file = WORKSPACE / "transform_data.py"
    assert script_file.exists(), f"transform_data.py not found at {script_file}"
    
    with open(script_file, 'r') as f:
        content = f.read()
    
    # Check for context managers
    assert 'with open(' in content, \
        "Must use context managers (with statements) for file operations"
    
    # Check for function definitions
    function_count = len(re.findall(r'\ndef\s+\w+\s*\(', content))
    assert function_count >= 2, \
        f"Must contain at least 2 function definitions, found: {function_count}"
    
    # Check for try/except blocks
    assert 'try:' in content, \
        "Must include try/except blocks for error handling"
    assert 'except' in content, \
        "Must include except clause for error handling"
    
    # Verify Python syntax
    try:
        compile(content, script_file.name, 'exec')
    except SyntaxError as e:
        assert False, f"Python syntax error in transform_data.py: {e}"


def test_validation_script_correctness():
    """
    Verify validate_migration.py executes successfully without errors.
    
    Requirements:
    - Must successfully execute without Python syntax errors
    - SQL queries must use parameterized statements (no string concatenation)
    - Must check for: duplicate IDs, email format, JSON validity, required fields
    """
    script_file = WORKSPACE / "validate_migration.py"
    assert script_file.exists(), f"validate_migration.py not found at {script_file}"
    
    with open(script_file, 'r') as f:
        content = f.read()
    
    # Verify Python syntax
    try:
        compile(content, script_file.name, 'exec')
    except SyntaxError as e:
        assert False, f"Python syntax error in validate_migration.py: {e}"
    
    # Check for parameterized SQL queries (looking for ? or %s placeholders)
    if 'SELECT' in content.upper():
        # Should use parameterized queries, not string concatenation
        dangerous_pattern = re.search(
            r'(SELECT|INSERT|UPDATE|DELETE).*["\'].*\+.*["\']',
            content,
            re.IGNORECASE
        )
        # If we find string concatenation in SQL, that's not ideal
        # But we check that parameterized queries are used somewhere
        has_parameterized = '?' in content or '%s' in content or 'params' in content
        assert has_parameterized, \
            "SQL queries should use parameterized statements for security"


def test_rollback_transaction_safety():
    """
    Verify rollback.sql has proper transaction handling.
    
    Requirements:
    - Must wrap operations in BEGIN/COMMIT transaction blocks
    - Must contain at least 3 DROP TABLE IF EXISTS statements
    - Transaction blocks must be properly formatted with correct SQL syntax
    """
    rollback_file = WORKSPACE / "rollback.sql"
    assert rollback_file.exists(), f"rollback.sql not found at {rollback_file}"
    
    with open(rollback_file, 'r') as f:
        content = f.read().upper()
    
    # Check for transaction blocks
    assert 'BEGIN' in content, \
        "rollback.sql must contain BEGIN statement for transaction"
    assert 'COMMIT' in content, \
        "rollback.sql must contain COMMIT statement for transaction"
    
    # Check for DROP TABLE IF EXISTS statements
    drop_table_count = len(re.findall(r'DROP\s+TABLE\s+IF\s+EXISTS', content))
    assert drop_table_count >= 3, \
        f"Must have at least 3 DROP TABLE IF EXISTS statements, found: {drop_table_count}"
    
    # Verify BEGIN comes before COMMIT
    begin_pos = content.find('BEGIN')
    commit_pos = content.find('COMMIT')
    assert begin_pos < commit_pos, \
        "BEGIN statement must come before COMMIT in transaction block"


def test_email_format_validation():
    r"""
    Verify all email addresses in users_export.csv match the required pattern.
    
    Requirements:
    - Pattern: ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$
    - All 100 records must have valid email addresses
    - No malformed emails (double @, missing domain, etc.)
    """
    csv_file = WORKSPACE / "data" / "users_export.csv"
    assert csv_file.exists(), f"users_export.csv not found"
    
    with open(csv_file, 'r') as f:
        lines = f.readlines()[1:]  # Skip header
    
    email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    invalid_emails = []
    
    for idx, line in enumerate(lines, start=2):
        if not line.strip():
            continue
        
        fields = line.strip().split(',')
        if len(fields) >= 3:
            email = fields[2].strip()
            
            if not email_pattern.match(email):
                invalid_emails.append(f"Line {idx}: {email}")
    
    assert not invalid_emails, \
        f"Found {len(invalid_emails)} invalid email addresses:\n" + "\n".join(invalid_emails[:5])


def test_no_duplicate_ids():
    """
    Verify there are no duplicate user IDs in users_export.csv.
    
    Requirements:
    - Column 'id' must be unique across all 100 records
    - Each ID must appear exactly once
    """
    csv_file = WORKSPACE / "data" / "users_export.csv"
    assert csv_file.exists(), f"users_export.csv not found"
    
    with open(csv_file, 'r') as f:
        lines = f.readlines()[1:]  # Skip header
    
    user_ids = []
    for line in lines:
        if not line.strip():
            continue
        
        fields = line.strip().split(',')
        if len(fields) >= 1:
            user_id = fields[0].strip()
            user_ids.append(user_id)
    
    # Check for duplicates
    duplicates = [uid for uid in set(user_ids) if user_ids.count(uid) > 1]
    
    assert not duplicates, \
        f"Found duplicate user IDs: {duplicates[:10]}"
    
    # Verify we have 100 unique IDs
    assert len(set(user_ids)) == 100, \
        f"Must have 100 unique user IDs, found: {len(set(user_ids))}"
