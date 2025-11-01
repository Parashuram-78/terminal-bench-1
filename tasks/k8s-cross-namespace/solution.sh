#!/bin/bash
set -euo pipefail

yq eval '.spec.replicas = 2' -i manifests/coredns-deployment.yaml
yq eval '.spec.template.spec.containers[0].image = "coredns/coredns:1.11.1"' -i manifests/coredns-deployment.yaml

yq eval '.metadata.namespace = "prod-web"' -i manifests/frontend-deployment.yaml
yq eval '.spec.template.spec.dnsPolicy = "ClusterFirst"' -i manifests/frontend-deployment.yaml

yq eval '.metadata.name = "backend-svc"' -i manifests/backend-svc.yaml
yq eval '.metadata.namespace = "prod-api"' -i manifests/backend-svc.yaml
yq eval '.spec.selector.app = "backend"' -i manifests/backend-svc.yaml
yq eval '.spec.ports[0].port = 80' -i manifests/backend-svc.yaml

yq eval '.metadata.namespace = "prod-api"' -i manifests/backend-deployment.yaml
yq eval '.metadata.labels.app = "backend"' -i manifests/backend-deployment.yaml
yq eval '.spec.selector.matchLabels.app = "backend"' -i manifests/backend-deployment.yaml
yq eval '.spec.template.metadata.labels.app = "backend"' -i manifests/backend-deployment.yaml

yq eval '.spec.egress = [{
  "to":[
    {"namespaceSelector":{"matchLabels":{"kubernetes.io/metadata.name":"kube-system"}},
     "podSelector":{"matchLabels":{"app":"coredns"}}},
    {"namespaceSelector":{"matchLabels":{"kubernetes.io/metadata.name":"debug"}},
     "podSelector":{"matchLabels":{"app":"dns-debug"}}}
  ],
  "ports":[{"protocol":"UDP","port":53},{"protocol":"TCP","port":53}]
}]' -i manifests/networkpolicy.yaml

yq eval '.metadata.name = "allow-dns"' -i manifests/networkpolicy.yaml

grep -E "ClusterFirst|coredns/coredns|backend-svc|allow-dns" -R manifests || true
