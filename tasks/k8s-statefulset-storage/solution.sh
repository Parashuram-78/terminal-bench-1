#!/bin/bash
set -euo pipefail

# ========== STEP 1: ANALYZE CLUSTER METRICS ==========

# Read cluster metrics file
METRICS_FILE="/app/cluster-metrics.json"

# Extract recommended replicas
RECOMMENDED_REPLICAS=$(jq -r '.recommended_replicas' "$METRICS_FILE")
echo "$RECOMMENDED_REPLICAS" > /app/calculated-replicas.txt

# Calculate total cluster memory (sum of all node memory in bytes)
TOTAL_MEMORY_BYTES=$(jq '[.nodes[].capacity.memory] | add' "$METRICS_FILE")

# Calculate total cluster CPU (sum of all node CPU in millicores)
TOTAL_CPU_MILLICORES=$(jq '[.nodes[].capacity.cpu] | add' "$METRICS_FILE")

# Convert total memory to GiB for reporting
TOTAL_MEMORY_GIB=$(echo "scale=2; $TOTAL_MEMORY_BYTES / 1024 / 1024 / 1024" | bc)

# Calculate per-pod memory request: total_memory / (replicas * 10), convert to Mi
MEMORY_REQUEST_MI=$(echo "scale=0; ($TOTAL_MEMORY_BYTES / ($RECOMMENDED_REPLICAS * 10)) / 1024 / 1024" | bc)
echo "${MEMORY_REQUEST_MI}Mi" > /app/calculated-memory-request.txt

# Calculate per-pod memory limit: memory_request * 2
MEMORY_LIMIT_MI=$(echo "scale=0; $MEMORY_REQUEST_MI * 2" | bc)
# Convert to Gi if >= 1024Mi
if [ "$MEMORY_LIMIT_MI" -ge 1024 ]; then
    MEMORY_LIMIT_GI=$(echo "scale=0; $MEMORY_LIMIT_MI / 1024" | bc)
    echo "${MEMORY_LIMIT_GI}Gi" > /app/calculated-memory-limit.txt
else
    echo "${MEMORY_LIMIT_MI}Mi" > /app/calculated-memory-limit.txt
fi

# CPU request is fixed at 250m
CPU_REQUEST="250m"

# Calculate total resource requests after fix
TOTAL_MEMORY_REQUEST=$(echo "$MEMORY_REQUEST_MI * $RECOMMENDED_REPLICAS" | bc)
TOTAL_CPU_REQUEST=$(echo "250 * $RECOMMENDED_REPLICAS" | bc)

# ========== STEP 2: CREATE VALIDATION REPORT ==========

# Get current replicas from statefulset.yaml
CURRENT_REPLICAS=$(yq eval '.spec.replicas' manifests/statefulset.yaml)

# Create validation report
cat > /app/validation-report.txt << EOF
$CURRENT_REPLICAS
$RECOMMENDED_REPLICAS
$TOTAL_MEMORY_GIB
memory: ${TOTAL_MEMORY_REQUEST}Mi cpu: ${TOTAL_CPU_REQUEST}m
EOF

# ========== STEP 3: FIX MANIFESTS ==========

# Read calculated values
CALC_REPLICAS=$(cat /app/calculated-replicas.txt)
CALC_MEM_REQUEST=$(cat /app/calculated-memory-request.txt)
CALC_MEM_LIMIT=$(cat /app/calculated-memory-limit.txt)

# Fix StatefulSet metadata and basic config
yq eval '.metadata.name = "database"' -i manifests/statefulset.yaml
yq eval '.metadata.namespace = "storage-ns"' -i manifests/statefulset.yaml
yq eval 'del(.metadata.labels.version)' -i manifests/statefulset.yaml
yq eval ".spec.replicas = $CALC_REPLICAS" -i manifests/statefulset.yaml
yq eval '.spec.serviceName = "database-headless"' -i manifests/statefulset.yaml
yq eval '.spec.podManagementPolicy = "Parallel"' -i manifests/statefulset.yaml
yq eval '.spec.minReadySeconds = 10' -i manifests/statefulset.yaml
yq eval '.spec.revisionHistoryLimit = 5' -i manifests/statefulset.yaml

# Fix selector - should ONLY have app label, NOT tier or environment
yq eval '.spec.selector.matchLabels = {"app": "database"}' -i manifests/statefulset.yaml

# Fix StatefulSet updateStrategy
yq eval '.spec.updateStrategy.type = "RollingUpdate"' -i manifests/statefulset.yaml
yq eval '.spec.updateStrategy.rollingUpdate.partition = 0' -i manifests/statefulset.yaml

