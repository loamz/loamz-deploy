# Superset (dashboards of Loamz Data)

Runs on loopback only, behind the Data server's door at `/superset-ui/`. Role: `roles/superset`; it is skipped with `loamz_superset_enabled: false`.

- Set `loamz_superset_key` and `loamz_superset_secret_key` in `group_vars/all/secrets.yml` before the first run.
- Version: 7.0 (not on PyPI yet). Run `scripts/build-superset.sh` in loamz-data first; the role installs the wheels and pins it leaves in `loamz_superset_dist`.
- Our files (`files/loamz_superset`, `files/superset_config.py`, `files/sdk`) are copies of `deploy/superset` and `sdk` in loamz-data. Copy them
  again when loamz-data changes, then run the playbook.
- Check: `systemctl status superset`, `curl 127.0.0.1:8097/superset-ui/health`, `journalctl -u superset`.
- Backup: its database `superset` (the dashboards) is in the nightly Data backup.

Not yet proven on a server.
