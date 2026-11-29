# Superset role

This role starts Superset and a dedicated Redis instance on loopback. Superset uses its own PostgreSQL database. Redis stores temporary filter and Explore state and rate-limit counters, with a 128 MiB memory cap and no persistence. Redis is safe to cold-start, so back up the Superset metadata database only.

Set the existing `loamz_superset_key` and `loamz_superset_secret_key` inventory secrets and a separate `loamz_superset_redis_password` containing 64 hexadecimal characters. Keep the values in encrypted inventory. The role writes protected files. To rotate Redis, change the inventory secret and rerun the role. Redis restarts with the new ACL before the role probes it and restarts Superset.

The files in this role come from Loamz Data's `deploy/superset`, `sdk`, and `scripts/superset-dashboards.py`. Keep those copies in sync when deploying an upgrade. Pin and build Superset in Loamz Data and run its headless spike and live cache smoke before updating the role.

Run the dashboard bundle script as a deployment operator on the Superset host with `PYTHONPATH=/opt/superset-loamz` and `/opt/superset/bin/python /opt/superset-loamz/superset-dashboards.py`. Pass the workspace ID and the protected door key file. Review the bundle before importing. The destination must have the workspace database with its original UUID.
