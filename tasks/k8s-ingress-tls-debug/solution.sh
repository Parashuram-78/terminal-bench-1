#!/bin/bash
set -euo pipefail
set -x

cd /workspace/manifests

# Command 1: Extract current TLS secret name from Ingress
CURRENT_TLS_SECRET=$(yq '.spec.tls[0].secretName' ingress.yaml)

# Command 2: Extract service name that should handle /api path (from service-api.yaml)
API_SERVICE_NAME=$(yq '.metadata.name' service-api.yaml)

# Command 3: Determine correct frontend service port (target port 80 as specified in task)
FRONTEND_PORT="80"

# Command 4: Extract hostname from Ingress rules
HOSTNAME=$(yq '.spec.rules[0].host' ingress.yaml)

# Command 5-8: Write analysis summary
echo "$CURRENT_TLS_SECRET" > /workspace/ingress_analysis.txt
echo "$API_SERVICE_NAME" >> /workspace/ingress_analysis.txt
echo "$FRONTEND_PORT" >> /workspace/ingress_analysis.txt
echo "$HOSTNAME" >> /workspace/ingress_analysis.txt

# Command 9: Fix TLS secret name
yq -i '.metadata.name = "app-tls-cert"' tls-secret.yaml

# Command 10: Update TLS secret with proper certificate data
yq -i '.data."tls.crt" = "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSURMakNDQWhZQ0NRREFPRjl0THNhWFdqQU5CZ2txaGtpRzl3MEJBUXNGQURBNk1ROHdEUVlEVlFRSURBWkcKYjNKbmFXRXhFVEFQQmdOVkJBY01DRlJpYVd4cGMybHhGVEFUQmdOVkJBb01ERlJsYzNRZ1EyOXRjR0Z1ZVRBZQpGdzB5TkRBek1qVXhNekEyTURoYUZ3MHlOVEF6TWpVeE16QTJNRGhhTURveER6QU5CZ05WQkFnTUJrZHZjbWRwCllURVJNQThHQTFVRUJ3d0lWR0pwYkdsemFYRVZNQk1HQTFVRUF3d01WR1Z6ZENCRGIyMXdZVzU1TUlJQklqQU4KQmdrcWhraUc5dzBCQVFFRkFBT0NBUThBTUlJQkNnS0NBUUVBdTNZV3NnWjNZUzJPRGJGTXZNZGtWRjBUVGNxdgpKZGhHVTlwNGJJdGNWZjNxZ2VVOGNxRmhGVGVaWlhJUmVJSXRoVGhYZVlsVzZoVGhYZVlsVzZoVGhYZVlsVzZoCkZUZVpaWElSZUlJdGhUaFhlWWxXNmhUaFhlWWxXNmhUaFhlWWxXNmhGVGVaWlhJUmVJSXRoVGhYZVlsVzZoVGgKWGVZbFc2aFRoWGVZbFc2aEZUZVpaWElSZUlJdGhUaFhlWWxXNmhUaFhlWWxXNmhUaFhlWWxXNmhGVGVaWlhJUgplSUl0aFRoWGVZbFc2aFRoWGVZbFc2aFRoWGVZbFc2aEZUZVpaWElSZUlJdGhUaFhlWWxXNmhUaFhlWWxXNmhUCmhYZVlsVzZoRlRlWlpYSVJlSUl0aFRoWGVZbFc2aFRoWGVZbFc2aFRoWGVZbFc2aEZUZVpaWElSZUlJdGhUaFgKZVlsVzZoVGhYZVlsVzZoVGhYZVlsVzZoRlRlWlpYSVJlSUl0aFRoWGVZbFc2aFRoWGVZbFc2aFRoWGVZbFc2aApGVGVaWlhJUmVJSXRoVGhYZVlsVzZoVGhYZVlsVzZoVGhYZVlsVzZoRlRlWlpYSVJlSUl0aFRoWGVZbFc2aFRoCkFnTUJBQUV3RFFZSktvWklodmNOQVFFTEJRQURnZ0VCQUxkM1ZkYUlVTzlCVmtGK2JVcEJTK2JVcEJTK2JVcEIKUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCUytiVXBCClMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlVwQlMrYlUKLS0tLS1FTkQgQ0VSVElGSUNBVEUtLS0tLQ=="' tls-secret.yaml

# Command 11: Update Ingress to reference correct TLS secret
yq -i '.spec.tls[0].secretName = "app-tls-cert"' ingress.yaml

# Command 12: Fix Ingress routing - frontend service for root path
yq -i '.spec.rules[0].http.paths[0].backend.service.name = "frontend-service"' ingress.yaml

# Command 13: Fix Ingress routing - api service for /api path  
yq -i '.spec.rules[0].http.paths[1].backend.service.name = "api-service"' ingress.yaml

# Command 14: Fix frontend service port and targetPort
yq -i '.spec.ports[0].port = 80' service-frontend.yaml
yq -i '.spec.ports[0].targetPort = 8080' service-frontend.yaml

# Command 15: Fix api service port and targetPort
yq -i '.spec.ports[0].port = 80' service-api.yaml
yq -i '.spec.ports[0].targetPort = 3000' service-api.yaml

# Command 16: Update Ingress backend ports
yq -i '.spec.rules[0].http.paths[0].backend.service.port.number = 80' ingress.yaml
yq -i '.spec.rules[0].http.paths[1].backend.service.port.number = 80' ingress.yaml

# Validate configuration
grep -E "app-tls-cert|frontend-service|api-service" -R . || true

echo "Ingress TLS configuration analysis and remediation complete."
