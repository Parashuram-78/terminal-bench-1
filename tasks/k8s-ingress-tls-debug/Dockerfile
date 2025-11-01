FROM python:3.11.9-slim-bullseye

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash=5.1-2+deb11u1 \
    curl=7.74.0-1.3+deb11u7 \
    ca-certificates=20210119 \
    openssl=1.1.1w-0+deb11u1 \
    && curl -L https://github.com/mikefarah/yq/releases/download/v4.44.2/yq_linux_amd64 -o /usr/bin/yq \
    && chmod +x /usr/bin/yq \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY manifests /workspace/manifests
