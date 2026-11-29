# Airflow (pipelines)

The Airflow behind Loamz Data's pipelines (`roles/airflow`, Loamz Data proposal 0014). People never reach it, and the console does not show its pages: the
Data server asks its API for what the console shows (runs, steps, state), with a short token for the person on every request, and Airflow's own
access manager (`loamz_airflow.auth_manager`) believes nothing else. To look at Airflow's own screens while debugging, tunnel to `127.0.0.1:8095`
from the host.

- Three services (`airflow-api`, `airflow-scheduler`, `airflow-dag-processor`): Airflow 3.4.0 in `/opt/airflow`, pinned with its release's constraints
  file, on `127.0.0.1:8095` only (a check at deploy fails if it listens anywhere else), allowed to talk to this machine only. Caddy forwards nothing
  to it.
- Its own Postgres database `airflow`, owned by the system user `airflow`; no password (local socket).
- The Dag folder `/var/lib/airflow/dags` is the Data server's: it writes one YAML file per pipeline (structure only; what a step runs stays in the
  catalog), Airflow reads it. Nobody uploads Dags.
- Two keys, in OpenBao at `loamz-data/airflow` (`key`, `step_key`; 64 characters or more): `key` signs people's session and is Airflow's
  `[api_auth] jwt_secret`; `step_key` is the only credential Airflow's workers hold, and it can only ask the Data server to run a pipeline's steps.
  Supply real values in `group_vars.secrets`; the defaults are for development.
- Disabling it (`loamz_airflow_enabled: false`) leaves pipelines saying they are not set up.
- Upgrading Airflow: change `loamz_airflow_version`, then run `scripts/airflow-spike.sh` of Loamz Data first (the access manager answers for every
  route the pages use; a route it does not know is refused).
