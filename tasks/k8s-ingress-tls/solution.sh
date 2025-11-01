#!/bin/bash
set -euo pipefail
set -x

# Command 1: Extract incorrect backend service name from Ingress resource
INCORRECT_SERVICE=$(yq '.spec.rules[0].http.paths[0].backend.service.name' config/ingress.yaml)

# Command 2: Extract correct service name from service describe output
CORRECT_SERVICE=$(grep '^Name:' logs/service-describe.txt | awk '{print $2}')

# Command 3: Extract incorrect port from ingress logs (looking for "port 80" in error messages)
INCORRECT_PORT=$(grep -o 'port [0-9]*' logs/ingress-controller.log | head -n 1 | awk '{print $2}')

# Command 4: Extract TLS certificate from secret and decode it
TLS_CERT_B64=$(yq '.data."tls.crt"' config/tls-secret.yaml)

# Command 5: Decode the base64-encoded certificate
echo "$TLS_CERT_B64" | base64 -d > /tmp/tls-cert.pem

# Command 6: Extract the CN from the certificate using openssl
TLS_CN=$(openssl x509 -in /tmp/tls-cert.pem -noout -subject | sed -n 's/.*CN = \([^,]*\).*/\1/p')

# Command 7: Validate extracted values
if [ -z "$INCORRECT_SERVICE" ] || [ "$INCORRECT_SERVICE" == "null" ]; then
    echo "Error: Failed to extract INCORRECT_SERVICE" >&2
    exit 1
fi

# Command 8: Write Line 1 - incorrect service name
echo "$INCORRECT_SERVICE" > analysis_report.txt

# Command 9: Write Line 2 - correct service name  
echo "$CORRECT_SERVICE" >> analysis_report.txt

# Command 10: Write Line 3 - incorrect port
echo "$INCORRECT_PORT" >> analysis_report.txt

# Command 11: Write Line 4 - TLS CN
echo "$TLS_CN" >> analysis_report.txt

# Command 12: Update the Ingress to use correct service name
yq -i ".spec.rules[0].http.paths[0].backend.service.name = \"$CORRECT_SERVICE\"" config/ingress.yaml

# Command 13: Update the Ingress to use correct port (8080)
yq -i '.spec.rules[0].http.paths[0].backend.service.port.number = 8080' config/ingress.yaml

# Command 14: Clean up temporary files
rm -f /tmp/tls-cert.pem

set +x
echo "Ingress analysis and remediation complete."
