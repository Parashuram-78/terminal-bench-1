FROM python:3.11.9-slim-bullseye

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash=5.1-2+deb11u1 \
    jq=1.6-2.1+deb11u1 \
    curl=7.74.0-1.3+deb11u15 \
    ca-certificates=20210119 \
    tmux=3.1c-1+deb11u1 \
    openssl=1.1.1w-0+deb11u4 \
    && curl -L https://github.com/mikefarah/yq/releases/download/v4.44.2/yq_linux_amd64 -o /usr/bin/yq \
    && chmod +x /usr/bin/yq \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY logs/ingress-describe.txt /app/logs/
COPY logs/service-describe.txt /app/logs/
COPY logs/ingress-controller.log /app/logs/
COPY config/ingress.yaml /app/config/
COPY config/service.yaml /app/config/
COPY config/tls-secret.yaml /app/config/
