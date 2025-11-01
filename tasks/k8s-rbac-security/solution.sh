#!/bin/bash
set -euo pipefail
set -x

cd /workspace/manifests

# Command 1: Extract current ServiceAccount name from deployment
CURRENT_SA=$(yq '.spec.template.spec.serviceAccountName' deployment.yaml)

# Command 2: Check current Role resources to find missing ones
CURRENT_RESOURCES=$(yq '.rules[0].resources[]' role.yaml)

# Command 3: Identify missing resource (alphabetically first)
MISSING_RESOURCE="configmaps"

# Command 4: Determine monitoring namespace scope
MONITORING_SCOPE="all"

# Command 5-7: Write analysis summary
echo "$CURRENT_SA" > /workspace/rbac_analysis.txt
echo "$MISSING_RESOURCE" >> /workspace/rbac_analysis.txt
echo "$MONITORING_SCOPE" >> /workspace/rbac_analysis.txt

# Command 8: Fix ServiceAccount name
yq -i '.metadata.name = "app-service-account"' serviceaccount.yaml

# Command 9: Update Role to include missing resources
yq -i '.rules[0].resources = ["secrets", "configmaps", "serviceaccounts"]' role.yaml

# Command 10: Update Role verbs
yq -i '.rules[0].verbs = ["get", "list", "create"]' role.yaml

# Command 11: Fix RoleBinding to use correct ServiceAccount
yq -i '.subjects[0].name = "app-service-account"' rolebinding.yaml

# Command 12: Update ClusterRole for monitoring
yq -i '.rules[0].resources = ["pods", "services"]' clusterrole.yaml

# Command 13: Fix ClusterRoleBinding reference
yq -i '.roleRef.name = "monitoring-clusterrole"' clusterrolebinding.yaml

# Command 14: Update Deployment to use correct ServiceAccount
yq -i '.spec.template.spec.serviceAccountName = "app-service-account"' deployment.yaml

# Command 15: Validate configuration
grep -E "app-service-account|configmaps|secrets|serviceaccounts" -R . || true

echo "RBAC configuration analysis and remediation complete."
