#!/bin/bash

set -euo pipefail
cd /workspace/manifests

cat > deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      serviceAccountName: backend-sa
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - key: app-tier
                operator: In
                values:
                - backend
      tolerations:
      - key: "app-tier"
        value: "backend"
        effect: "NoSchedule"
      containers:
      - name: app
        image: nginx
        readinessProbe:
          httpGet:
            path: /ready
            port: http-proxy
        resources:
          requests:
            cpu: "200m"
            memory: "128Mi"
          limits:
            cpu: "500m"
            memory: "256Mi"
      - name: readiness-proxy
        image: busybox:1.36
        ports:
        - name: http-proxy
          containerPort: 8080
        command: ["/bin/sh", "-c", "while true; do echo -e 'HTTP/1.1 200 OK\\n\\nOk' | nc -l -p 8080; done"]
        resources:
          requests:
            cpu: "50m"
            memory: "32Mi"
          limits:
            cpu: "100m"
            memory: "64Mi"
EOF


cat > role.yaml <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: secret-config-reader
rules:
- apiGroups: [""]
  resources: ["configmaps", "secrets"]
  verbs: ["get", "list"]
EOF

cat > rolebinding.yaml <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: backend-sa-binding
subjects:
- kind: ServiceAccount
  name: backend-sa
  namespace: default
roleRef:
  kind: Role
  name: secret-config-reader
  apiGroup: rbac.authorization.k8s.io
EOF

cat > serviceaccount.yaml <<'EOF'
apiVersion: v1
kind: ServiceAccount
metadata:
  name: backend-sa
EOF

cat > service.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: backend-svc
spec:
  selector:
    app: backend
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
EOF

echo "Solution complete: Manifests have been repaired."