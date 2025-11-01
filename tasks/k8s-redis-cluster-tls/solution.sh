#!/bin/bash

set -euo pipefail
cd /workspace/manifests

# Command 1: Fix StatefulSet serviceName
yq -i '.spec.serviceName = "redis-cluster-svc"' statefulset.yaml

# Command 2: Fix volumeClaimTemplate name typo (redis-date-claim -> redis-data-claim)
yq -i '.spec.volumeClaimTemplates[0].metadata.name = "redis-data-claim"' statefulset.yaml

# Command 3: Add initContainer for TLS setup
yq -i '.spec.template.spec.initContainers = [{"name": "tls-setup", "image": "busybox:1.36", "command": ["/bin/sh", "-c", "cp /tls-source/tls.crt /tls-config/tls.crt && cp /tls-source/tls.key /tls-config/tls.key"], "volumeMounts": [{"name": "tls-certs", "mountPath": "/tls-source"}, {"name": "tls-config", "mountPath": "/tls-config"}]}]' statefulset.yaml

# Command 4: Add tls-config emptyDir volume to StatefulSet
yq -i '.spec.template.spec.volumes += [{"name": "tls-config", "emptyDir": {}}]' statefulset.yaml

# Command 5: Add tls-certs Secret volume to StatefulSet
yq -i '.spec.template.spec.volumes += [{"name": "tls-certs", "secret": {"secretName": "redis-tls-secret"}}]' statefulset.yaml

# Command 6: Add tls-config volume mount to main Redis container
yq -i '.spec.template.spec.containers[0].volumeMounts += [{"name": "tls-config", "mountPath": "/tls-config"}]' statefulset.yaml

# Command 7: Remove old redis-storage emptyDir volume if it exists
yq -i 'del(.spec.template.spec.volumes[] | select(.name == "redis-storage"))' statefulset.yaml

# Command 8: Fix Deployment to use Secret instead of ConfigMap for password
yq -i '.spec.template.spec.containers[0].env[0].valueFrom.secretKeyRef = {"name": "redis-auth-secret", "key": "redis_password"}' deployment.yaml

# Command 9: Remove configMapKeyRef from Deployment
yq -i 'del(.spec.template.spec.containers[0].env[0].valueFrom.configMapKeyRef)' deployment.yaml

# Command 10: Make Service headless by setting clusterIP to None
yq -i '.spec.clusterIP = "None"' service.yaml

# Command 11: Update Secret to have redis_password key instead of password
yq -i 'del(.data.password) | .data.redis_password = "cmVkaXNTRUNSRVQxMjM="' secret.yaml

# Command 12: Fix ConfigMap TLS certificate path
sed -i 's|tls-cert-file /etc/ssl/redis/tls.crt|tls-cert-file /tls-config/tls.crt|g' configmap.yaml

# Command 13: Fix ConfigMap TLS key path
sed -i 's|tls-key-file /etc/ssl/redis/tls.key|tls-key-file /tls-config/tls.key|g' configmap.yaml

# Command 14: Fix NetworkPolicy to allow from tier=application instead of role=client
yq -i '.spec.ingress[0].from[0].podSelector.matchLabels.tier = "application"' networkpolicy.yaml

# Command 15: Remove old role label from NetworkPolicy
yq -i 'del(.spec.ingress[0].from[0].podSelector.matchLabels.role)' networkpolicy.yaml

# Command 16: Fix NetworkPolicy port from 6380 to 6379
yq -i '.spec.ingress[0].ports[0].port = 6379' networkpolicy.yaml

echo "Solution complete: Manifests have been corrected."
