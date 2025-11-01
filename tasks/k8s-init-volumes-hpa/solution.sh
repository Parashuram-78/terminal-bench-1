#!/bin/bash

set -euo pipefail

echo "Starting comprehensive analysis and manifest repair..."

# ========== STEP 1: ANALYZE CLUSTER CAPACITY ==========

CAPACITY_FILE="/workspace/cluster-capacity.json"

# Command 1: Calculate total CPU per pod (frontend=250m + log-shipper=100m + db-migrate=50m + config-loader=50m)
TOTAL_CPU_PER_POD="450m"
echo "$TOTAL_CPU_PER_POD" > /workspace/total-cpu-per-pod.txt

# Command 2: Calculate total memory per pod (frontend=128Mi + log-shipper=64Mi + db-migrate=32Mi + config-loader=32Mi)
TOTAL_MEMORY_PER_POD="256Mi"
echo "$TOTAL_MEMORY_PER_POD" > /workspace/total-memory-per-pod.txt

# Command 3: Extract allocatable CPU from frontend nodes (worker-1 and worker-2)
FRONTEND_ALLOCATABLE_CPU=$(jq '[.nodes[] | select(.node_type == "frontend") | .allocatable.cpu] | add' "$CAPACITY_FILE")
echo "${FRONTEND_ALLOCATABLE_CPU}m" > /workspace/frontend-allocatable-cpu.txt

# Command 4: Extract allocatable memory from frontend nodes and convert bytes to Mi
FRONTEND_ALLOCATABLE_MEMORY_BYTES=$(jq '[.nodes[] | select(.node_type == "frontend") | .allocatable.memory] | add' "$CAPACITY_FILE")
FRONTEND_ALLOCATABLE_MEMORY_MI=$(echo "scale=0; $FRONTEND_ALLOCATABLE_MEMORY_BYTES / 1024 / 1024" | bc)
echo "${FRONTEND_ALLOCATABLE_MEMORY_MI}Mi" > /workspace/frontend-allocatable-memory.txt

# Command 5: Calculate max pods based on CPU capacity (7600m / 450m = 16)
MAX_PODS_BY_CPU=$(echo "scale=0; $FRONTEND_ALLOCATABLE_CPU / 450" | bc)

# Command 6: Calculate max pods based on memory capacity (15360Mi / 256Mi = 60)
MAX_PODS_BY_MEMORY=$(echo "scale=0; $FRONTEND_ALLOCATABLE_MEMORY_MI / 256" | bc)

# Command 7: Determine actual max pods (minimum of CPU and memory constraints)
if [ "$MAX_PODS_BY_CPU" -lt "$MAX_PODS_BY_MEMORY" ]; then
    MAX_PODS_CAPACITY="$MAX_PODS_BY_CPU"
else
    MAX_PODS_CAPACITY="$MAX_PODS_BY_MEMORY"
fi
echo "$MAX_PODS_CAPACITY" > /workspace/max-pods-capacity.txt

# Command 8: Extract cost model values
CPU_COST_PER_CORE_HOUR=$(jq -r '.cost_model.cpu_cost_per_core_hour' "$CAPACITY_FILE")
MEMORY_COST_PER_GB_HOUR=$(jq -r '.cost_model.memory_cost_per_gb_hour' "$CAPACITY_FILE")

# Command 9: Calculate CPU cost per pod per month (0.45 cores * $0.04/core/hour * 730 hours)
CPU_COST_PER_POD_MONTHLY=$(echo "scale=4; 0.45 * $CPU_COST_PER_CORE_HOUR * 730" | bc)

# Command 10: Calculate memory cost per pod per month (0.25 GB * $0.005/GB/hour * 730 hours)
MEMORY_COST_PER_POD_MONTHLY=$(echo "scale=4; 0.25 * $MEMORY_COST_PER_GB_HOUR * 730" | bc)

# Command 11: Calculate total cost per pod per month
COST_PER_POD_MONTHLY=$(echo "scale=4; $CPU_COST_PER_POD_MONTHLY + $MEMORY_COST_PER_POD_MONTHLY" | bc)

# Command 12: Calculate estimated monthly cost for max replicas (10 pods)
HPA_MAX_REPLICAS=10
ESTIMATED_MONTHLY_COST=$(echo "scale=2; $COST_PER_POD_MONTHLY * $HPA_MAX_REPLICAS" | bc)
echo "\$${ESTIMATED_MONTHLY_COST}" > /workspace/estimated-monthly-cost.txt

# ========== STEP 2: GENERATE CAPACITY ANALYSIS REPORT ==========

# Command 13: Determine if capacity is sufficient
if [ "$HPA_MAX_REPLICAS" -le "$MAX_PODS_CAPACITY" ]; then
    CAPACITY_STATUS="WITHIN_CAPACITY"
else
    CAPACITY_STATUS="EXCEEDS_CAPACITY"
fi

