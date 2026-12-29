# ------------------------------------------------------------------------------
# File        : ctlabs-ansible/roles/ctlabs_decepticon/tests/test_ctlabs_decepticon.py
# Description : pytest tests for ctlabs_decepticon role
# ------------------------------------------------------------------------------

import json
import os
import subprocess
import tempfile

import yaml
from jinja2 import Environment, FileSystemLoader

ROLE_TEMPLATES = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "templates"))


def _jinja_env():
    env = Environment(loader=FileSystemLoader(ROLE_TEMPLATES))
    env.filters["dirname"] = os.path.dirname
    return env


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
        "templates/profile_decepticon.sh.j2",
        "templates/docker_podman_shim.sh.j2",
        "templates/registries.conf.j2",
        "templates/env.j2",
    ]
    for f in files:
        path = os.path.join(role_dir, f)
        assert os.path.isfile(path), f"Missing required file: {f}"


def test_playbook_syntax_check(role_dir):
    playbook = os.path.join(role_dir, "tests", "test_decepticon.yml")
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", playbook],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Syntax check failed:\n{result.stderr}"


def test_defaults_structure(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        data = yaml.safe_load(f)

    assert "decepticon" in data["versions"]
    assert "compose" in data["versions"]

    role_cfg = data["ctlabs_decepticon"]
    assert role_cfg["virtype"] == ["kvm", "vmware", "google"]
    for expected_os in [
        "debian12",
        "debian13",
        "ubuntu22",
        "ubuntu24",
        "kali2025",
        "kali2026",
        "parrot6",
        "parrot7",
        "centos9",
        "redhat9",
    ]:
        assert expected_os in role_cfg["os"]

    cfg = role_cfg["defaults"]["config"]
    assert cfg["home"] == "/opt/decepticon"
    assert cfg["runtime"] == "podman"
    assert "podman" in cfg["runtime_supported"]
    assert cfg["channel"] == "latest"
    assert cfg["pull_images"] is False
    assert cfg["pull_profiles"] == ["cli"]
    assert cfg["env"] == {}

    debian_pkgs = [p["name"] for p in role_cfg["defaults"]["pkgs"]["debian"]]
    redhat_pkgs = [p["name"] for p in role_cfg["defaults"]["pkgs"]["redhat"]]
    assert "podman" in debian_pkgs
    assert "podman-compose" in debian_pkgs
    assert "podman" in redhat_pkgs


def test_facts_template_defaults_only():
    tpl = _jinja_env().get_template("facts.json.j2")
    rendered = json.loads(tpl.render(ctlabs_role_facts={}))
    assert rendered == {"runtime": "podman"}


def test_facts_template_full_options():
    tpl = _jinja_env().get_template("facts.json.j2")
    facts_in = {
        "runtime": "podman",
        "home": "/srv/decepticon",
        "channel": "stable",
        "pull_images": True,
        "pull_profiles": ["cli", "web"],
        "env": {
            "OLLAMA_API_BASE": "http://host.docker.internal:11434",
            "DECEPTICON_STACK_NAME": "lab1",
        },
    }
    rendered = json.loads(tpl.render(ctlabs_role_facts=facts_in))
    assert rendered == facts_in


def test_facts_template_string_bool_coercion():
    tpl = _jinja_env().get_template("facts.json.j2")
    rendered = json.loads(tpl.render(ctlabs_role_facts={"pull_images": "true"}))
    assert rendered["pull_images"] is True


def test_profile_template(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        data = yaml.safe_load(f)

    tpl = _jinja_env().get_template("profile_decepticon.sh.j2")
    rendered = tpl.render(
        ctlabs_decepticon=data["ctlabs_decepticon"],
        ctlabs_decepticon_home="/opt/decepticon",
        ctlabs_decepticon_runtime="podman",
        ctlabs_decepticon_channel="latest",
    )
    assert "export COLORTERM=truecolor" in rendered
    assert "export TERM=xterm-256color" in rendered
    assert 'export DECEPTICON_HOME="/opt/decepticon"' in rendered
    assert 'export DECEPTICON_CHANNEL="latest"' in rendered
    assert "DECEPTICON_CONTAINER_RUNTIME" not in rendered
    assert "/run/podman/podman.sock" in rendered
    assert "/usr/local/bin" in rendered

    rendered_docker = tpl.render(
        ctlabs_decepticon=data["ctlabs_decepticon"],
        ctlabs_decepticon_home="/opt/decepticon",
        ctlabs_decepticon_runtime="docker",
        ctlabs_decepticon_channel="latest",
    )
    assert 'export DECEPTICON_CONTAINER_RUNTIME="docker"' in rendered_docker


def test_docker_podman_shim_template(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        data = yaml.safe_load(f)

    tpl = _jinja_env().get_template("docker_podman_shim.sh.j2")
    rendered = tpl.render(ctlabs_decepticon=data["ctlabs_decepticon"])
    assert "exec /usr/local/bin/docker-compose" in rendered
    assert "{{.ServerVersion}}" in rendered
    assert "{{.Version.Version}}" in rendered
    assert "exec /usr/bin/podman" in rendered


def test_registries_template(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        data = yaml.safe_load(f)

    tpl = _jinja_env().get_template("registries.conf.j2")
    rendered = tpl.render(ctlabs_decepticon=data["ctlabs_decepticon"])
    assert 'unqualified-search-registries = ["docker.io"]' in rendered
    assert 'short-name-mode = "permissive"' in rendered


def test_env_template_injects_defaults_and_sorts():
    tpl = _jinja_env().get_template("env.j2")
    rendered = tpl.render(
        ctlabs_decepticon_home="/opt/decepticon",
        ctlabs_decepticon_channel="stable",
        ctlabs_decepticon_env={
            "OLLAMA_MODEL": "qwen2.5:32b",
            "ANTHROPIC_API_KEY": "sk-test",
        },
    )
    lines = [l for l in rendered.splitlines() if l and not l.startswith("#")]
    assert lines == [
        "DECEPTICON_HOME=/opt/decepticon",
        "DECEPTICON_CHANNEL=stable",
        "ANTHROPIC_API_KEY=sk-test",
        "OLLAMA_MODEL=qwen2.5:32b",
    ]


def test_env_template_respects_explicit_home_and_channel():
    tpl = _jinja_env().get_template("env.j2")
    rendered = tpl.render(
        ctlabs_decepticon_home="/opt/decepticon",
        ctlabs_decepticon_channel="latest",
        ctlabs_decepticon_env={
            "DECEPTICON_HOME": "/custom/home",
            "DECEPTICON_CHANNEL": "stable",
        },
    )
    lines = [l for l in rendered.splitlines() if l and not l.startswith("#")]
    assert lines == [
        "DECEPTICON_CHANNEL=stable",
        "DECEPTICON_HOME=/custom/home",
    ]


def test_checksum_parse_tasks_real_ansible(role_dir):
    with open(os.path.join(role_dir, "tasks", "package.yml")) as f:
        pkg_tasks = yaml.safe_load(f)
    with open(os.path.join(role_dir, "tasks", "config.yml")) as f:
        cfg_tasks = yaml.safe_load(f)

    install_block = next(
        t["block"] for t in pkg_tasks if t["name"] == "ctlabs_decepticon.tasks.package.decepticon.install"
    )
    bin_parse_task = next(
        t for t in install_block if t["name"] == "ctlabs_decepticon.tasks.package.decepticon.checksum.parse"
    )
    cfg_parse_task = next(
        t for t in cfg_tasks if t["name"] == "ctlabs_decepticon.tasks.config.checksums.parse"
    )

    playbook = [
        {
            "name": "verify checksum parse tasks",
            "hosts": "localhost",
            "connection": "local",
            "gather_facts": False,
            "vars": {
                "ctlabs_decepticon_checksums": {
                    "content": (
                        "d041d03e9beab58b4e6a4e3ec53d8424564af68f6087af82eeb581b364e906ab  decepticon-darwin-amd64\n"
                        "0916498688d10eafd751d1a11a4c153fe01c056c3945d607c06c8e6c6dfd7f93  decepticon-linux-amd64\n"
                        "67bb96929ffd2268c8a797fc7508924412479cf199b4c9b910998ca8ae404b60  decepticon-linux-arm64\n"
                    )
                },
                "ctlabs_decepticon_config_checksums": {
                    "content": (
                        "37c9cf130b37dba4af6fccf8443a8985c51b85e566fff3f79cce466e89ebc394  docker-compose.yml\n"
                        "2677aee2e7f8763047f011986b30ba1f13a540334b73dae14be8a1d0b3ee817b  config/litellm.yaml\n"
                        "e1e897e05413c79d367a7a40032e0ddc0c98b0bd2fe3f487dc6488e3cca05968  .env.example\n"
                    )
                },
            },
            "tasks": [
                bin_parse_task,
                cfg_parse_task,
                {
                    "name": "assert parsed checksum maps",
                    "assert": {
                        "that": [
                            "ctlabs_decepticon_checksum_map['decepticon-linux-amd64'] == '0916498688d10eafd751d1a11a4c153fe01c056c3945d607c06c8e6c6dfd7f93'",
                            "ctlabs_decepticon_checksum_map['decepticon-linux-arm64'] == '67bb96929ffd2268c8a797fc7508924412479cf199b4c9b910998ca8ae404b60'",
                            "ctlabs_decepticon_config_sha256['docker-compose.yml'] == '37c9cf130b37dba4af6fccf8443a8985c51b85e566fff3f79cce466e89ebc394'",
                            "ctlabs_decepticon_config_sha256['config/litellm.yaml'] == '2677aee2e7f8763047f011986b30ba1f13a540334b73dae14be8a1d0b3ee817b'",
                            "ctlabs_decepticon_config_sha256['.env.example'] == 'e1e897e05413c79d367a7a40032e0ddc0c98b0bd2fe3f487dc6488e3cca05968'",
                        ]
                    },
                },
            ],
        }
    ]

    with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as tf:
        yaml.safe_dump(playbook, tf)
        pb_path = tf.name
    try:
        result = subprocess.run(
            ["ansible-playbook", pb_path],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Checksum parse run failed:\n{result.stdout}\n{result.stderr}"
    finally:
        os.unlink(pb_path)
