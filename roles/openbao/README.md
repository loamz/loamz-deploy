# OpenBao Role (`roles/openbao`)

This role deploys OpenBao for production secret storage with Raft backend and audit logging, configures ACL policies, enables AppRole for Loamz Data server, and enables OIDC authentication against Keycloak.

## Architecture

- **Storage:** Raft storage engine located at `{{ openbao_data_dir }}` (`/var/lib/openbao/data`).
- **Initialization & Unsealing:**
  - Initialized with **3 key shares and a threshold of 2**.
  - Unseal keys and root token are **never written to disk** on the server.
  - Printed once directly to the operator's controlling terminal (`/dev/tty`) at initial bootstrap with a clear "save these offline now" notice (`no_log: true` prevents recording in logs). Because credentials are sent directly to the operator's terminal device `/dev/tty` rather than stdout or stderr, they are never captured into playbook log files, pipes, or CI artifacts. Operators must save these credentials offline immediately before closing the terminal.
  - Bootstrap automatically unseals with 2 keys, applies policies, configures AppRole and OIDC, and then **revokes the root token**. Later runs operate without the root token, authenticating via AppRole or the OIDC admin role.
  - **Operator Unseal Handler:** Auto-unseal is out of scope. After a server reboot or service restart, OpenBao enters sealed mode. An Ansible handler notifies the operator and waits for unseal with 2 key shares before continuing.
- **Audit Logging:** Configured via `audit "file" "stdout"` in `/etc/openbao/openbao.hcl`.
- **AppRole Authentication (`loamz-data`):**
  - Policy: `server-approle` (`secret/data/loamz-data/*` read-only).
  - Role ID: `/etc/loamz-data/credentials/openbao_role_id` (mode 0644).
  - Secret ID: `/etc/loamz-data/credentials/openbao_secret_id` (mode 0600).
- **OIDC Authentication (`auth/oidc`):**
  - Integrated with Keycloak realm `loamz` via client `loamz-openbao`.
  - Role `default`: Bound to claim `roles = ["admin"]`, assigns policy `loamz-admin`.
  - Role `break-glass`: Bound to claim `roles = ["break-glass"]`, assigns policy `break-glass` (1-hour TTL, read-only to `secret/data/loamz-data/bucket`).

## Manual Operator Unseal Command

When the server restarts, OpenBao remains sealed until an operator submits 2 of the 3 unseal keys:

```bash
export VAULT_ADDR="http://127.0.0.1:8200"
bao operator unseal <KEY_SHARE_1>
bao operator unseal <KEY_SHARE_2>
```

Or via curl:

```bash
curl -s -X POST http://127.0.0.1:8200/v1/sys/unseal -d '{"key": "<KEY_SHARE_1>"}'
curl -s -X POST http://127.0.0.1:8200/v1/sys/unseal -d '{"key": "<KEY_SHARE_2>"}'
```

## Verification Commands ("Done when")

### 1. AppRole Authentication & Root Token Rejection

Verify that the Loamz Data server logs in using stored credentials, and the revoked root token is rejected:

```bash
ROLE_ID=$(cat /etc/loamz-data/credentials/openbao_role_id)
SECRET_ID=$(cat /etc/loamz-data/credentials/openbao_secret_id)

# 1. Log in via AppRole
APP_TOKEN=$(curl -s -X POST http://127.0.0.1:8200/v1/auth/approle/login \
  -d "{\"role_id\":\"$ROLE_ID\",\"secret_id\":\"$SECRET_ID\"}" | jq -r .auth.client_token)

# 2. Confirm token has 'server-approle' policy and can access secret/data/loamz-data/*
curl -s -H "X-Vault-Token: $APP_TOKEN" http://127.0.0.1:8200/v1/secret/data/loamz-data/bucket | jq .

# 3. Confirm root token is revoked and returns HTTP 403 Forbidden
curl -s -H "X-Vault-Token: <BOOTSTRAP_ROOT_TOKEN>" http://127.0.0.1:8200/v1/auth/token/lookup-self | jq .
# Expected output: {"errors": ["permission denied"]}
```

### 2. OIDC Authentication Against Realm

Verify that OpenBao generates valid Keycloak OIDC authorization URLs for role `default`:

```bash
curl -s -X POST http://127.0.0.1:8200/v1/auth/oidc/oidc/auth_url \
  -d '{"role":"default","redirect_uri":"http://localhost:8200/ui/vault/auth/oidc/oidc/callback"}' | jq .data.auth_url
# Expected output: "http://127.0.0.1:8082/realms/loamz/protocol/openid-connect/auth?client_id=loamz-openbao..."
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

**Unattended runs:** the first run initializes OpenBao and shows its bootstrap credentials once, on the terminal of whoever runs the play. With no terminal (CI, cron) the play refuses to initialize unless `openbao_credentials_file` names a file to write them to (mode 0600, on the machine running Ansible; move it to offline storage). It never starts without a place for the keys, because the root token is revoked at the end and the keys could not be recovered.