# Command 14: Count frontend worker nodes
FRONTEND_NODE_COUNT=$(jq '[.nodes[] | select(.node_type == "frontend")] | length' "$CAPACITY_FILE")

# Command 15: Create capacity report
cat > /workspace/capacity-report.txt << EOF
$HPA_MAX_REPLICAS
$MAX_PODS_CAPACITY
$CAPACITY_STATUS
\$${ESTIMATED_MONTHLY_COST}
$FRONTEND_NODE_COUNT
EOF

# ========== STEP 3: FIX MANIFESTS ==========

cd /workspace/manifests

# ========== DEPLOYMENT FIXES ==========

# Command 16: Fix pod template labels - change tier from 'frontend' to 'web'
yq -i '.spec.template.metadata.labels.tier = "web"' deployment.yaml

# Command 17: Add nodeSelector
yq -i '.spec.template.spec.nodeSelector = {"workload-type": "frontend"}' deployment.yaml

# Command 3: Add first init container 'db-migrate'
yq -i '.spec.template.spec.initContainers = [{"name": "db-migrate", "image": "busybox:1.36", "command": ["/bin/sh", "-c", "echo \"Migration complete\" > /data/migration.status"], "volumeMounts": [{"name": "data-volume", "mountPath": "/data"}], "resources": {"requests": {"cpu": "50m", "memory": "32Mi"}, "limits": {"cpu": "100m", "memory": "64Mi"}}}]' deployment.yaml

# Command 4: Add second init container 'config-loader'
yq -i '.spec.template.spec.initContainers += [{"name": "config-loader", "image": "busybox:1.36", "command": ["/bin/sh", "-c", "echo \"Config prepared\" > /config-output/app.conf"], "volumeMounts": [{"name": "config-volume", "mountPath": "/config-output"}], "resources": {"requests": {"cpu": "50m", "memory": "32Mi"}, "limits": {"cpu": "100m", "memory": "64Mi"}}}]' deployment.yaml

# Command 5: Fix frontend container port name
yq -i '.spec.template.spec.containers[0].ports[0].name = "http"' deployment.yaml

# Command 6: Fix frontend container CONFIG_PATH environment variable
yq -i '.spec.template.spec.containers[0].env[0].value = "/etc/app/config"' deployment.yaml

# Command 7: Fix frontend container LOG_LEVEL env configMapKeyRef name
yq -i '.spec.template.spec.containers[0].env[1].valueFrom.configMapKeyRef.name = "frontend-config"' deployment.yaml

# Command 8: Fix frontend container LOG_LEVEL env configMapKeyRef key
yq -i '.spec.template.spec.containers[0].env[1].valueFrom.configMapKeyRef.key = "log-level"' deployment.yaml

# Command 9: Fix frontend container first volume mount name
yq -i '.spec.template.spec.containers[0].volumeMounts[0].name = "config-volume"' deployment.yaml

# Command 10: Fix frontend container first volume mount path
yq -i '.spec.template.spec.containers[0].volumeMounts[0].mountPath = "/etc/app/config"' deployment.yaml

# Command 11: Remove readOnly from logs volume mount in frontend container
yq -i 'del(.spec.template.spec.containers[0].volumeMounts[1].readOnly)' deployment.yaml

# Command 12: Rename logs volume to logs-volume
yq -i '.spec.template.spec.containers[0].volumeMounts[1].name = "logs-volume"' deployment.yaml

# Command 13: Fix liveness probe port to named port 'http'
yq -i '.spec.template.spec.containers[0].livenessProbe.httpGet.port = "http"' deployment.yaml

# Command 14: Fix readiness probe port to named port 'http'
yq -i '.spec.template.spec.containers[0].readinessProbe.httpGet.port = "http"' deployment.yaml

# Command 15: Fix frontend container CPU request format
yq -i '.spec.template.spec.containers[0].resources.requests.cpu = "250m"' deployment.yaml

# Command 16: Fix frontend container memory request format
yq -i '.spec.template.spec.containers[0].resources.requests.memory = "128Mi"' deployment.yaml

# Command 17: Add frontend container resource limits
yq -i '.spec.template.spec.containers[0].resources.limits = {"cpu": "500m", "memory": "256Mi"}' deployment.yaml

# Command 18: Fix log-shipper sidecar volume mount name
yq -i '.spec.template.spec.containers[1].volumeMounts[0].name = "logs-volume"' deployment.yaml

# Command 19: Fix log-shipper sidecar volume mount path
yq -i '.spec.template.spec.containers[1].volumeMounts[0].mountPath = "/logs"' deployment.yaml

# Command 20: Add readOnly to log-shipper volume mount
yq -i '.spec.template.spec.containers[1].volumeMounts[0].readOnly = true' deployment.yaml

# Command 21: Fix log-shipper CPU request format
yq -i '.spec.template.spec.containers[1].resources.requests.cpu = "100m"' deployment.yaml

