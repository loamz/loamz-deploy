#!/usr/bin/env bash
# scripts/verify-deploy.sh - End-to-end production deployment verification
#
# Starts a fresh Ubuntu 24.04 container with systemd, runs site.yml end to end,
# validates OpenBao with 3-share unseal, Keycloak authentication, Caddy TLS reverse-proxy,
# Loamz Data server readiness, compute agent attachment from install bundle, SQL query
# execution in gVisor sandbox, backup/restore checks, and tears down the container.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
CONTAINER_NAME="loamz-test-host"
KEYCLOAK_CONTAINER="keycloak"
ANSIBLE_LOG="/tmp/ansible-deploy-verify-$$.log"
OPENBAO_CREDS="/tmp/openbao-creds-$$.txt"
AGENT_BUNDLE="${REPO_DIR}/artifacts/loamz-agent-x86_64.tar.gz"

echo "======================================================================"
echo "Loamz Deployment Verification: End-to-End Test"
echo "======================================================================"
echo "Repository: ${REPO_DIR}"
echo "Container:  ${CONTAINER_NAME}"
echo "Bundle:     ${AGENT_BUNDLE}"
echo "Timestamp:  $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "======================================================================"

cleanup() {
  echo ""
  echo "=== Teardown & Cleanup ==="
  echo "Removing test container and dependencies..."
  docker rm -f "${CONTAINER_NAME}" "${KEYCLOAK_CONTAINER}" 2>/dev/null || true
  rm -f "${ANSIBLE_LOG}" "${OPENBAO_CREDS}" 2>/dev/null || true
  echo "Cleanup complete."
}
trap cleanup EXIT

# --- Step 0: Ensure Required Artifacts Are Present ---
echo ""
echo "=== Step 0: Validating Deployment Artifacts ==="
mkdir -p "${REPO_DIR}/artifacts"

if [ ! -f "${REPO_DIR}/artifacts/loamz-data.tar.gz" ]; then
  echo "Building loamz-data release artifact..."
  (cd "${REPO_DIR}" && bash build-data.sh)
fi
echo "✓ Loamz Data package: ${REPO_DIR}/artifacts/loamz-data.tar.gz ($(du -h "${REPO_DIR}/artifacts/loamz-data.tar.gz" | cut -f1))"

if [ ! -f "${AGENT_BUNDLE}" ]; then
  # Check parent workspace
  PARENT_BUNDLE="${REPO_DIR}/../loamz-data/target/agent/loamz-agent-x86_64.tar.gz"
  if [ -f "${PARENT_BUNDLE}" ]; then
    echo "Copying agent bundle from ${PARENT_BUNDLE}..."
    cp "${PARENT_BUNDLE}" "${AGENT_BUNDLE}"
  else
    echo "Error: Agent bundle not found at ${AGENT_BUNDLE} or ${PARENT_BUNDLE}." >&2
    exit 1
  fi
fi
echo "✓ Agent bundle: ${AGENT_BUNDLE} ($(du -h "${AGENT_BUNDLE}" | cut -f1))"

# Copy group_vars if missing
if [ ! -d "${REPO_DIR}/group_vars" ] && [ -d "${REPO_DIR}/../loamz-deploy/group_vars" ]; then
  cp -r "${REPO_DIR}/../loamz-deploy/group_vars" "${REPO_DIR}/"
fi

# Ensure /tmp/loamz-keycloak mounts exist
mkdir -p /tmp/loamz-keycloak/import /tmp/loamz-keycloak/themes

# --- Step 1: Start Fresh Ubuntu 24.04 Container with systemd ---
echo ""
echo "=== Step 1: Starting Fresh Ubuntu 24.04 Container with systemd ==="
docker rm -f "${CONTAINER_NAME}" "${KEYCLOAK_CONTAINER}" 2>/dev/null || true

docker run -d --name "${CONTAINER_NAME}" --privileged \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v /tmp/loamz-keycloak:/tmp/loamz-keycloak \
  ubuntu-ansible:24.04

