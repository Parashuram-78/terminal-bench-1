FROM python:3.11.9-slim-bullseye

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash \
    jq \
    curl \
    ca-certificates \
    tmux \
    && curl -L https://github.com/mikefarah/yq/releases/download/v4.44.2/yq_linux_amd64 -o /usr/bin/yq \
    && chmod +x /usr/bin/yq \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY logs/pvc-status.json /app/logs/
COPY logs/storage-usage.txt /app/logs/
COPY config/resource-quota-data-processing.yaml /app/config/
COPY config/resource-quota-monitoring.yaml /app/config/
COPY config/recommended-quotas.txt /app/config/

