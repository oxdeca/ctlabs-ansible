# ------------------------------------------------------------------------------
# File        : ctlabs-ansible/roles/ctlabs_antigravity/tests/test_ctlabs_antigravity.py
# Description : pytest tests for ctlabs_antigravity role
# ------------------------------------------------------------------------------

import json
import os
import re
import subprocess
import yaml
from jinja2 import Environment, FileSystemLoader


def _combine(a, b, recursive=False):
    out = dict(a)
    for k, v in (b or {}).items():
        if recursive and isinstance(out.get(k), dict) and isinstance(v, dict):
            out[k] = _combine(out[k], v, recursive=True)
        else:
            out[k] = v
    return out


def _jinja_env(role_dir):
    env = Environment(loader=FileSystemLoader(os.path.join(role_dir, "templates")))
    env.filters["to_json"] = json.dumps
    env.filters["to_nice_json"] = lambda v, indent=2: json.dumps(v, indent=indent)
    env.filters["bool"] = bool
    env.filters["combine"] = _combine
    return env


def _load_defaults(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        return yaml.safe_load(f)


def test_template_existence(role_dir):
    files = [
        "tasks/main.yml",
        "tasks/precheck.yml",
        "tasks/package.yml",
        "tasks/config.yml",
        "tasks/service.yml",
        "tasks/facts.yml",
        "defaults/main.yml",
        "handlers/main.yml",
        "templates/profile_agy.sh.j2",
        "templates/settings.json.j2",
        "templates/project.json.j2",
        "templates/facts.json.j2",
    ]
    for f in files:
        path = os.path.join(role_dir, f)
        assert os.path.isfile(path), f"Missing required file: {f}"


def test_settings_template_disables_sandbox_and_sets_global_permissions(role_dir):
    defaults = _load_defaults(role_dir)["ctlabs_antigravity"]["defaults"]["config"]
    env = _jinja_env(role_dir)
    rendered = env.get_template("settings.json.j2").render(
        ctlabs_antigravity_settings=defaults["settings"],
        ctlabs_antigravity_trusted_workspaces=[
            "/root/ctlabs-ai/agents/ansible",
            "/root/ctlabs-ai/agents/ctlabs",
        ],
    )
    data = json.loads(rendered)
    assert data["$schema"] == "https://antigravity.google/schemas/v1/settings.json"
    assert data["agentMode"] == "accept-edits"
    assert data["enableTerminalSandbox"] is False
    assert data["model"] == "Gemini 4 Hydrogen (Medium)"
    assert data["toolPermission"] == "request-review"
    assert data["trustedWorkspaces"] == [
        "/root/ctlabs-ai/agents/ansible",
        "/root/ctlabs-ai/agents/ctlabs",
    ]
    assert data["permissions"] == {"allow": ["command(*)"]}


def test_project_template_sets_project_permissions(role_dir):
    defaults = _load_defaults(role_dir)["ctlabs_antigravity"]["defaults"]["config"]
    env = _jinja_env(role_dir)
    rendered = env.get_template("project.json.j2").render(
        ctlabs_antigravity_project=defaults["project"],
    )
    data = json.loads(rendered)
    assert data["id"] == "default-cli-project"
    assert data["name"] == "CLI Project"
    assert data["projectResources"] == {}
    assert data["permissionGrants"] == {
        "permissionGrants": {
            "allow": ["read_file(*)", "write_file(*)"],
        }
    }


def test_facts_template_defaults_and_overrides(role_dir):
    defaults_doc = _load_defaults(role_dir)
    env = _jinja_env(role_dir)

    # Default render (no ctlabs_role_facts)
    base = json.loads(
        env.get_template("facts.json.j2").render(
            ctlabs_antigravity=defaults_doc["ctlabs_antigravity"],
        )
    )
    assert base["settings"]["agent_mode"] == "accept-edits"
    assert base["settings"]["enable_terminal_sandbox"] is False
    assert base["settings"]["model"] == "Gemini 4 Hydrogen (Medium)"
    assert base["settings"]["trusted_workspaces"] == ["/root/ctlabs-ai/agents/*"]
    assert base["settings"]["permissions"]["allow"] == ["command(*)"]
    assert base["project"]["permissions"]["allow"] == ["read_file(*)", "write_file(*)"]

    # Override render
    override = json.loads(
        env.get_template("facts.json.j2").render(
            ctlabs_antigravity=defaults_doc["ctlabs_antigravity"],
            ctlabs_role_facts={
                "settings": {
                    "agent_mode": "",
                    "model": "Gemini 4 Neon (High)",
                    "permissions": {"deny": ["command(rm -rf)"]},
                },
                "project": {
                    "permissions": {"allow": ["read_file(*)"]},
                },
            },
        )
    )
    assert override["settings"]["agent_mode"] == ""
    assert override["settings"]["enable_terminal_sandbox"] is False
    assert override["settings"]["model"] == "Gemini 4 Neon (High)"
    assert override["settings"]["permissions"]["allow"] == ["command(*)"]
    assert override["settings"]["permissions"]["deny"] == ["command(rm -rf)"]
    assert override["project"]["permissions"]["allow"] == ["read_file(*)"]


def test_trusted_workspaces_glob_regex_in_config(role_dir):
    with open(os.path.join(role_dir, "tasks", "config.yml")) as f:
        tasks = yaml.safe_load(f)
    init_task = next(
        t for t in tasks if t["name"] == "ctlabs_antigravity.tasks.config.trusted_workspaces.init"
    )
    expr = init_task["set_fact"]["ctlabs_antigravity_trusted_workspaces_globs"]
    match_pat = re.search(r"select\('match',\s*'([^']+)'\)", expr).group(1)
    repl_pat = re.search(r"regex_replace',\s*'([^']+)'", expr).group(1)

    sample = ["/root/ctlabs-ai/agents/*", "/root/other"]
    globs = [re.sub(repl_pat, "", p) for p in sample if re.match(match_pat, p)]
    literals = [p for p in sample if not re.match(match_pat, p)]
    assert globs == ["/root/ctlabs-ai/agents"]
    assert literals == ["/root/other"]


def test_syntax_check(role_dir):
    playbook = os.path.join(role_dir, "tests", "test_antigravity.yml")
    env = os.environ.copy()
    env["ANSIBLE_ROLES_PATH"] = os.path.dirname(role_dir)
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", playbook],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"Syntax check failed:\n{result.stderr}"
