# Rollback Deployment

A role for quickly rolling back an IOC deployment that had unintended
consequences.

The `deploy_ioc` role tracks each IOC directory in git and commits the changes
from every deployment. This role restores the IOC directory's tracked files to
an earlier commit and records that as a new `Rollback ...` commit, so history is
preserved and a rollback can itself be rolled back.

## Variables

| Variable                                 | Default                                     | Description                                                                                     |
| ---------------------------------------- | ------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `rollback_deployment_ioc_name`           | _(required)_                                | Name of the IOC to roll back.                                                                   |
| `rollback_deployment_num_rollback_steps` | `1`                                         | Number of commits (deployments or earlier rollbacks) to roll back.                              |
| `rollback_deployment_restart_ioc`        | `false`                                     | Restart the IOC via `manage_iocs` after rolling back.                                           |
| `rollback_deployment_base_dir`           | `/epics`                                    | Base directory for IOC deployments.                                                             |
| `rollback_deployment_iocs_dir`           | `{{ rollback_deployment_base_dir }}/iocs`   | Directory containing all IOCs.                                                                  |
| `rollback_deployment_ioc_dir`            | `{{ rollback_deployment_iocs_dir }}/<name>` | Directory of the IOC being rolled back.                                                         |
| `rollback_deployment_git_user_name`      | `nsls2.ioc_deploy`                          | Author name for the rollback commit.                                                            |
| `rollback_deployment_git_user_email`     | `<softioc user>@<inventory hostname>`       | Author email for the rollback commit.                                                           |

`host_config.softioc_user` and `host_config.softioc_group` must also be
defined. Git commands run as the softioc user.

## Notes

- The rollback refuses to run if the IOC directory has uncommitted changes.
- Each deployment may create a `Snapshot ...` commit (capturing manual changes
  made before the deployment) followed by a `Deploy ...` commit, and each counts
  as one step. Rolling back one step after a deployment restores the state the
  IOC was in right before that deployment, including any manual changes.
- Git does not track group permissions or ACLs. Files and directories
  restored by the rollback are given group write permission again (matching the
  deployed `0664`/`0775` modes), and the `deploy_ioc` ownership and ACL policy
  is reapplied to the IOC directory, before the IOC is restarted.
- Only files tracked by git are rolled back. Ignored paths (autosave `save/`
  files, logs, `.pixi/`, `venv/`, `conda-envs/`, build output) are left as-is,
  so Python environments may need to be rebuilt by redeploying if a rollback
  changes `pixi.toml`/`pixi.lock`.
- Modules under `/epics/modules` are not touched; rolled-back startup files
  will point at whichever module versions they referenced.
- Unless `rollback_deployment_restart_ioc` is `true`, the running IOC keeps
  using the old files until it is restarted.