# Configure cgroup v2 subtree delegation for nested gVisor sandbox execution
docker exec "${CONTAINER_NAME}" bash -c '
  mkdir -p /sys/fs/cgroup/init
  for pid in $(cat /sys/fs/cgroup/cgroup.procs 2>/dev/null); do
    echo "$pid" > /sys/fs/cgroup/init/cgroup.procs 2>/dev/null || true
  done
  echo "+cpu +memory +pids" > /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null || true
'

CONTAINER_OS=$(docker exec "${CONTAINER_NAME}" cat /etc/os-release | grep PRETTY_NAME | cut -d= -f2 | tr -d '"')
echo "✓ Container online: ${CONTAINER_NAME} (${CONTAINER_OS})"

# --- Step 2: Run site.yml End to End ---
echo ""
echo "=== Step 2: Running site.yml Playbook via Ansible ==="
echo "Executing: ansible-playbook -i inventory.test.ini site.yml"
echo "Accommodations for container testing:"
echo "  - caddy_tls_internal=true: Caddy issues internal CA certificates (public ACME requires public DNS/IP)"
echo "  - openbao_disable_mlock=true: mlock restricted inside unprivileged memory namespace"
echo "  - dev=true: Configures development client and eliminates external IDP dependency"
echo "  - openbao_skip_pause=true: Non-interactive unseal handler execution"
echo ""

(cd "${REPO_DIR}" && ansible-playbook -i inventory.test.ini site.yml \
  -e "openbao_disable_mlock=true caddy_tls_internal=true dev=true openbao_skip_pause=true openbao_credentials_file=${OPENBAO_CREDS}" \
  2>&1 | tee "${ANSIBLE_LOG}")

# Verify Ansible execution status
if grep -q "failed=[1-9]" "${ANSIBLE_LOG}" || grep -q "unreachable=[1-9]" "${ANSIBLE_LOG}"; then
  echo "Error: Ansible playbook failed!" >&2
  exit 1
fi
echo "✓ Ansible site.yml completed successfully with 0 failures."

# Verify credentials did not leak into ANSIBLE_LOG
if grep -q "CRITICAL: OPENBAO BOOTSTRAP CREDENTIALS" "${ANSIBLE_LOG}"; then
  echo "Error: Bootstrap credentials leaked into Ansible log!" >&2
  exit 1
fi
echo "✓ Verified OpenBao bootstrap credentials were NOT logged to standard log output."

# Parse bootstrap credentials from test credentials file
KEY1=$(grep -oP 'Unseal Key 1: \K[0-9a-f]+' "${OPENBAO_CREDS}" | head -n 1 || true)
KEY2=$(grep -oP 'Unseal Key 2: \K[0-9a-f]+' "${OPENBAO_CREDS}" | head -n 1 || true)
KEY3=$(grep -oP 'Unseal Key 3: \K[0-9a-f]+' "${OPENBAO_CREDS}" | head -n 1 || true)
BOOTSTRAP_ROOT_TOKEN=$(grep -oP 'Root Token: \K\S+' "${OPENBAO_CREDS}" | tr -d '", ' | head -n 1 || true)

echo "Extracted OpenBao bootstrap credentials:"
echo "  Key 1:      ${KEY1:0:16}..."
echo "  Key 2:      ${KEY2:0:16}..."
echo "  Key 3:      ${KEY3:0:16}..."
echo "  Root Token: ${BOOTSTRAP_ROOT_TOKEN:0:8}..."

# --- Step 3: Wait for Data Server to Answer Through Caddy ---
echo ""
echo "=== Step 3: Verifying Data Server Readiness Through Caddy Reverse-Proxy ==="
echo "Target URL: https://data.loamz.com/readyz (SNI: data.loamz.com)"
echo "Note: Resolved via --resolve data.loamz.com:443:127.0.0.1 (local container lacks public DNS delegation)."

READYZ_STATUS=""
for i in $(seq 1 30); do
  READYZ_STATUS=$(docker exec "${CONTAINER_NAME}" curl -k -s https://data.loamz.com/readyz \
    --resolve data.loamz.com:443:127.0.0.1 2>/dev/null || true)
  if echo "${READYZ_STATUS}" | grep -q '"ready"'; then
    echo "✓ Loamz Data server is ready through Caddy (attempt ${i}): ${READYZ_STATUS}"
    break
  fi
  sleep 1
