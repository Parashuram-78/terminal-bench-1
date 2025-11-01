#!/bin/bash
set -euo pipefail
set -x

# Command 1: Calculate total storage requested from all PVCs
TOTAL_STORAGE=$(jq '[.items[].spec.resources.requests.storage | rtrimstr("Gi") | tonumber] | add' logs/pvc-status.json)

# Command 2: Count number of pending PVCs
PENDING_COUNT=$(jq '[.items[] | select(.status.phase == "Pending")] | length' logs/pvc-status.json)

# Command 3: Extract recommended storage quota for data-processing namespace
RECOMMENDED_QUOTA=$(grep '^data-processing:' config/recommended-quotas.txt | awk '{print $2}')

# Command 4: Extract current storage quota from ResourceQuota config
CURRENT_QUOTA=$(yq '.spec.hard."requests.storage"' config/resource-quota-data-processing.yaml)

# Command 5: Validate extracted values
if [ -z "$TOTAL_STORAGE" ]; then
    echo "Error: Failed to calculate TOTAL_STORAGE" >&2
    exit 1
fi

# Command 6: Validate pending count
if [ -z "$PENDING_COUNT" ]; then
    echo "Error: Failed to count PENDING_COUNT" >&2
    exit 1
fi

# Command 7: Validate recommended quota
if [ -z "$RECOMMENDED_QUOTA" ] || [ "$RECOMMENDED_QUOTA" == "null" ]; then
    echo "Error: Failed to extract RECOMMENDED_QUOTA" >&2
    exit 1
fi

# Command 8: Validate current quota
if [ -z "$CURRENT_QUOTA" ] || [ "$CURRENT_QUOTA" == "null" ]; then
    echo "Error: Failed to extract CURRENT_QUOTA" >&2
    exit 1
fi

# Command 9-12: Write analysis summary
echo "$TOTAL_STORAGE" > quota_analysis.txt
echo "$PENDING_COUNT" >> quota_analysis.txt
echo "$RECOMMENDED_QUOTA" >> quota_analysis.txt
echo "$CURRENT_QUOTA" >> quota_analysis.txt

# Command 13: Remediate ResourceQuota configuration
yq -i ".spec.hard.\"requests.storage\" = \"$RECOMMENDED_QUOTA\"" config/resource-quota-data-processing.yaml

# Command 14: Verify the remediation was applied correctly
UPDATED_QUOTA=$(yq '.spec.hard."requests.storage"' config/resource-quota-data-processing.yaml)

# Command 15: Confirm the update matches recommendation
if [ "$UPDATED_QUOTA" != "$RECOMMENDED_QUOTA" ]; then
    echo "Error: Remediation verification failed. Expected '$RECOMMENDED_QUOTA', got '$UPDATED_QUOTA'" >&2
    exit 1
fi

set +x
echo "Storage quota analysis and remediation complete."

