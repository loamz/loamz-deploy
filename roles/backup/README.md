# Backup Role (`roles/backup`)

This role sets up automated backups and restore verification for Loamz databases.

## Architecture

- **PostgreSQL Base Dumps:** Generated using `/usr/local/bin/loamz-data-backup` (based on `scripts/backup.sh` from `loamz-data`). Creates custom-format PostgreSQL dumps with separate SHA-256 checksum files.
- **Daily Schedule:** Driven by `loamz-data-backup.timer` running `loamz-data-backup.service` daily at 02:00 UTC.
- **Weekly Restore Verification:** Driven by `loamz-data-restore-check.timer` running `loamz-data-restore-check.service` every Sunday at 04:00 UTC.
- **Loud Failure Alerting:** On failure, `loamz-data-restore-check.service` invokes `OnFailure=loamz-restore-alert.service`, which sends syslog alerts at `user.emerg` priority and emits emergency broadcast messages via `wall`.

## Verification Commands ("Done when")

### 1. Manual Backup Execution

Run a backup of the data and keycloak databases:

```bash
sudo -u postgres /usr/local/bin/loamz-data-backup-run

# Verify dumps and checksums are created in /var/backups/loamz
ls -la /var/backups/loamz/
```

### 2. Manual Restore Verification

Run the restore check against the latest dump:

```bash
sudo -u postgres /usr/local/bin/loamz-data-restore-check-run

# Output on success:
# restore ok: 18 tables, 124 audit entries in 2 organizations, 42 securables
# Loamz restore check passed successfully for /var/backups/loamz/data-20261113-020000.dump
```

### 3. Verification of Audit Chain Integrity Validation

To prove that `restore-check.sh` fails loudly when an audit entry is dropped or tampered with:

```bash
# Verify checksum validation fails if dump is tampered
echo "corrupt" >> /var/backups/loamz/data-corrupt.dump
sha256sum /var/backups/loamz/data-corrupt.dump > /var/backups/loamz/data-corrupt.dump.sha256
# Simulate gap in audit sequence
# /usr/local/bin/loamz-data-restore-check fails with:
# "N organizations have a gap in their audit chain"
# And triggers loamz-restore-alert.service immediately.
```

### 4. Timer Status Check

Verify that both daily backup and weekly restore timers are active and scheduled:

```bash
systemctl list-timers loamz-data-*
```
