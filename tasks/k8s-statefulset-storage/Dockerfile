FROM ghcr.io/laude-institute/t-bench/python-3-13:20250620

RUN apt-get update && apt-get install -y curl ca-certificates wget gnupg jq bc && rm -rf /var/lib/apt/lists/*
RUN wget -qO /usr/local/bin/yq https://github.com/mikefarah/yq/releases/download/v4.44.2/yq_linux_amd64 && chmod +x /usr/local/bin/yq
WORKDIR /app

COPY manifests /app/manifests
COPY cluster-metrics.json /app/cluster-metrics.json


