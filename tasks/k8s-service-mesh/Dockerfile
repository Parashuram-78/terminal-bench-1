FROM ubuntu:22.04

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    ca-certificates \
    tmux \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY cluster-a-root.pem /workspace/cluster-a-root.pem
COPY cluster-b-ca-configmap.yaml /workspace/cluster-b-ca-configmap.yaml
COPY service-entry-cluster-a.yaml /workspace/service-entry-cluster-a.yaml
COPY peer-authentication.yaml /workspace/peer-authentication.yaml
COPY destination-rule-cluster-a.yaml /workspace/destination-rule-cluster-a.yaml

CMD ["/bin/bash"]