# Fix StatefulSet pod labels - remove environment and version, ensure only app and tier
yq eval 'del(.spec.template.metadata.labels.environment)' -i manifests/statefulset.yaml
yq eval 'del(.spec.template.metadata.labels.version)' -i manifests/statefulset.yaml
yq eval '.spec.template.metadata.labels = {"app": "database", "tier": "database"}' -i manifests/statefulset.yaml

# Fix StatefulSet pod annotations - remove port, ensure only scrape
yq eval '.spec.template.metadata.annotations = {"prometheus.io/scrape": "true"}' -i manifests/statefulset.yaml

# Remove extra fields
yq eval 'del(.spec.template.spec.serviceAccountName)' -i manifests/statefulset.yaml

# Fix StatefulSet container image
yq eval '.spec.template.spec.containers[0].image = "postgres:15-alpine"' -i manifests/statefulset.yaml
yq eval 'del(.spec.template.spec.containers[0].imagePullPolicy)' -i manifests/statefulset.yaml

# Fix container ports with protocol
yq eval '.spec.template.spec.containers[0].ports = [{"containerPort": 5432, "name": "postgresql", "protocol": "TCP"}]' -i manifests/statefulset.yaml

# Fix StatefulSet resource limits using calculated values
yq eval ".spec.template.spec.containers[0].resources.requests.memory = \"$CALC_MEM_REQUEST\"" -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].resources.requests.cpu = "250m"' -i manifests/statefulset.yaml
yq eval ".spec.template.spec.containers[0].resources.limits.memory = \"$CALC_MEM_LIMIT\"" -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].resources.limits.cpu = "500m"' -i manifests/statefulset.yaml

# Fix StatefulSet volume mounts - remove extra mount, fix data mount
yq eval '.spec.template.spec.containers[0].volumeMounts = [{"name": "data", "mountPath": "/var/lib/postgresql/data", "subPath": "pgdata"}]' -i manifests/statefulset.yaml

# Remove old env vars and set only ConfigMap environment variables (including max_wal_size)
yq eval '.spec.template.spec.containers[0].env = [
  {"name": "POSTGRES_MAX_CONNECTIONS", "valueFrom": {"configMapKeyRef": {"name": "db-config", "key": "max_connections"}}},
  {"name": "POSTGRES_SHARED_BUFFERS", "valueFrom": {"configMapKeyRef": {"name": "db-config", "key": "shared_buffers"}}},
  {"name": "POSTGRES_WAL_LEVEL", "valueFrom": {"configMapKeyRef": {"name": "db-config", "key": "wal_level"}}},
  {"name": "POSTGRES_MAX_WAL_SIZE", "valueFrom": {"configMapKeyRef": {"name": "db-config", "key": "max_wal_size"}}}
]' -i manifests/statefulset.yaml

# Add pod security context with fsGroupChangePolicy
yq eval '.spec.template.spec.securityContext.fsGroup = 999' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.securityContext.runAsNonRoot = true' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.securityContext.fsGroupChangePolicy = "OnRootMismatch"' -i manifests/statefulset.yaml

# Add container security context with runAsGroup and readOnlyRootFilesystem
yq eval '.spec.template.spec.containers[0].securityContext.allowPrivilegeEscalation = false' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].securityContext.runAsUser = 999' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].securityContext.runAsGroup = 999' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].securityContext.readOnlyRootFilesystem = false' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].securityContext.capabilities.drop = ["ALL"]' -i manifests/statefulset.yaml

# Add readiness probe with all parameters
yq eval '.spec.template.spec.containers[0].readinessProbe.tcpSocket.port = 5432' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].readinessProbe.initialDelaySeconds = 10' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].readinessProbe.periodSeconds = 5' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].readinessProbe.timeoutSeconds = 3' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].readinessProbe.failureThreshold = 3' -i manifests/statefulset.yaml

# Add liveness probe with all parameters
yq eval '.spec.template.spec.containers[0].livenessProbe.exec.command = ["pg_isready", "-U", "postgres"]' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].livenessProbe.initialDelaySeconds = 30' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].livenessProbe.periodSeconds = 10' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].livenessProbe.timeoutSeconds = 5' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].livenessProbe.failureThreshold = 3' -i manifests/statefulset.yaml

