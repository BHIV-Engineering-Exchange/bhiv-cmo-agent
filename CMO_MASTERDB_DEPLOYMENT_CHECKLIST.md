# CMO–MasterDB Production Deployment Checklist

- **Target Owners:** Alay / Prakash (Infrastructure), Kavy Changela (MasterDB), TANTRA/Platform Owner, Security Reviewer.
- **Constraint:** Do not execute migrations or modify production secrets/config without explicit owner authorization.

## 1. Merge Order

1. Merge MasterDB PR (`feat/cmo-workflows-persistence` -> `main` in `BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service`).
2. Execute MasterDB SQL migration (`migrations/cmo_workflows/001_create_cmo_workflows.sql`) against the authorized PostgreSQL database (rollback script: `001_rollback_cmo_workflows.sql`).
3. Deploy MasterDB and verify `/health` and `/ready` return HTTP `200` (including `cmo_db` readiness check).
4. Merge CMO PR (`feat/cmo-workflows-client` -> `main` in `BHIV-Engineering-Exchange/bhiv-cmo-agent`).
5. Deploy CMO and verify `/health` and `/ready` return HTTP `200`.

## 2. MasterDB Production Environment Variables

- `ENVIRONMENT=production`
- `MASTERDB_DATABASE_URL=<authorized PostgreSQL DSN>`
- `JWT_ALGORITHM=EdDSA`
- `AUTH_ISSUER=https://sarathi.bhiv.internal/authority`
- `AUTH_JWT_AUDIENCE=masterdb`
- `AUTH_SARATHI_ENABLED=true`
- `AUTH_SARATHI_ISSUER=https://sarathi.bhiv.internal/authority`
- `AUTH_SARATHI_AUDIENCE=masterdb`
- `AUTH_SARATHI_PINNED_KEYS` or `AUTH_SARATHI_PINNED_KEYS_PATH` (official Sarathi Ed25519 keys)
- `AUTH_ENTITLED_APPS_CMO_AGENT=CMO_AGENT`
- `AUTH_ALLOWED_TENANTS_CMO_AGENT=<approved production tenant ID(s)>`

## 3. CMO Production Environment Variables

- `ENVIRONMENT=production`
- `MASTERDB_URL=https://kosha.blackholeinfiverse.com`
- `MASTERDB_APP_ID=CMO_AGENT`
- `MASTERDB_CAPABILITY_ID=cap-cmo-marketing-intelligence`
- `MASTERDB_ACTOR=CMO_AGENT`
- `MASTERDB_TENANT_ID=<approved production tenant ID>`
- `MASTERDB_ALLOW_LOCAL_FALLBACK=false`
- `MASTERDB_BEARER_TOKEN` or `MASTERDB_PASSWORD` (provisioned via secret manager)
- `AUTH_TANTRA_EDDSA_ONLY=true`
- `AUTH_JWT_ISSUERS=https://sarathi.bhiv.internal/authority`
- `AUTH_JWT_AUDIENCE=cmo`
- `AUTH_JWT_PUBLIC_KEY` / `AUTH_JWT_PUBLIC_KEY_PATH` / `AUTH_JWKS_URL` (official Sarathi Ed25519 key material)
- Replay store configuration compatible with actual replica count.

## 4. Rollback Procedure

1. Roll back CMO deployment to previous image if CMO readiness fails.
2. If MasterDB schema rollback is required before data cutover, run `migrations/cmo_workflows/001_rollback_cmo_workflows.sql` and redeploy previous MasterDB image.
