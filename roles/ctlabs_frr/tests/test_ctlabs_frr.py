# ------------------------------------------------------------------------------
# File        : ctlabs-ansible/roles/ctlabs_frr/tests/test_ctlabs_frr.py
# Description : pytest tests for ctlabs_frr role (frr.conf.j2 rendering)
# ------------------------------------------------------------------------------

import os
import yaml
from jinja2 import Environment, FileSystemLoader


def render(role_dir, router):
    env = Environment(loader=FileSystemLoader(os.path.join(role_dir, "templates")))
    return env.get_template("frr.conf.j2").render(
        ctlabs_frr_daemons_profile="datacenter",
        ansible_nodename="ro1",
        ctg_facts={"ctlabs_frr": {"router": router}},
    )


def bgp(**kw):
    return {"bgp": {"local_asn": 65001, "local_ip": "10.0.0.1",
                    "remote_ip": "10.0.0.2", "remote_asn": 65045, **kw}}


def test_bgp_nets_address_family_balanced(role_dir):
    out = render(role_dir, bgp(nets=["192.168.10.0/24", "192.168.20.0/24"]))
    assert "  address-family ipv4 unicast" in out
    assert "  network 192.168.10.0/24" in out
    assert "  network 192.168.20.0/24" in out
    assert out.count("address-family ipv4 unicast") == out.count("exit-address-family") == 1


def test_bgp_without_nets_has_no_stray_exit_address_family(role_dir):
    # regression: neighbour-only BGP rendered a bare exit-address-family,
    # which vtysh rejects ("Unknown command: exit-address-family")
    for kw in ({}, {"nets": []}):
        out = render(role_dir, bgp(**kw))
        assert "neighbor 10.0.0.2 remote-as 65045" in out
        assert "address-family" not in out


def test_ospf_only_has_no_bgp(role_dir):
    out = render(role_dir, {"ospf": {"nets": ["192.168.10.0/24"]}})
    assert "router bgp" not in out
    assert "address-family" not in out
    assert "  network 192.168.10.0/24 area 0" in out


def test_defaults_pkgs_defined_for_supported_families(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        data = yaml.safe_load(f)
    pkgs = data["ctlabs_frr"]["defaults"]["pkgs"]
    for family in ("debian", "redhat"):
        assert isinstance(pkgs[family], list) and len(pkgs[family]) > 0
        assert any(p.get("name") == "frr" for p in pkgs[family])


def test_bgp_disables_network_import_check_by_default(role_dir):
    out = render(role_dir, bgp(nets=["192.168.45.0/24"]))
    assert "  no bgp network import-check" in out
    assert out.index("  no bgp network import-check") < out.index("  address-family ipv4 unicast")


def test_bgp_network_import_check_can_be_enabled(role_dir):
    out = render(role_dir, bgp(nets=["192.168.45.0/24"], network_import_check=True))
    assert "no bgp network import-check" not in out


def test_bgp_multiple_neighbors_list(role_dir):
    out = render(
        role_dir,
        {
            "bgp": {
                "local_asn": 65045,
                "local_ip": "192.168.45.10",
                "neighbors": [
                    {"remote_ip": "10.8.15.2", "remote_asn": 65001},
                    {"remote_ip": "10.8.16.2", "remote_asn": 65000},
                ],
                "nets": ["192.168.45.0/24"],
            }
        },
    )
    assert "  neighbor 10.8.15.2 remote-as 65001" in out
    assert "  neighbor 10.8.16.2 remote-as 65000" in out


def test_bgp_single_and_neighbors_deduplicates(role_dir):
    out = render(
        role_dir,
        bgp(
            neighbors=[
                {"remote_ip": "10.0.0.2", "remote_asn": 65045},
                {"remote_ip": "10.0.0.3", "remote_asn": 65046},
            ]
        ),
    )
    assert out.count("neighbor 10.0.0.2 remote-as 65045") == 1
    assert "  neighbor 10.0.0.3 remote-as 65046" in out


def test_ip_forwarding_enabled_by_default(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        defaults = yaml.safe_load(f)
    assert defaults["ctlabs_frr"]["defaults"]["config"]["forward"] is True

    with open(os.path.join(role_dir, "tasks", "config.yml")) as f:
        tasks = yaml.safe_load(f)
    sysctl_tasks = [t for t in tasks if "ansible.posix.sysctl" in t]
    assert len(sysctl_tasks) == 1
    task = sysctl_tasks[0]
    assert "ctg_virtype in ['google', 'kvm', 'vmware']" in task["when"]
    sysctl = task["ansible.posix.sysctl"]
    assert sysctl["name"] == "net.ipv4.ip_forward"
    assert sysctl["value"] == "1"
    assert sysctl["state"] == "present"


def test_nat_masquerade_defaults_and_task(role_dir):
    with open(os.path.join(role_dir, "defaults", "main.yml")) as f:
        defaults = yaml.safe_load(f)
    assert defaults["ctlabs_frr"]["defaults"]["config"]["nat"]["masquerade"] == []

    with open(os.path.join(role_dir, "tasks", "config.yml")) as f:
        tasks = yaml.safe_load(f)
    masq_tasks = [t for t in tasks if t["name"] == "ctlabs_frr.tasks.config.nat.masquerade"]
    assert len(masq_tasks) == 1
    task = masq_tasks[0]
    assert "ctg_virtype in ['google', 'kvm', 'vmware']" in task["when"]
    assert "MASQUERADE" in task["shell"]
    assert task["notify"] == "ctlabs_frr.handlers.iptables.save"
