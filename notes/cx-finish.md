# Agents worker units and load test

`agents-split.yml` is an opt-in play for the existing Agents role. It keeps the API at port 8000 with the gateway, admin and tools roles, and runs runtime and jobs on port 8001. Both units restart on failure, cap memory, and check their loopback health endpoint at startup. Both use the existing protected settings file. Put `agents_redis_url` in the encrypted deployment variables and keep `agents_split_workers: true` in inventory for subsequent site runs.

Existing files changed are `roles/agents/tasks/main.yml`, `roles/agents/handlers/main.yml`, and the service and settings templates under `roles/agents/templates/`. The work was committed in a separate worktree from deploy main. The lead's uncommitted files were left in place.

`scripts/load-test.py` measures per-operation pipeline listing, workflow listing, and workflow admission. It pins a published workflow version after checking that it contains only set and branch steps. It takes one token and simulates concurrent clients for that identity.

Local verification output:

```text
playbook: agents-split.yml
"msg": "All assertions passed"
localhost : ok=1 changed=0 unreachable=0 failed=0 skipped=0 rescued=0 ignored=0
Load-test fixture passed: 12 operations, pinned version
```

The play was not applied to a server. Service startup, health over systemd, production resource use and latency remain unverified. The runtime currently holds request authority in the memory of the submitting process. Before a split deployment accepts user-authorized jobs, the worker needs a secure way to recover the same authority. Redis connects the event bus and does not transfer authority.
