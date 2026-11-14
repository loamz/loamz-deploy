# MLflow

The MLflow server behind the Loamz Data gateway (`roles/mlflow`). People and programs never reach it: they use the gateway
(`/api/v1/workspaces/{ws}/mlflow`, with a Loamz token), which decides who may do what.

## What runs

- `mlflow.service`: MLflow 3.18.0 in `/opt/mlflow`, on `127.0.0.1:5000` only (a check at deploy fails if it listens anywhere else), allowed to talk to this machine only. Caddy does not proxy it.
- Its own Postgres database `mlflow`, owned by the system user `mlflow`. No password: it signs in over the local socket.
- No bucket keys. Files of runs and traces go through the gateway into the data bucket. MLflow's own artifact proxy is off, and its default artifact root is a folder nobody can write to.
- Loamz Data is given its address (`LOAMZ_DATA_MLFLOW_URL`) by the `data` role. `mlflow` runs before `data` in `site.yml`.

## Looking after it

- **Clean-up:** `mlflow-gc.timer`, weekly, runs `mlflow gc --older-than 30d` (`loamz_mlflow_gc_older_than`). The gateway only marks runs and experiments deleted; this removes them for good. It removes metadata. The files are the gateway's, which removes them when the run is deleted.
- **Backup:** the nightly dump (`loamz-data-backup`) includes `mlflow-<time>.dump` beside `data` and `keycloak`; WAL archiving covers it too. Restore: `pg_restore --no-owner --dbname mlflow <dump>` into an empty `mlflow` database, then `systemctl restart mlflow`. The weekly restore check proves the `data` dump only.
- **Upgrade:** change `loamz_mlflow_version` and run the playbook. The service runs `mlflow db upgrade` before it starts. Prove the new version against the gateway first (`scripts/compute-smoke.py` in loamz-data).

## The bucket: abort half-finished uploads

Uploads that never finish keep their parts, and they are billed. The bucket is not made by this repo, so set this once on it (R2, RustFS or S3):

```
aws s3api put-bucket-lifecycle-configuration --bucket loamz-data \
  --endpoint-url <bucket endpoint> \
  --lifecycle-configuration file://roles/mlflow/files/bucket-lifecycle.json
```

The rule aborts incomplete multipart uploads one day after they start. (The gateway also sweeps its own unfinished uploads after 15 minutes.)

## Check it

```
systemctl status mlflow mlflow-gc.timer
curl -fsS http://127.0.0.1:5000/version
ss -tln 'sport = :5000'            # only 127.0.0.1
```
