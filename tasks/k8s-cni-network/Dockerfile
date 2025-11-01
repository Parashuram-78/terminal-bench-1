FROM python:3.11.9-slim-bullseye


RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    bash \
    jq \
    curl \
    ca-certificates \
    tmux \
    openssl \
    iproute2 \
    && curl -L https://github.com/mikefarah/yq/releases/download/v4.44.2/yq_linux_amd64 -o /usr/bin/yq \
    && chmod +x /usr/bin/yq \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY logs/calicoctl-ipam-show-node-c-1.txt /app/logs/
COPY logs/pod-list-node-c-1.json /app/logs/
COPY config/bgp-peers-zone-c.yaml /app/config/
COPY config/route-reflectors.txt /app/config/
COPY config/bgp-peers-zone-a.yaml /app/config/