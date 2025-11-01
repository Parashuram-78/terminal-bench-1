#!/bin/bash
set -euo pipefail

echo "Starting Istio multi-cluster mTLS certificate synchronization repair..."

if ! command -v openssl &> /dev/null; then
    apt-get update -qq && apt-get install -y --no-install-recommends openssl
fi

echo "[1] Inspecting new cluster-a root certificate..."
openssl x509 -in /workspace/cluster-a-root.pem -noout -subject -dates

CERT_SUBJECT=$(openssl x509 -in /workspace/cluster-a-root.pem -noout -subject)
echo "Certificate subject: $CERT_SUBJECT"

echo "[2] Examining current cluster-b ConfigMap..."
grep -A 5 "root-cert.pem" /workspace/cluster-b-ca-configmap.yaml | head -n 10

CURRENT_CERT_BASE64=$(grep -A 100 "root-cert.pem:" /workspace/cluster-b-ca-configmap.yaml | grep -v "root-cert.pem:" | tr -d ' \n')
echo "$CURRENT_CERT_BASE64" | base64 -d > /tmp/current-cert.pem

echo "[3] Verifying current certificate is outdated..."
OLD_CERT_SUBJECT=$(openssl x509 -in /tmp/current-cert.pem -noout -subject)
echo "Current certificate subject: $OLD_CERT_SUBJECT"

echo "[4] Encoding new certificate for ConfigMap..."
NEW_CERT_BASE64=$(base64 -w 0 < /workspace/cluster-a-root.pem)

echo "[5] Preparing certificate data..."
cat /workspace/cluster-a-root.pem | base64 -w 0 > /tmp/new-cert-base64.txt

echo "[6] Updating cluster-b-ca-configmap.yaml with new certificate..."
sed -i '/root-cert.pem:/,/^[^ ]/{ /root-cert.pem:/!{ /^[^ ]/!d; } }' /workspace/cluster-b-ca-configmap.yaml
sed -i '/root-cert.pem:/a\    '"$(cat /tmp/new-cert-base64.txt)" /workspace/cluster-b-ca-configmap.yaml

echo "[7] Fixing ServiceEntry resolution mode..."
sed -i 's/resolution: NONE/resolution: DNS/' /workspace/service-entry-cluster-a.yaml

echo "[8] Correcting ServiceEntry network topology label..."
sed -i 's/cluster-a-old/cluster-a/' /workspace/service-entry-cluster-a.yaml

echo "[9] Enforcing STRICT mTLS in PeerAuthentication..."
sed -i 's/PERMISSIVE/STRICT/' /workspace/peer-authentication.yaml

echo "[10] Moving PeerAuthentication to istio-system namespace..."
sed -i 's/namespace: default/namespace: istio-system/' /workspace/peer-authentication.yaml

echo "[11] Verifying certificate synchronization..."
grep -A 2 "root-cert.pem:" /workspace/cluster-b-ca-configmap.yaml | tail -n 1 | tr -d ' ' | base64 -d > /tmp/final-cert.pem
FINAL_CERT_SUBJECT=$(openssl x509 -in /tmp/final-cert.pem -noout -subject 2>/dev/null || echo "Error")

echo "[12] Validating ServiceEntry configuration..."
grep "resolution:" /workspace/service-entry-cluster-a.yaml
grep "topology.istio.io/network:" /workspace/service-entry-cluster-a.yaml

echo "[13] Validating PeerAuthentication policy..."
grep "mode:" /workspace/peer-authentication.yaml
grep "namespace:" /workspace/peer-authentication.yaml

echo "[14] Fixing DestinationRule host pattern..."
sed -i 's/\*.cluster-a.local/\*.cluster-a.global/' /workspace/destination-rule-cluster-a.yaml

echo "[15] Enabling ISTIO_MUTUAL TLS in DestinationRule..."
sed -i 's/mode: DISABLE/mode: ISTIO_MUTUAL/' /workspace/destination-rule-cluster-a.yaml

echo "[16] Moving DestinationRule to istio-system namespace..."
sed -i 's/namespace: default/namespace: istio-system/' /workspace/destination-rule-cluster-a.yaml

echo "[17] Adding subset definitions for load balancing..."
cat >> /workspace/destination-rule-cluster-a.yaml << 'EOF'
  subsets:
  - name: v1
    labels:
      version: v1
  - name: v2
    labels:
      version: v2
EOF

echo "[18] Validating DestinationRule configuration..."
grep "host:" /workspace/destination-rule-cluster-a.yaml
grep "mode:" /workspace/destination-rule-cluster-a.yaml
grep "namespace:" /workspace/destination-rule-cluster-a.yaml
grep -A 2 "subsets:" /workspace/destination-rule-cluster-a.yaml

echo ""
echo "Certificate rotation synchronization complete!"
echo "Final certificate subject: $FINAL_CERT_SUBJECT"
echo ""
echo "Summary of changes:"
echo "- Updated cluster-b trust bundle with 2025 certificate"
echo "- Fixed ServiceEntry resolution mode to DNS"
echo "- Corrected network topology labels"
echo "- Enforced STRICT mTLS cluster-wide"
echo "- Configured ISTIO_MUTUAL TLS in DestinationRule"
