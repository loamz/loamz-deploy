# OpenBao Role (`roles/openbao`)

This role deploys OpenBao for production secret storage with Raft backend and audit logging, configures ACL policies, enables AppRole for Loamz Data server, and enables OIDC authentication against Keycloak.

## Architecture

- **Storage:** Raft storage engine located at `{{ openbao_data_dir }}` (`/var/lib/openbao/data`).
- **Audit Logging:** Configured via `audit "file" "stdout"` in `/etc/openbao/openbao.hcl` (OpenBao strictly requires audit device declarations in configuration file, refusing creation over HTTP API).
- **AppRole Authentication (`loamz-data`):**
  - Policy: `server-approle` (`secret/data/loamz-data/*` read-only).
  - Secret ID stored as systemd credential: `/etc/loamz-data/credentials/openbao_secret_id`.
  - Role ID exported to Loamz Data server environment (`LOAMZ_DATA_OPENBAO_ROLE_ID`).
- **OIDC Authentication (`auth/oidc`):**
  - Integrated with Keycloak realm `loamz` via client `loamz-openbao`.
  - Role `default`: Bound to claim `roles = ["admin"]`, assigns policy `loamz-admin`.
  - Role `break-glass`: Bound to claim `roles = ["break-glass"]`, assigns policy `break-glass` (1-hour TTL, read-only to `secret/data/loamz-data/bucket`).

## Verification Commands ("Done when")

### 1. Server Starts with AppRole Secret ID Only

Verify that the server accesses OpenBao solely via its systemd credential and AppRole:

```bash
# 1. Verify AppRole login using generated role_id and systemd credential
ROLE_ID=$(curl -s -H "X-Vault-Token: $ROOT_TOKEN" http://127.0.0.1:8200/v1/auth/approle/role/loamz-data/role-id | jq -r .data.role_id)
SECRET_ID=$(cat /etc/loamz-data/credentials/openbao_secret_id)

SERVER_TOKEN=$(curl -s -X POST http://127.0.0.1:8200/v1/auth/approle/login \
  -d "{\"role_id\":\"$ROLE_ID\",\"secret_id\":\"$SECRET_ID\"}" | jq -r .auth.client_token)

# 2. Confirm token has 'server-approle' policy and can read server secrets
curl -s -H "X-Vault-Token: $SERVER_TOKEN" http://127.0.0.1:8200/v1/secret/data/loamz-data/bucket | jq .

# 3. Confirm server cannot read unauthorized paths
curl -s -H "X-Vault-Token: $SERVER_TOKEN" http://127.0.0.1:8200/v1/secret/data/other-app
# Returns HTTP 403 Forbidden
```

### 2. Break-Glass Sign-in Reads Bucket Credential and Nothing Else

Verify that the `break-glass` role is strictly restricted to `secret/data/loamz-data/bucket`:

```bash
# 1. Obtain break-glass token via Keycloak OIDC (or simulate role token with break-glass policy)
BREAK_GLASS_TOKEN=$(curl -s -H "X-Vault-Token: $ROOT_TOKEN" \
  -X POST http://127.0.0.1:8200/v1/auth/token/create \
  -d '{"policies":["break-glass"],"ttl":"1h"}' | jq -r .auth.client_token)

# 2. Permitted: Read bucket credentials
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Vault-Token: $BREAK_GLASS_TOKEN" \
  http://127.0.0.1:8200/v1/secret/data/loamz-data/bucket
# Expected: 200 OK

# 3. Refused: Read directory or metrics secrets
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Vault-Token: $BREAK_GLASS_TOKEN" \
  http://127.0.0.1:8200/v1/secret/data/loamz-data/directory
# Expected: 403 Forbidden

# 4. Refused: Write to bucket secret
curl -s -o /dev/null -w "%{http_code}\n" -X POST -H "X-Vault-Token: $BREAK_GLASS_TOKEN" \
  http://127.0.0.1:8200/v1/secret/data/loamz-data/bucket -d '{"data":{"foo":"bar"}}'
# Expected: 403 Forbidden
```

### 3. Keycloak First Admin Sign-In & Org Creation

```bash
# Verify Keycloak platform-admin user can obtain token and create organization
KEYCLOAK_TOKEN=$(curl -s -X POST "http://127.0.0.1:8081/realms/loamz/protocol/openid-connect/token" \
  -d "client_id=loamz-data" \
  -d "username=admin@acme.test" \
  -d "password=admin-secret" \
  -d "grant_type=password" | jq -r .access_token)

# Verify user token contains platform-admin role
echo "$KEYCLOAK_TOKEN" | cut -d. -f2 | base64 -d 2>/dev/null | jq .resource_access

# Create initial organization via Loamz Data API
curl -s -X POST http://127.0.0.1:8020/api/v1/orgs \
  -H "Authorization: Bearer $KEYCLOAK_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Acme Corp"}' | jq .
```
