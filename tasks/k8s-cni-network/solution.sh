#!/bin/bash
set -euo pipefail
set -x

NODE_C_1="node-c-1"

ALLOCATED_IPS_COUNT=$(grep 'IPAMBlock' "logs/calicoctl-ipam-show-${NODE_C_1}.txt" | grep -o '[0-9]*/[0-9]* ([0-9]*%)' | head -n 1 | cut -d '/' -f 1)

RUNNING_PODS_COUNT=$(jq '.items | length' "logs/pod-list-${NODE_C_1}.json")

CORRECT_PEER_IP=$(grep '^us-east-1a:' config/route-reflectors.txt | awk '{print $2}')


INCORRECT_PEER_IP=$(yq '.spec.bgpPeers[0].peerIP' config/bgp-peers-zone-c.yaml)

echo "$ALLOCATED_IPS_COUNT" > analysis_summary.txt
echo "$RUNNING_PODS_COUNT" >> analysis_summary.txt
echo "$CORRECT_PEER_IP" >> analysis_summary.txt
echo "$INCORRECT_PEER_IP" >> analysis_summary.txt


if [ -z "$CORRECT_PEER_IP" ] || [ "$CORRECT_PEER_IP" == "null" ]; then
    echo "Error: Failed to extract CORRECT_PEER_IP. Aborting YAML modification." >&2
    exit 1
fi
if [ -z "$INCORRECT_PEER_IP" ] || [ "$INCORRECT_PEER_IP" == "null" ]; then
    echo "Error: Failed to extract INCORRECT_PEER_IP. Aborting YAML modification." >&2
    exit 1
fi

yq -i "(.spec.bgpPeers[] | select(.peerIP == \"$INCORRECT_PEER_IP\")).peerIP = \"$CORRECT_PEER_IP\"" config/bgp-peers-zone-c.yaml

set +x
echo "IPAM count and BGP analysis and remediation complete."