# ------------------------------------------------------------------------------
# File        : ctlabs-ansible/roles/ctlabs_dnsmasq/tests/test_ctlabs_dnsmasq.py
# Description : pytest tests for ctlabs_dnsmasq role
# ------------------------------------------------------------------------------

import json
import os
import subprocess

import yaml
from jinja2 import Environment, FileSystemLoader


def _env(role_dir):
    env = Environment(loader=FileSystemLoader(os.path.join(role_dir, "templates")))
    env.filters["bool"] = lambda v: v if isinstance(v, bool) else str(v).lower() in ("true", "1", "yes")
    return env


def _defaults(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        return yaml.safe_load(f)["ctlabs_dnsmasq"]


def test_playbook_syntax_check(role_dir):
    playbook = os.path.join(role_dir, "tests", "test_dnsmasq.yml")
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", playbook],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Syntax check failed:\n{result.stderr}"


def test_defaults_pkgs_defined_for_supported_families(role_dir):
    defaults = _defaults(role_dir)
    for family in ("debian", "redhat"):
        pkgs = defaults["defaults"]["pkgs"][family]
        assert any(p.get("name") == "dnsmasq" for p in pkgs)


def test_facts_emits_only_defined_keys(role_dir):
    env = _env(role_dir)
    empty = json.loads(
        env.get_template("facts.json.j2").render(
            ctlabs_role_facts={},
            play_setup={},
            inventory_hostname="gcp-gw",
        )
    )
    assert empty == {}

    out = json.loads(
        env.get_template("facts.json.j2").render(
            ctlabs_role_facts={
                "listen_addresses": ["127.0.0.1", "192.168.45.10"],
                "servers": [
                    "169.254.169.254",
                    {"domain": "ctlabs.internal", "servers": ["192.168.10.11", "192.168.20.11"]},
                ],
            },
            play_setup={},
            inventory_hostname="gcp-gw",
        )
    )
    assert out == {
        "listen_addresses": ["127.0.0.1", "192.168.45.10"],
        "servers": [
            "169.254.169.254",
            {"domain": "ctlabs.internal", "servers": ["192.168.10.11", "192.168.20.11"]},
        ],
    }


def test_conf_template_renders_split_dns(role_dir):
    defaults = _defaults(role_dir)
    out = _env(role_dir).get_template("ctlabs.conf.j2").render(
        ctlabs_dnsmasq=defaults,
        ctlabs_dnsmasq_listen_addresses=["127.0.0.1", "192.168.45.10"],
        ctlabs_dnsmasq_servers=[
            "169.254.169.254",
            {"domain": "ctlabs.internal", "servers": ["192.168.10.11", "192.168.20.11"]},
            {"domain": "svc.ctlabs.internal", "server": "192.168.10.11"},
        ],
    )
    assert "port=53" in out
    assert "no-resolv" in out
    assert "bind-interfaces" in out
    assert "listen-address=127.0.0.1" in out
    assert "listen-address=192.168.45.10" in out
    assert "server=169.254.169.254" in out
    assert "server=/ctlabs.internal/192.168.10.11" in out
    assert "server=/ctlabs.internal/192.168.20.11" in out
    assert "server=/svc.ctlabs.internal/192.168.10.11" in out


def test_facts_task_writes_role_fact(role_dir):
    with open(os.path.join(role_dir, "tasks", "facts.yml")) as f:
        tasks = yaml.safe_load(f)
    assert len(tasks) == 1
    task = tasks[0]
    assert task["name"] == "ctlabs_dnsmasq.tasks.facts.write"
    assert task["template"]["src"] == "facts.json.j2"
    assert task["template"]["dest"] == "{{ ctg_facts_dir }}/ctlabs_dnsmasq.fact"
    assert "setup" in task["tags"]
    assert "ctlabs_dnsmasq.facts" in task["tags"]
