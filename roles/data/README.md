# Loamz Data Role (`roles/data`)

This role deploys Loamz Data: the governed data engine and React workbench.

## Architecture

- **Server Binary:** Unpacked from `artifacts/loamz-data.tar.gz` into `/opt/loamz-data/bin/loamz-data`.
- **Workbench Web Assets:** Unpacked into `/opt/loamz-data/web` and served directly or via Caddy.
- **Database:** Dedicated PostgreSQL database `data` owned by `data` user.
- **Migrations at Start:** Handled automatically via `ExecStartPre=/opt/loamz-data/bin/loamz-data migrate` and the server's own startup migrations.
- **Secrets Management:** OpenBao AppRole integration via `/etc/loamz-data/credentials/openbao_role_id` and `/etc/loamz-data/credentials/openbao_secret_id`. Secret references (`*_REF`) are resolved directly through OpenBao KV v2 (`secret/data/loamz-data/*`).
- **Health & Readiness:** `/healthz` and `/readyz` endpoints monitored at startup.
- **Metrics Protection:** `/metrics` endpoint guarded by scrape token (`LOAMZ_DATA_METRICS_TOKEN_REF`).

## Configuration Settings (`/etc/loamz-data/settings.env`)

```env
LOAMZ_DATA_LISTEN=127.0.0.1:8020
LOAMZ_DATA_DATABASE_URL=postgres://data:<secret>@127.0.0.1:5432/data
LOAMZ_DATA_BUCKET=loamz-data
LOAMZ_DATA_BUCKET_ENDPOINT=http://127.0.0.1:9000
LOAMZ_DATA_BUCKET_STS_ENDPOINT=http://127.0.0.1:9000
LOAMZ_DATA_BUCKET_KEY_ID_REF=loamz-data/bucket#key_id
LOAMZ_DATA_BUCKET_SECRET_REF=loamz-data/bucket#secret
LOAMZ_DATA_DIRECTORY_SECRET_REF=loamz-data/directory#secret
LOAMZ_DATA_AGENT_CLIENTS=loamz-agents
LOAMZ_DATA_OIDC_ISSUER=http://127.0.0.1:8081/realms/loamz
LOAMZ_DATA_OPENBAO_ADDR=http://127.0.0.1:8200
LOAMZ_DATA_OPENBAO_ROLE_ID=<role-id>
LOAMZ_DATA_OPENBAO_SECRET_ID_FILE=/etc/loamz-data/credentials/openbao_secret_id
LOAMZ_DATA_METRICS_TOKEN_REF=loamz-data/metrics#token
LOAMZ_DATA_WEB_DIR=/opt/loamz-data/web
```

## Verification Commands

```bash
# 1. Health check directly on server
curl -fsS http://127.0.0.1:8020/healthz

# 2. Readiness check directly on server
curl -fsS http://127.0.0.1:8020/readyz

# 3. Readiness check through Caddy HTTPS reverse-proxy
curl -k -fsS https://data.loamz.com/readyz --resolve data.loamz.com:443:127.0.0.1

# 4. Scrape metrics with token
curl -fsS -H "Authorization: Bearer loamz-metrics-scrape-secret-32-chars" http://127.0.0.1:8020/metrics

# 5. Service status
systemctl status loamz-data.service

# 6. End-to-end deployment verification (container, Caddy, Keycloak, OpenBao, agent, SQL, backups)
./scripts/verify-deploy.sh
```
