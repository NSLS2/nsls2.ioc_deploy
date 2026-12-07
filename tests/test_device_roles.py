from pathlib import Path

import pytest
import yaml

DEVICE_ROLES_PATH = Path("roles/device_roles")

DEVICE_ROLES = [role.stem for role in DEVICE_ROLES_PATH.iterdir() if role.is_dir()]


@pytest.mark.parametrize("device_role", DEVICE_ROLES)
def test_ensure_var_file_for_device_role_exists(device_role):
    var_file_path = Path("roles/deploy_ioc/vars") / f"{device_role}.yml"
    assert var_file_path.exists(), f"Vars file {var_file_path} not found"


@pytest.mark.parametrize("device_role", DEVICE_ROLES)
def test_every_device_role_has_a_readme(device_role):
    device_role_path = DEVICE_ROLES_PATH / device_role
    readme_path = device_role_path / "README.md"
    assert readme_path.exists(), f"README.md not found for device role: {device_role}"


# Device types whose IOC comes from a compiled module but that resolve no IOC
# template root: st.cmd then falls back to /usr/lib64/epics, where a compiled
# module's binary is not, so the IOC cannot start ("bad interpreter"). Known on
# 2026-12-07; strict, so a fix fails here until its entry is removed.
KNOWN_MISSING_TEMPLATE_ROOT = {
    "adgermanium",
    "adprosilica",
    "bltiming",
    "etherip",
    "i400",
    "i404",
    "lakeshore331",
    "lakeshore336",
    "mrftiming",
    "pi-e621",
    "zebra",
}

DEPLOY_IOC_VARS_PATH = Path("roles/deploy_ioc/vars")
INSTALL_MODULE_VARS_PATH = Path("roles/install_module/vars")


def _compiled_module_types():
    for type_vars in sorted(DEPLOY_IOC_VARS_PATH.glob("*.yml")):
        if type_vars.name == "main.yml":
            continue
        type_config = yaml.safe_load(type_vars.read_text()) or {}
        module = type_config.get("deploy_ioc_required_module")
        if module:
            marks = (
                [pytest.mark.xfail(strict=True, reason="known missing template root")]
                if type_vars.stem in KNOWN_MISSING_TEMPLATE_ROOT
                else []
            )
            yield pytest.param(
                type_vars.stem, type_config, module, marks=marks, id=type_vars.stem
            )


@pytest.mark.parametrize(
    "device_type, type_config, module", list(_compiled_module_types())
)
def test_compiled_module_ioc_has_a_template_root(device_type, type_config, module):
    module_config = (
        yaml.safe_load((INSTALL_MODULE_VARS_PATH / f"{module}.yml").read_text()) or {}
    ).get(module, {})
    assert (
        "deploy_ioc_template_root_path" in type_config
        or "ioc_template_root_path" in module_config
    ), (
        f"{device_type}: module {module} sets no ioc_template_root_path and the "
        "type sets no deploy_ioc_template_root_path, so st.cmd falls back to "
        "/usr/lib64/epics"
    )


@pytest.mark.parametrize("device_role", DEVICE_ROLES)
def test_udev_rules_are_guarded_for_hosts_without_udev(device_role):
    for tasks_file in (DEVICE_ROLES_PATH / device_role / "tasks").glob("*.yml"):
        for task in yaml.safe_load(tasks_file.read_text()) or []:
            dest = str(
                (
                    task.get("ansible.builtin.template")
                    or task.get("ansible.builtin.copy")
                    or {}
                ).get("dest", "")
            )
            if dest.startswith("/etc/udev"):
                assert "when" in task, (
                    f"{device_role}: '{task.get('name')}' writes {dest} unguarded"
                )
