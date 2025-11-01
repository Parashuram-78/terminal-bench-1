FROM python:3.11.9-slim-bullseye

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash=5.1-2+deb11u1 \
    jq=1.6-2.1+deb11u1 \
    curl=7.74.0-1.3+deb11u15 \
    ca-certificates=20210119 \
    tmux=3.1c-1+deb11u1 \
    && curl -L https://github.com/mikefarah/yq/releases/download/v4.44.2/yq_linux_amd64 -o /usr/bin/yq \
    && chmod +x /usr/bin/yq \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY logs/statefulset-describe.txt /app/logs/
COPY logs/pvc-describe.txt /app/logs/
COPY logs/serviceaccount-describe.txt /app/logs/
COPY manifests/statefulset.yaml /app/manifests/
COPY manifests/clusterrole.yaml /app/manifests/
COPY manifests/storageclass.yaml /app/manifests/