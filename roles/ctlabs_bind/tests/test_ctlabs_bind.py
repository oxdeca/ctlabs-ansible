# ------------------------------------------------------------------------------
# File        : ctlabs-ansible/roles/ctlabs_bind/tests/test_ctlabs_bind.py
# Description : pytest tests for ctlabs_bind role
# ------------------------------------------------------------------------------

import json
import os
import subprocess

import yaml
from jinja2 import Environment, FileSystemLoader


def _env(role_dir):
    env = Environment(loader=FileSystemLoader(os.path.join(role_dir, "templates")))
    env.filters["to_json"] = json.dumps
    env.filters["to_nice_json"] = lambda v, indent=2: json.dumps(v, indent=indent)
    env.filters["combine"] = lambda a, b: {**a, **b}
    env.filters["unique"] = lambda seq: list(seq)
    return env


def _defaults(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        return yaml.safe_load(f)["ctlabs_bind"]


def test_playbook_syntax_check(role_dir):
    playbook = os.path.join(role_dir, "tests", "test_bind.yml")
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", playbook],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Syntax check failed:\n{result.stderr}"


def test_facts_allow_query_omitted_by_default(role_dir):
    out = _env(role_dir).get_template("facts.json.j2").render(
        ctlabs_role_facts={"type": "master", "zones": [{"name": "ctlabs.internal"}]},
        play_setup={},
    )
    data = json.loads(out)
    assert "allow_query" not in data


def test_facts_allow_query_forwarded_when_defined(role_dir):
    acl = ["localhost", "192.168.0.0/16", "10.8.0.0/16"]
    out = _env(role_dir).get_template("facts.json.j2").render(
        ctlabs_role_facts={
            "type": "master",
            "zones": [{"name": "ctlabs.internal"}],
            "allow_query": acl,
        },
        play_setup={},
    )
    data = json.loads(out)
    assert data["allow_query"] == acl


def test_named_conf_allow_query_default_and_override(role_dir):
    defaults = _defaults(role_dir)
    env = _env(role_dir)
    base_ctx = {
        "ctlabs_bind": defaults,
        "ctg_os_family": "redhat",
        "ansible_default_ipv4": {"address": "192.168.10.11"},
        "ctg_facts": {"ctlabs_bind": {"type": "master", "slaves": [], "masters": []}},
        "ctlabs_bind_zones": [{"name": "ctlabs.internal"}],
    }

    for tmpl in ("master.named.conf.j2", "slave.named.conf.j2"):
        default_out = env.get_template(tmpl).render(**base_ctx)
        assert "allow-query             { localhost; 192.168.0.0/16; };" in default_out

        override_out = env.get_template(tmpl).render(
            **base_ctx,
            ctlabs_bind_allow_query=["localhost", "192.168.0.0/16", "10.8.0.0/16"],
        )
        assert "allow-query             { localhost; 192.168.0.0/16; 10.8.0.0/16; };" in override_out
