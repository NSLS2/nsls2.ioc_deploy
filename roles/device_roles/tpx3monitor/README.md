# tpx3monitor

Deploys a Python caproto IOC for monitoring binary files produced by Serval.

The IOC is built from the main branch of [tpx3monitor](https://github.com/josephhanrahan/tpx3monitor).

## Example Configuration

Taken from
[`examples/tpx3monitor-01/config.yml`](examples/tpx3monitor-01/config.yml):

```yaml
tpx3monitor-01:
  type: "tpx3monitor"
  pixi_executable_path: "pixi"
  environment:
    PREFIX: "XF:31ID1-ES{TPX3MONITOR:01}"
    ENGINEER: "C. Engineer"
```

## Settings

| Setting                     | Required | Default  | Description                                                                              |
| --------------------------- | -------- | -------- | ---------------------------------------------------------------------------------------- |
| `type`                      | Yes      | -        | Must be `tpx3monitor`.                                                                   |
| `pixi_executable_path`      | No       | `pixi`   | Path to the `pixi` executable used to create the environment and run the IOC.            |
| `python_version`            | No       | `>=3.11` | Python version constraint passed to `pixi add python<version>`.                          |
| `environment.PREFIX`        | Yes      | -        | PV prefix passed to the IOC as `--prefix`.                                               |
| `environment.ENGINEER`      | No       | -        | Name of the responsible engineer.                                                        |

## Notes

- Uses a custom `st.cmd` (bash script) instead of the standard EPICS startup
  script; it exports `EPICS_CA_AUTO_ADDR_LIST=NO`,
  `EPICS_CAS_AUTO_BEACON_ADDR_LIST=NO`, and sets
  `EPICS_CA_ADDR_LIST`/`EPICS_CAS_BEACON_ADDR_LIST` to the host's EPICS
  interface broadcast address.
- Initializes a Pixi project in the IOC directory if no `pixi.toml` exists.
- Installs `tpx3monitor` from the `main` branch on Github and updates it
  on each deployment.
