#!/bin/bash

set -euo pipefail
cd /workspace/manifests

# Fix StatefulSet: Add init container, shared volume, use PVC, and correct volumeClaimTemplate name
cat > statefulset.yaml <<'EOF'
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: database-sts
spec:
  selector:
    matchLabels:
      purpose: database
  serviceName: "database-svc"
  replicas: 1
  template:
    metadata:
      labels:
        purpose: database
    spec:
      initContainers:
      - name: password-init
        image: busybox:1.36
        command: ["/bin/sh", "-c", "echo -n \"$DB_PASS\" > /password-vol/password"]
        env:
        - name: DB_PASS
          valueFrom:
            configMapKeyRef:
              name: db-config
              key: DB_PASS
        volumeMounts:
        - name: password-vol
          mountPath: /password-vol
      containers:
      - name: database
        image: postgres:13
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_PASSWORD_FILE
          value: /password-vol/password
        volumeMounts:
        - name: db-data-claim
          mountPath: /var/lib/postgresql/data
        - name: password-vol
          mountPath: /password-vol
      volumes:
      - name: password-vol
        emptyDir: {}
  volumeClaimTemplates:
  - metadata:
      name: db-data-claim
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 1Gi
EOF

# Fix Deployment, Secret, Service, and NetworkPolicy (same fixes as before)
cat > deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend-app
spec:
  replicas: 1
  selector:
    matchLabels:
      layer: backend
  template:
    metadata:
      labels:
        layer: backend
    spec:
      containers:
      - name: backend
        image: busybox:1.36
        command: ["/bin/sh", "-c", "while true; do echo 'DB_PASSWORD is $DB_PASSWORD'; sleep 10; done"]
        env:
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: database-secret
              key: db_password
EOF

cat > secret.yaml <<'EOF'
apiVersion: v1
kind: Secret
metadata:
  name: database-secret
type: Opaque
data:
  db_password: cG9zdGdyZXNTRUNSRVQ= # "postgresSECRET"
EOF

cat > service.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: database-svc
spec:
  clusterIP: None
  selector:
    purpose: database
  ports:
  - port: 5432
    targetPort: 5432
EOF

cat > networkpolicy.yaml <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-netpol
spec:
  podSelector:
    matchLabels:
      purpose: database
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          layer: backend
    ports:
    - protocol: TCP
      port: 5432
EOF

echo "Solution complete: Manifests have been repaired."