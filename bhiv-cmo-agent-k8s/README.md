# CMO Agent — Kubernetes deployment baseline

These manifests are a **future deployment scaffold** for `BHIV-Engineering-Exchange/bhiv-cmo-agent`.
They do not change or replace the current VM + Docker Compose deployment.

## Repository layout

```text
k8s/
├── README.md
└── base/
    ├── namespace.yaml
    ├── configmap.yaml
    ├── secret.example.yaml
    ├── pvc.yaml
    ├── deployment.yaml
    ├── service.yaml
    └── kustomization.yaml
```

## Before deployment

1. Build and publish the image using the existing CI pipeline, or another approved image build process.
2. Replace `REPLACE_WITH_GIT_SHA` in `base/deployment.yaml` with the published image tag.
   The existing pipeline publishes `bhiv/cmo-agent-api:<7-character-git-sha>` and `latest`.
3. Update `MASTERDB_URL` in `base/configmap.yaml` to the real MASTERDB Kubernetes Service DNS name
   (or approved reachable endpoint). Do not use `localhost` for an external MASTERDB.
4. Create a real Kubernetes Secret from the approved secret manager or secure deployment process.
   `secret.example.yaml` contains placeholders only. Do not put real credentials in Git.
5. Confirm the cluster's default StorageClass supports the requested PVC size and access mode.
6. Confirm the namespace, storage, network policies, and ingress/TLS approach with the platform team.

## Deploy (future use only)

```bash
kubectl apply -f base/namespace.yaml
# Create a real Secret named cmo-agent-secrets before applying the Deployment.
kubectl apply -f base/configmap.yaml
kubectl apply -f base/pvc.yaml
kubectl apply -f base/service.yaml
kubectl apply -f base/deployment.yaml

kubectl -n cmo-agent get pods,svc,pvc
kubectl -n cmo-agent rollout status deployment/cmo-agent-api
kubectl -n cmo-agent port-forward svc/cmo-agent-api 8001:8000
curl http://127.0.0.1:8001/health
```

Alternatively, after creating the real Secret, apply the complete set with:

```bash
kubectl apply -k base/
```

## Operational notes

- The Service is `ClusterIP`; no public LoadBalancer or Ingress is created.
- The container listens on `8000`. The existing VM host mapping `8035:8000` is not carried into Kubernetes.
- One replica is configured initially because the application writes workflow records to a local filesystem.
  Do not scale replicas until record persistence and concurrent-write behaviour are validated, or storage is moved
  to a suitable shared/database-backed service.
- Two PVCs preserve workflow records and application logs across pod replacement. The cluster must provide
  a default StorageClass or the PVCs must be updated with an approved `storageClassName`.
- MASTERDB is an external dependency. The local mock service in the development Compose file is intentionally
  not included in these manifests.
- Liveness and readiness both use the repository's `/health` endpoint. Confirm its dependency semantics before
  production rollout; if `/health` does not represent readiness, add a dedicated readiness endpoint in the app.
- The Docker image already runs as UID/GID 10001. The pod security context preserves non-root execution.
- No Ingress, HPA, NetworkPolicy, or automated Kubernetes CI/CD is included. Those require environment-specific
  decisions and should be added only after the target cluster/network design is known.

## Image placeholder

```yaml
image: docker.io/bhiv/cmo-agent-api:REPLACE_WITH_GIT_SHA
```

Example format only: `docker.io/bhiv/cmo-agent-api:abcdef1`
