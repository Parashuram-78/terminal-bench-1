#!/bin/bash
set -euo pipefail
set -x

# Command 1: Extract ServiceAccount name from StatefulSet describe
CURRENT_SA=$(grep 'Service Account:' logs/statefulset-describe.txt | awk '{print $3}')

# Command 2: Extract StorageClass name from PVC describe  
STORAGE_CLASS=$(grep '^StorageClass:' logs/pvc-describe.txt | awk '{print $2}')

# Command 3: Extract missing RBAC resource from ServiceAccount logs
MISSING_RESOURCE=$(grep 'cannot get resource' logs/serviceaccount-describe.txt | sed -n 's/.*cannot get resource "\([^"]*\)".*/\1/p' | head -n 1)

# Command 4: Extract current (broken) provisioner name from StorageClass YAML
CURRENT_PROVISIONER=$(yq '.provisioner' manifests/storageclass.yaml)

# Command 5: Determine correct provisioner from PVC logs (look for EBS references)
CORRECT_PROVISIONER=$(grep -o 'ebs\.csi\.aws\.com' logs/pvc-describe.txt | head -n 1 | sed 's/ebs\.csi\.aws\.com/kubernetes.io\/aws-ebs/')

# Command 6: Validate extracted values
if [ -z "$CURRENT_SA" ] || [ "$CURRENT_SA" == "null" ]; then
    echo "Error: Failed to extract CURRENT_SA" >&2
    exit 1
fi

if [ -z "$MISSING_RESOURCE" ]; then
    echo "Error: Failed to extract MISSING_RESOURCE" >&2
    exit 1
fi

if [ -z "$CORRECT_PROVISIONER" ]; then
    echo "Error: Failed to extract CORRECT_PROVISIONER" >&2
    exit 1
fi

# Command 7: Write Line 1 - current ServiceAccount name
echo "$CURRENT_SA" > analysis_report.txt

# Command 8: Write Line 2 - problematic StorageClass name
echo "$STORAGE_CLASS" >> analysis_report.txt

# Command 9: Write Line 3 - missing RBAC resource  
echo "$MISSING_RESOURCE" >> analysis_report.txt

# Command 10: Write Line 4 - correct provisioner name (extracted from logs)
echo "$CORRECT_PROVISIONER" >> analysis_report.txt

# Command 11: Add missing RBAC permission to ClusterRole
yq -i ".rules[0].resources += [\"$MISSING_RESOURCE\"]" manifests/clusterrole.yaml

# Command 12: Update StorageClass provisioner to correct value
yq -i ".provisioner = \"$CORRECT_PROVISIONER\"" manifests/storageclass.yaml

# Command 13: Validate YAML files are still valid
yq eval '.' manifests/clusterrole.yaml > /dev/null

# Command 14: Validate StorageClass YAML 
yq eval '.' manifests/storageclass.yaml > /dev/null

set +x
echo "Storage and RBAC analysis and remediation complete."