# Add startup probe with all parameters
yq eval '.spec.template.spec.containers[0].startupProbe.tcpSocket.port = 5432' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].startupProbe.initialDelaySeconds = 5' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].startupProbe.periodSeconds = 10' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].startupProbe.timeoutSeconds = 3' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.containers[0].startupProbe.failureThreshold = 30' -i manifests/statefulset.yaml

# Add termination grace period, dnsPolicy, and restartPolicy
yq eval '.spec.template.spec.terminationGracePeriodSeconds = 60' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.dnsPolicy = "ClusterFirst"' -i manifests/statefulset.yaml
yq eval '.spec.template.spec.restartPolicy = "Always"' -i manifests/statefulset.yaml

# Remove extra initContainers and fix the first one
yq eval '.spec.template.spec.initContainers = [{
  "name": "init-permissions",
  "image": "busybox:1.36",
  "command": ["sh", "-c", "chown -R 999:999 /var/lib/postgresql/data && chmod 700 /var/lib/postgresql/data"],
  "volumeMounts": [{"name": "data", "mountPath": "/var/lib/postgresql/data"}]
}]' -i manifests/statefulset.yaml

# Add pod anti-affinity
yq eval '.spec.template.spec.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution = [{
  "weight": 100,
  "podAffinityTerm": {
    "labelSelector": {
      "matchLabels": {
        "app": "database"
      }
    },
    "topologyKey": "kubernetes.io/hostname"
  }
}]' -i manifests/statefulset.yaml

# Fix volumeClaimTemplates - remove backup VCT, fix data VCT
yq eval '.spec.volumeClaimTemplates = [{
  "metadata": {"name": "data"},
  "spec": {
    "accessModes": ["ReadWriteOnce"],
    "storageClassName": "fast-ssd",
    "resources": {"requests": {"storage": "5Gi"}}
  }
}]' -i manifests/statefulset.yaml

# Fix Headless Service with sessionAffinity
yq eval '.metadata.name = "database-headless"' -i manifests/headless-service.yaml
yq eval '.metadata.namespace = "storage-ns"' -i manifests/headless-service.yaml
yq eval '.metadata.annotations."service.alpha.kubernetes.io/tolerate-unready-endpoints" = "true"' -i manifests/headless-service.yaml
yq eval '.spec.clusterIP = "None"' -i manifests/headless-service.yaml
yq eval '.spec.selector.app = "database"' -i manifests/headless-service.yaml
yq eval '.spec.publishNotReadyAddresses = true' -i manifests/headless-service.yaml
yq eval '.spec.sessionAffinity = "ClientIP"' -i manifests/headless-service.yaml
yq eval '.spec.sessionAffinityConfig.clientIP.timeoutSeconds = 10800' -i manifests/headless-service.yaml
yq eval '.spec.ports[0].port = 5432' -i manifests/headless-service.yaml
yq eval '.spec.ports[0].name = "postgresql"' -i manifests/headless-service.yaml
yq eval 'del(.spec.ports[0].targetPort)' -i manifests/headless-service.yaml

# Fix StorageClass with is-default-class annotation
yq eval '.metadata.name = "fast-ssd"' -i manifests/storageclass.yaml
yq eval '.metadata.annotations."storageclass.kubernetes.io/is-default-class" = "false"' -i manifests/storageclass.yaml
yq eval '.provisioner = "kubernetes.io/no-provisioner"' -i manifests/storageclass.yaml
yq eval '.volumeBindingMode = "WaitForFirstConsumer"' -i manifests/storageclass.yaml
yq eval '.reclaimPolicy = "Retain"' -i manifests/storageclass.yaml
yq eval '.allowVolumeExpansion = false' -i manifests/storageclass.yaml
yq eval 'del(.parameters)' -i manifests/storageclass.yaml

# Fix ConfigMap with max_wal_size
yq eval '.metadata.name = "db-config"' -i manifests/configmap.yaml
yq eval '.metadata.namespace = "storage-ns"' -i manifests/configmap.yaml
yq eval '.data.max_connections = "200"' -i manifests/configmap.yaml
yq eval '.data.shared_buffers = "256MB"' -i manifests/configmap.yaml
yq eval '.data.wal_level = "replica"' -i manifests/configmap.yaml
yq eval '.data.max_wal_size = "2GB"' -i manifests/configmap.yaml
yq eval 'del(.data.connections)' -i manifests/configmap.yaml
yq eval 'del(.data.buffer_size)' -i manifests/configmap.yaml
yq eval 'del(.data.log_level)' -i manifests/configmap.yaml

# Verify changes
echo "Manifest fixes completed successfully"