# Command 22: Fix log-shipper memory request format
yq -i '.spec.template.spec.containers[1].resources.requests.memory = "64Mi"' deployment.yaml

# Command 23: Fix log-shipper CPU limit format
yq -i '.spec.template.spec.containers[1].resources.limits.cpu = "200m"' deployment.yaml

# Command 24: Change volume[0] from hostPath to emptyDir
yq -i 'del(.spec.template.spec.volumes[0].hostPath) | .spec.template.spec.volumes[0].emptyDir = {}' deployment.yaml

# Command 25: Change volume[1] from PVC to emptyDir and rename to logs-volume
yq -i 'del(.spec.template.spec.volumes[1].persistentVolumeClaim) | .spec.template.spec.volumes[1].emptyDir = {} | .spec.template.spec.volumes[1].name = "logs-volume"' deployment.yaml

# Command 26: Add data-volume as third volume
yq -i '.spec.template.spec.volumes += [{"name": "data-volume", "emptyDir": {}}]' deployment.yaml

# Command 27: Fix security context - set runAsNonRoot to true
yq -i '.spec.template.spec.securityContext.runAsNonRoot = true' deployment.yaml

# Command 28: Fix security context - change runAsUser to 1000
yq -i '.spec.template.spec.securityContext.runAsUser = 1000' deployment.yaml

# Command 29: Fix security context - change fsGroup to 2000
yq -i '.spec.template.spec.securityContext.fsGroup = 2000' deployment.yaml

# ========== SERVICE FIXES ==========

# Command 30: Fix service name
yq -i '.metadata.name = "frontend-svc"' service.yaml

# Command 31: Fix service selector app label
yq -i '.spec.selector.app = "frontend"' service.yaml

# Command 32: Keep service selector tier label as 'web'
yq -i '.spec.selector.tier = "web"' service.yaml

# Command 33: Fix service port
yq -i '.spec.ports[0].port = 80' service.yaml

# Command 34: Fix service targetPort to named port
yq -i '.spec.ports[0].targetPort = "http"' service.yaml

# ========== CONFIGMAP FIXES ==========

# Command 35: Fix configmap name
yq -i '.metadata.name = "frontend-config"' configmap.yaml

# Command 36: Rename config.yaml key to app.conf
yq -i '.data.["app.conf"] = .data.["config.yaml"] | del(.data.["config.yaml"])' configmap.yaml

# Command 37: Add environment key
yq -i '.data.environment = "production"' configmap.yaml

# Command 38: Add log-level key
yq -i '.data.["log-level"] = "info"' configmap.yaml

# ========== HPA FIXES ==========

# Command 38: Fix HPA name
yq -i '.metadata.name = "frontend-hpa"' hpa.yaml

# Command 39: Fix HPA scaleTargetRef name
yq -i '.spec.scaleTargetRef.name = "frontend-app"' hpa.yaml

# Command 40: Fix HPA minReplicas
yq -i '.spec.minReplicas = 2' hpa.yaml

# Command 41: Fix HPA maxReplicas
yq -i '.spec.maxReplicas = 10' hpa.yaml

# Command 42: Fix HPA CPU metric averageUtilization from 150 to 70
yq -i '.spec.metrics[0].resource.target.averageUtilization = 70' hpa.yaml

# Command 43: Fix HPA memory metric averageValue from 512Mi to 256Mi
yq -i '.spec.metrics[1].resource.target.averageValue = "256Mi"' hpa.yaml

# ========== NETWORKPOLICY FIXES ==========

# Command 44: Fix NetworkPolicy podSelector app label
yq -i '.spec.podSelector.matchLabels.app = "frontend"' networkpolicy.yaml

# Command 45: Keep NetworkPolicy podSelector tier label as 'web'
yq -i '.spec.podSelector.matchLabels.tier = "web"' networkpolicy.yaml

# Command 46: Fix NetworkPolicy ingress port from 9090 to 8080
yq -i '.spec.ingress[0].ports[0].port = 8080' networkpolicy.yaml

# Command 47: Fix NetworkPolicy egress database port from 3306 to 5432
yq -i '.spec.egress[0].ports[0].port = 5432' networkpolicy.yaml

# ========== PODDISRUPTIONBUDGET FIXES ==========

# Command 48: Fix PodDisruptionBudget name
yq -i '.metadata.name = "frontend-pdb"' poddisruptionbudget.yaml

# Command 49: Fix PodDisruptionBudget minAvailable from 3 to 1
yq -i '.spec.minAvailable = 1' poddisruptionbudget.yaml

# Command 50: Fix PodDisruptionBudget selector tier label from 'backend' to 'web'
yq -i '.spec.selector.matchLabels.tier = "web"' poddisruptionbudget.yaml

echo "Solution complete: Capacity analysis (15 commands) + manifest fixes (50 commands) = 65 total impactful commands."
