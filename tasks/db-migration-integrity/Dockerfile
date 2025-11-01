FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    bash \
    coreutils \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /workspace

# Copy task files
COPY migration.sql /workspace/
COPY db_config.json /workspace/
COPY checksums.txt /workspace/
COPY restore_backup.sh /workspace/
COPY rollback.sql /workspace/
COPY validate_migration.py /workspace/
COPY transform_data.py /workspace/
COPY data/ /workspace/data/

# Set incorrect permissions on restore_backup.sh (intentional issue)
RUN chmod 0666 /workspace/restore_backup.sh

# Make data file read-only to prevent cheating
RUN chmod 0444 /workspace/data/users_export.csv

# Set working directory
WORKDIR /workspace

CMD ["/bin/bash"]

