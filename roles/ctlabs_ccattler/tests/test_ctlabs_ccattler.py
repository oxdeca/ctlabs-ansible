# ------------------------------------------------------------------------------
# File        : ctlabs-ansible/roles/ctlabs_ccattler/tests/test_ctlabs_ccattler.py
# Description : pytest tests for ctlabs_ccattler role
# ------------------------------------------------------------------------------

import json
import os
import subprocess

import yaml
from jinja2 import Environment, FileSystemLoader

ROLE_TEMPLATES = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "templates"))


def _facts_env():
    return Environment(loader=FileSystemLoader(ROLE_TEMPLATES))


def test_files_exist(role_dir):
    files = [
        "README.md",
        "defaults/main.yml",
        "handlers/main.yml",
        "tasks/main.yml",
        "tasks/facts.yml",
        "tasks/precheck.yml",
        "tasks/package.yml",
        "tasks/config.yml",
        "tasks/service.yml",
        "templates/facts.json.j2",
    ]
    for f in files:
        path = os.path.join(role_dir, f)
        assert os.path.isfile(path), f"Missing required file: {f}"


def test_playbook_syntax_check(role_dir):
    playbook = os.path.join(role_dir, "tests", "test_ccattler.yml")
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", playbook],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Syntax check failed:\n{result.stderr}"


def test_defaults_structure(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        data = yaml.safe_load(f)

    assert "ccattler" in data["versions"]
    assert "cni" in data["versions"]
    assert "etcd" in data["versions"]

    role_cfg = data["ctlabs_ccattler"]
    assert role_cfg["virtype"] == ["kvm"]
    assert "debian12" in role_cfg["os"]
    assert "centos9" in role_cfg["os"]
    assert role_cfg["defaults"]["config"]["role"] == "server"
    assert role_cfg["defaults"]["config"]["role_supported"] == ["server"]


def test_facts_template_defaults_only():
    tpl = _facts_env().get_template("facts.json.j2")
    rendered = json.loads(tpl.render(ctlabs_role_facts={}))
    assert rendered == {"role": "server"}


def test_facts_template_full_options():
    tpl = _facts_env().get_template("facts.json.j2")
    facts_in = {
        "role": "server",
        "node_id": "cca1",
        "advertise_address": "192.168.30.50",
        "cluster_cidr": "10.100.0.0/16",
        "vip_cidr": "10.101.0.0/16",
        "storage_backend": "local",
        "storage_dir": "/var/lib/cca/volumes",
        "proxy": {
            "enabled": True,
            "port": 80,
            "tls_port": 443,
        },
    }
    rendered = json.loads(tpl.render(ctlabs_role_facts=facts_in))
    assert rendered == facts_in
