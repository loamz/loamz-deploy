# Backup Role (`roles/backup`)

This role sets up automated backups and restore verification for Loamz databases.

## Architecture

- **PostgreSQL Base Dumps:** Generated using `/usr/local/bin/loamz-data-backup` (based on `scripts/backup.sh` from `loamz-data`). Creates custom-format PostgreSQL dumps with separate SHA-256 checksum files.
- **Daily Schedule:** Driven by `loamz-data-backup.timer` running `loamz-data-backup.service` daily at 02:00 UTC.
- **Weekly Restore Verification:** Driven by `loamz-data-restore-check.timer` running `loamz-data-restore-check.service` every Sunday at 04:00 UTC.
- **Loud Failure Alerting:** On failure, `loamz-data-restore-check.service` invokes `OnFailure=loamz-restore-alert.service`, which sends syslog alerts at `user.emerg` priority and emits emergency broadcast messages via `wall`.
- **PostgreSQL WAL Archiving:** Continuous archiving configured via `archive_command = '/usr/local/bin/loamz-wal-archive %p %f'` into `/var/backups/loamz/wal/` and optionally replicated to object storage.
- **Base Backups for PITR:** Consistent tarball base backups generated via `loamz-wal-basebackup` using `pg_basebackup -Ft -z` into `/var/backups/loamz/base/`.
- **Point-In-Time Recovery Verification:** Script `/usr/local/bin/loamz-wal-pitr-check` restores the latest base backup into a throwaway data directory, extracts WAL from archive, reaches a consistent recovery state, and shuts down cleanly.

## Verification Commands ("Done when")

### 1. Manual Backup & Restore Verification

```bash
# 1. Run database backup
/usr/local/bin/loamz-data-backup-run
# Output:
# backed up data: /var/backups/loamz/data-20261113-160613.dump (28K)
# backed up keycloak: /var/backups/loamz/keycloak-20261113-160613.dump (4.0K)

# 2. Run restore verification check
/usr/local/bin/loamz-data-restore-check-run
# Output:
# restore ok: 19 tables, 0 audit entries in 0 organizations, 0 securables
# Loamz restore check passed successfully for /var/backups/loamz/data-20261113-160613.dump
```

### 2. Failure Alert on Corrupted Dump

```bash
# Append invalid data to the dump file
echo "corrupted payload" >> /var/backups/loamz/data-*.dump

# Run restore check
/usr/local/bin/loamz-data-restore-check-run
# Output:
# sha256sum: WARNING: 1 computed checksum did NOT match
# data-*.dump: FAILED
# ALERT: Restore verification failed for /var/backups/loamz/data-*.dump!
# (And systemd triggers loamz-restore-alert.service via OnFailure)
```

### 3. PostgreSQL WAL Archiving, Base Backup, and PITR Check

```bash
# 1. Trigger WAL segment switch and confirm archived WAL file in /var/backups/loamz/wal
sudo -u postgres psql -c "SELECT pg_switch_wal();"
ls -lh /var/backups/loamz/wal/

# 2. Generate a consistent base backup
/usr/local/bin/loamz-wal-basebackup
# Output: base backup ok: /var/backups/loamz/base/base-20261113-160932.tar.gz (6.1M)

# 3. Verify Point-In-Time Recovery into scratch directory
/usr/local/bin/loamz-wal-pitr-check
# Output:
# Running recovery test on temporary instance...
# PITR check passed: archive recovery complete and consistent point reached.
```

### 4. Timer Status Check

Verify that both daily backup and weekly restore timers are active and scheduled:

```bash
systemctl list-timers loamz-data-*
```