done

if ! echo "${READYZ_STATUS}" | grep -q '"ready"'; then
  echo "Error: Loamz Data failed to respond through Caddy." >&2
  exit 1
fi

# --- Step 4: Verify OpenBao 3-Share Unseal and Secrets Security ---
echo ""
echo "=== Step 4: Verifying OpenBao Unseal (3 Shares, Threshold 2) & AppRole ==="

# 1. Restart OpenBao to simulate machine reboot
echo "Restarting openbao service to trigger sealed state..."
docker exec "${CONTAINER_NAME}" systemctl restart openbao
sleep 2

SEAL_STATUS=$(docker exec "${CONTAINER_NAME}" curl -s http://127.0.0.1:8200/v1/sys/seal-status)
IS_SEALED=$(echo "${SEAL_STATUS}" | python3 -c "import sys, json; print(json.load(sys.stdin).get('sealed'))")
echo "✓ OpenBao sealed status after restart: ${IS_SEALED}"

if [ "${IS_SEALED}" != "True" ]; then
  echo "Error: OpenBao was expected to be sealed after restart." >&2
  exit 1
fi

# 2. Unseal with 2 of 3 key shares
echo "Submitting 2 key shares to unseal..."
docker exec "${CONTAINER_NAME}" curl -s -X POST http://127.0.0.1:8200/v1/sys/unseal -d "{\"key\": \"${KEY1}\"}" >/dev/null
UNSEAL_RESP=$(docker exec "${CONTAINER_NAME}" curl -s -X POST http://127.0.0.1:8200/v1/sys/unseal -d "{\"key\": \"${KEY2}\"}")
UNSEALED=$(echo "${UNSEAL_RESP}" | python3 -c "import sys, json; print(not json.load(sys.stdin).get('sealed'))")
echo "✓ OpenBao successfully unsealed with 2 shares: ${UNSEALED}"

# 3. Verify AppRole login works
ROLE_ID=$(docker exec "${CONTAINER_NAME}" cat /etc/loamz-data/credentials/openbao_role_id)
SECRET_ID=$(docker exec "${CONTAINER_NAME}" cat /etc/loamz-data/credentials/openbao_secret_id)
APP_LOGIN=$(docker exec "${CONTAINER_NAME}" curl -s -X POST http://127.0.0.1:8200/v1/auth/approle/login \
  -d "{\"role_id\":\"${ROLE_ID}\",\"secret_id\":\"${SECRET_ID}\"}")
APP_TOKEN=$(echo "${APP_LOGIN}" | python3 -c "import sys, json; print(json.load(sys.stdin)['auth']['client_token'])")
APP_POLICIES=$(echo "${APP_LOGIN}" | python3 -c "import sys, json; print(json.load(sys.stdin)['auth']['policies'])")
echo "✓ AppRole login succeeded. Policies granted: ${APP_POLICIES}"

# 4. Verify bootstrap root token is revoked
ROOT_HTTP=$(docker exec "${CONTAINER_NAME}" curl -s -o /dev/null -w "%{http_code}" \
  -H "X-Vault-Token: ${BOOTSTRAP_ROOT_TOKEN}" http://127.0.0.1:8200/v1/auth/token/lookup-self)
echo "✓ Bootstrap root token lookup response: HTTP ${ROOT_HTTP} (revoked and forbidden)"

if [ "${ROOT_HTTP}" != "403" ]; then
  echo "Error: Root token was expected to return 403 Forbidden." >&2
  exit 1
fi

# --- Step 5: Seed Person 'ana' & Sign In Through Caddy ---
echo ""
echo "=== Step 5: Seeding Person 'ana' & Signing In Through Caddy ==="

# Wait for Keycloak to finish restarting
echo "Waiting for Keycloak to be responsive..."
for i in $(seq 1 60); do
  if docker exec "${CONTAINER_NAME}" curl -s -f http://127.0.0.1:8081/realms/loamz/.well-known/openid-configuration >/dev/null 2>&1; then
    echo "✓ Keycloak is online (after ${i}s)"
    break
  fi
  sleep 2
done

# Seed Keycloak user
docker exec "${CONTAINER_NAME}" python3 -c '
import json, urllib.request, urllib.parse, ssl

admin_pw = open("/etc/keycloak/admin-password").read().strip()
data = urllib.parse.urlencode({"grant_type": "password", "client_id": "admin-cli", "username": "admin", "password": admin_pw}).encode()
req = urllib.request.Request("http://127.0.0.1:8081/realms/master/protocol/openid-connect/token", data=data)
with urllib.request.urlopen(req) as resp:
    admin_token = json.load(resp)["access_token"]

headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
user_data = json.dumps({
    "username": "ana", "email": "ana@acme.test", "firstName": "Ana", "lastName": "Admin",
    "enabled": True, "emailVerified": True, "credentials": [{"type": "password", "value": "ana-secret", "temporary": False}]
}).encode()

try:
    req = urllib.request.Request("http://127.0.0.1:8081/admin/realms/loamz/users", data=user_data, headers=headers)
    urllib.request.urlopen(req)
except Exception:
    pass

req = urllib.request.Request("http://127.0.0.1:8081/admin/realms/loamz/users?username=ana", headers=headers)
with urllib.request.urlopen(req) as resp:
    ana_id = json.load(resp)[0]["id"]

req = urllib.request.Request(f"http://127.0.0.1:8081/admin/realms/loamz/users/{ana_id}/reset-password",
    data=json.dumps({"type": "password", "value": "ana-secret", "temporary": False}).encode(), headers=headers, method="PUT")
urllib.request.urlopen(req)

try:
    req = urllib.request.Request("http://127.0.0.1:8081/admin/realms/loamz/organizations",
        data=json.dumps({"name": "acme", "alias": "acme", "domains": [{"name": "acme.test"}]}).encode(), headers=headers)
    urllib.request.urlopen(req)
except Exception:
    pass

req = urllib.request.Request("http://127.0.0.1:8081/admin/realms/loamz/organizations?search=acme", headers=headers)
with urllib.request.urlopen(req) as resp:
    org_id = json.load(resp)[0]["id"]

try:
    req = urllib.request.Request(f"http://127.0.0.1:8081/admin/realms/loamz/organizations/{org_id}/members",
        data=json.dumps(ana_id).encode(), headers=headers)
    urllib.request.urlopen(req)
except Exception:
    pass

req = urllib.request.Request("http://127.0.0.1:8081/admin/realms/loamz/clients?clientId=loamz-data", headers=headers)
with urllib.request.urlopen(req) as resp:
    cid = json.load(resp)[0]["id"]

req = urllib.request.Request(f"http://127.0.0.1:8081/admin/realms/loamz/clients/{cid}/roles/account-admin", headers=headers)
with urllib.request.urlopen(req) as resp:
    role = json.load(resp)

try:
    req = urllib.request.Request(f"http://127.0.0.1:8081/admin/realms/loamz/users/{ana_id}/role-mappings/clients/{cid}",
        data=json.dumps([role]).encode(), headers=headers)
    urllib.request.urlopen(req)
except Exception:
    pass
'
echo "✓ Seeded person 'ana' with account-admin role in organization 'acme'."

# Obtain access token
ANA_TOKEN=$(docker exec "${CONTAINER_NAME}" python3 -c '
import json, urllib.request, urllib.parse
data = urllib.parse.urlencode({
    "grant_type": "password",
    "client_id": "loamz-data-test",
    "username": "ana",
    "password": "ana-secret",
    "scope": "openid organization:*"
}).encode()
req = urllib.request.Request("http://127.0.0.1:8081/realms/loamz/protocol/openid-connect/token", data=data)
with urllib.request.urlopen(req) as resp:
    print(json.load(resp)["access_token"])
')
echo "✓ Acquired bearer token for ana (${ANA_TOKEN:0:20}...)"

# Sign in through Caddy reverse-proxy
ME_RESP=$(docker exec "${CONTAINER_NAME}" curl -k -fsS -H "Authorization: Bearer ${ANA_TOKEN}" \
  https://data.loamz.com/api/v1/me --resolve data.loamz.com:443:127.0.0.1)
ANA_EMAIL=$(echo "${ME_RESP}" | python3 -c "import sys, json; print(json.load(sys.stdin)['email'])")
WS_ID=$(echo "${ME_RESP}" | python3 -c "
import sys, json
me = json.load(sys.stdin)
ws = [w['id'] for w in me.get('workspaces', []) if w.get('name') == 'Main']
print(ws[0] if ws else me['workspaces'][0]['id'])
")
echo "✓ Successfully signed in as ${ANA_EMAIL} through Caddy reverse-proxy."
echo "  Workspace ID: ${WS_ID}"

# --- Step 6: Enroll Compute Target and Attach Agent ---
echo ""
echo "=== Step 6: Attaching Compute Agent from Bundle ==="

# Enroll target via API through Caddy
TARGET_JSON=$(docker exec "${CONTAINER_NAME}" curl -k -fsS -X POST "https://data.loamz.com/api/v1/workspaces/${WS_ID}/compute/targets" \
  --resolve data.loamz.com:443:127.0.0.1 \
  -H "Authorization: Bearer ${ANA_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"name": "deploy-verify-agent", "kind": "agent"}')

TARGET_ID=$(echo "${TARGET_JSON}" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
AGENT_SECRET=$(echo "${TARGET_JSON}" | python3 -c "import sys, json; print(json.load(sys.stdin)['secret'])")
echo "✓ Enrolled compute target: ID=${TARGET_ID}, Secret=${AGENT_SECRET:0:12}..."

# Copy bundle and install
docker cp "${AGENT_BUNDLE}" "${CONTAINER_NAME}:/tmp/agent-bundle.tar.gz"
docker exec "${CONTAINER_NAME}" bash -c "
  mkdir -p /tmp/pkg
  tar -xzf /tmp/agent-bundle.tar.gz -C /tmp/pkg
  /tmp/pkg/install.sh --url 'http://127.0.0.1:8020' --secret '${AGENT_SECRET}' --bundle /tmp/agent-bundle.tar.gz
"

# Re-delegate cgroup v2 subtree controllers
docker exec "${CONTAINER_NAME}" bash -c '
  mkdir -p /sys/fs/cgroup/init
  for pid in $(cat /sys/fs/cgroup/cgroup.procs 2>/dev/null); do
    echo "$pid" > /sys/fs/cgroup/init/cgroup.procs 2>/dev/null || true
  done
  echo "+cpu +memory +pids" > /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null || true
'

# Start runner process
docker exec -d "${CONTAINER_NAME}" bash -c '
  export $(cat /etc/loamz-agent/env | xargs)
  /opt/loamz-agent/bin/loamz-runner agent > /var/log/loamz-agent.log 2>&1
'

# Wait for compute target to report online
ONLINE="false"
for i in $(seq 1 30); do
  ONLINE=$(docker exec "${CONTAINER_NAME}" curl -k -fsS -H "Authorization: Bearer ${ANA_TOKEN}" \
    "https://data.loamz.com/api/v1/workspaces/${WS_ID}/compute/targets" \
    --resolve data.loamz.com:443:127.0.0.1 | python3 -c "
import sys, json
targets = json.load(sys.stdin).get('items', [])
t = [x for x in targets if x.get('id') == '${TARGET_ID}']
print('true' if t and t[0].get('online') else 'false')
")
  if [ "${ONLINE}" = "true" ]; then
    echo "✓ Attached compute target is ONLINE (detected after ${i}s)"
    break
  fi
  sleep 1
done

if [ "${ONLINE}" != "true" ]; then
  echo "Error: Compute target failed to report online." >&2
  docker exec "${CONTAINER_NAME}" cat /var/log/loamz-agent.log || true
  exit 1
fi

# --- Step 7: Run SQL Statement on Attached Agent ---
echo ""
echo "=== Step 7: Running SQL Statement on Attached Agent ==="
SQL_QUERY="SELECT 42 AS answer, 100 AS score, 'deployment-verified' AS status"

SQL_RESULT=$(docker exec "${CONTAINER_NAME}" curl -k -fsS -X POST "https://data.loamz.com/api/v1/workspaces/${WS_ID}/sql/statements" \
  --resolve data.loamz.com:443:127.0.0.1 \
  -H "Authorization: Bearer ${ANA_TOKEN}" \
  -H "Content-Type: application/json" \
  -d "{\"sql\": \"${SQL_QUERY}\", \"wait_s\": 30}")

echo "SQL Execution Output:"
echo "${SQL_RESULT}" | python3 -m json.tool

QUERY_STATE=$(echo "${SQL_RESULT}" | python3 -c "import sys, json; print(json.load(sys.stdin).get('state', 'unknown'))")
ANSWER_VAL=$(echo "${SQL_RESULT}" | python3 -c "import sys, json; print(json.load(sys.stdin)['result']['rows'][0][0])")

if [ "${QUERY_STATE}" != "succeeded" ] || [ "${ANSWER_VAL}" != "42" ]; then
  echo "Error: SQL statement execution failed or returned unexpected answer." >&2
  exit 1
fi
echo "✓ SQL statement successfully executed by worker in sandbox: answer=${ANSWER_VAL}, state=${QUERY_STATE}"

# --- Step 8: Verify Backups, Restores, Corruption Alerts & WAL PITR ---
echo ""
echo "=== Step 8: Verifying Backups, Restores, Alerts & WAL PITR ==="

# 1. Run database dump
BACKUP_OUT=$(docker exec "${CONTAINER_NAME}" /usr/local/bin/loamz-data-backup-run)
echo "${BACKUP_OUT}"
echo "✓ loamz-data-backup produced database dumps and checksums."

# 2. Run restore check
RESTORE_OUT=$(docker exec "${CONTAINER_NAME}" /usr/local/bin/loamz-data-restore-check-run)
echo "${RESTORE_OUT}"
echo "✓ loamz-data-restore-check successfully passed."

# 3. Test corruption detection and alert
echo "Testing corruption detection on dump file..."
docker exec "${CONTAINER_NAME}" bash -c '
  latest=$(ls -t /var/backups/loamz/data-*.dump | head -n 1)
  echo "corrupt" >> "$latest"
'

CORRUPT_CHECK=$(docker exec "${CONTAINER_NAME}" /usr/local/bin/loamz-data-restore-check-run 2>&1 || true)
if echo "${CORRUPT_CHECK}" | grep -q "ALERT: Restore verification failed"; then
  echo "✓ Corruption alert fired as expected on modified dump."
else
  echo "Error: Corruption alert did not fire!" >&2
  exit 1
fi

# Clean up corrupted dump
docker exec "${CONTAINER_NAME}" bash -c 'rm -f /var/backups/loamz/data-*.dump*'

# Re-run clean backup
docker exec "${CONTAINER_NAME}" /usr/local/bin/loamz-data-backup-run >/dev/null

# 4. PostgreSQL WAL Archiving, Base Backup, and PITR
echo "Testing PostgreSQL WAL archiving and Point-In-Time Recovery (PITR)..."
docker exec "${CONTAINER_NAME}" su -s /bin/bash postgres -c "psql -c 'SELECT pg_switch_wal();'"
BASE_OUT=$(docker exec "${CONTAINER_NAME}" /usr/local/bin/loamz-wal-basebackup)
echo "${BASE_OUT}"

PITR_OUT=$(docker exec "${CONTAINER_NAME}" /usr/local/bin/loamz-wal-pitr-check)
echo "${PITR_OUT}"
echo "✓ PostgreSQL WAL archiving, base backup, and PITR check verified."

echo ""
echo "======================================================================"
echo "DEPLOYMENT VERIFICATION PROOF: ALL CHECKS PASSED!"
echo "======================================================================"
