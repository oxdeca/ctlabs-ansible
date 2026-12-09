<div align="center">

# CTLABS-ANSIBLE ⚙️

### Modular, Facts-Driven Ansible Automation for CTLABS Infrastructure, Networking, Kubernetes & Security

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Automation: Ansible](https://img.shields.io/badge/Automation-Ansible-red.svg)](https://www.ansible.com)
[![Roles: 92](https://img.shields.io/badge/Roles-92-orange.svg)](roles/)
[![Platforms: Linux%20%26%20Windows](https://img.shields.io/badge/Platforms-Linux%20%26%20Windows-lightgrey.svg)](inventories/group_vars/all/ctlabs.yml)
[![Testing: Pytest](https://img.shields.io/badge/Testing-Pytest-green.svg)](roles/conftest.py)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/oxdeca/ctlabs-ansible/pulls)

**ctlabs-ansible** is the automation backbone of [**CTLABS**](https://github.com/oxdeca/ctlabs). It ships **self-contained Ansible roles** and composable playbooks to provision everything from core DNS, PKI, BGP routing, and Site-to-Site VPNs to multi-node Kubernetes clusters, observability stacks, security tooling, and AI agent sandboxes.

**Declarative, idempotent, and ready to run from the CLI or directly inside the CTLABS In-Browser Automation IDE.**

</div>

---

## 📑 Table of Contents

- [Why ctlabs-ansible?](#-why-ctlabs-ansible)
- [Role Catalog](#-role-catalog)
- [Repository Layout](#-repository-layout)
- [Quick Start](#-quick-start)
- [Architecture & Conventions](#-architecture--conventions)
- [Testing](#-testing)
- [Contributing](#-contributing)
- [License](#-license)

---

## 💡 Why ctlabs-ansible?

### 1. Facts-Driven Multi-Host Orchestration
Instead of duplicating inventories or maintaining brittle host_vars trees, roles read their per-host personality from local facts (`ctg_facts` -> `/etc/ansible/facts.d/ctlabs_<role>.fact` on Linux, `C:/ProgramData/ansible/facts.d/ctlabs_<role>.ps1` on Windows). A single playbook run can configure a BIND master and slave, a Kubernetes control plane and workers, or primary and replica domain controllers simultaneously.

### 2. Heterogeneous Linux & Windows Over SSH
`ctlabs-ansible` targets RHEL/CentOS, Debian/Ubuntu, and Windows Server nodes uniformly over SSH (`ansible_shell_type=powershell` for Windows—no WinRM required), with unified `ctg_*` fact and OS abstraction in [`inventories/group_vars/all/ctlabs.yml`](inventories/group_vars/all/ctlabs.yml).

### 3. Built for Ephemeral & Production-Like Labs
Designed to pair with CTLABS's isolated `mgmt`, `data`, `transit`, and `edge` network planes:
* **Tag-Driven Partial Runs:** Target individual services or phases (`-t base`, `-t ca`, `-t frr,bind`, `-l host1`).
* **Controller-Staged Secrets & PKI:** Roles like `ctlabs_ca`, `ctlabs_ad`, `ctlabs_openvpn`, and `ctlabs_wireguard` generate and distribute certificates, keytabs, and tunnel keys idempotently from the controller.
* **Fast Execution:** Pipelining, SSH ControlPersist, and `ansible.posix.profile_tasks` enabled out of the box in [`ansible.cfg`](ansible.cfg).

---

## 📦 Role Catalog

92 modular roles under [`roles/`](roles/), organized by domain:

<details open>
<summary><strong>Core Infrastructure, Identity & PKI</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_base` | Base OS packages, users, sysctl, disks, and system defaults |
| `ctlabs_ca` | Internal Certificate Authority and controller-staged TLS certs |
| `ctlabs_bind` | Authoritative, slave, forward, and DDNS BIND DNS servers |
| `ctlabs_dnsmasq` | Lightweight DNS forwarder and split-DNS resolver |
| `ctlabs_chrony` | NTP time synchronization |
| `ctlabs_ad` | Windows Active Directory Domain Controllers, LDAPS, and keytabs |
| `ctlabs_smbadc` | Samba Active Directory Domain Controller |
| `ctlabs_slapd` | OpenLDAP server and GSSAPI/AD proxy |
| `ctlabs_sssd` | SSSD Linux identity and Kerberos/AD integration |
| `ctlabs_vault` | HashiCorp Vault bootstrap, PKI, JWT auth, and secrets |
| `ctlabs_openbao` | OpenBao secrets management |

</details>

<details>
<summary><strong>Networking, Routing & VPN</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_frr` | FRR BGP/OSPF routing, IP forwarding, and NAT masquerade |
| `ctlabs_haproxy` | High-availability TCP/HTTP load balancer |
| `ctlabs_nginx` | Nginx web server and TLS reverse proxy |
| `ctlabs_httpd` | Apache HTTP Server |
| `ctlabs_openvpn` | Multi-tunnel site-to-site OpenVPN |
| `ctlabs_wireguard` | Site-to-site WireGuard tunnels (`Table = off` for BGP) |
| `ctlabs_libreswan` | IPsec site-to-site VPN |

</details>

<details>
<summary><strong>Containers & Kubernetes</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_containerd` | containerd runtime |
| `ctlabs_docker` | Docker engine |
| `ctlabs_k3s` | Multi-node k3s clusters (Flannel or Cilium, Traefik/Envoy Gateway) |
| `ctlabs_k8s` | Upstream kubeadm Kubernetes clusters (Calico or Cilium) |
| `ctlabs_kind` | Kubernetes in Docker/Podman (`kind`) |
| `ctlabs_minikube` | Single-node Minikube clusters |
| `ctlabs_rke2` | RKE2 clusters with Cilium KPR, LB IPAM, and Gateway API |
| `ctlabs_helm` | Helm CLI and chart tooling |
| `ctlabs_argoapps` | Argo CD GitOps application bootstrapping |
| `ctlabs_chartmuseum` | Private Helm chart repository |
| `ctlabs_opa` | Open Policy Agent |

</details>

<details>
<summary><strong>Observability, Logging & Network Telemetry</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_prometheus` | Prometheus metrics server |
| `ctlabs_node_exporter` | Linux host metrics exporter |
| `ctlabs_blackbox_exporter` | HTTP/TCP/DNS/ICMP blackbox probing |
| `ctlabs_windows_exporter` | Windows host metrics exporter |
| `ctlabs_grafana` | Grafana dashboards and datasources |
| `ctlabs_loki` | Grafana Loki log aggregation |
| `ctlabs_promtail` | Promtail log shipper |
| `ctlabs_alloy` | Grafana Alloy telemetry collector |
| `ctlabs_mimir` | Grafana Mimir long-term metrics |
| `ctlabs_tempo` | Grafana Tempo distributed tracing |
| `ctlabs_icinga2` | Icinga 2 infrastructure monitoring |
| `ctlabs_syslog` | Centralized rsyslog |
| `ctlabs_goflow2` | NetFlow/sFlow/IPFIX collector |
| `ctlabs_hsflowd` | Host sFlow agent |
| `ctlabs_nfdump` | NetFlow capture and analysis tools |
| `ctlabs_elasticsearch` | Elasticsearch search and analytics engine |
| `ctlabs_kibana` | Kibana visualization UI |
| `ctlabs_filebeat` | Filebeat log shipper |
| `ctlabs_auditbeat` | Auditbeat host security shipper |

</details>

<details>
<summary><strong>Security & Auditing</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_wazuh` | Wazuh SIEM/XDR manager and agents |
| `ctlabs_aide` | AIDE file integrity monitoring |
| `ctlabs_auditd` | Linux kernel audit daemon |
| `ctlabs_burp` | Burp Suite security testing |
| `ctlabs_ghidra` | Ghidra reverse engineering suite |
| `ctlabs_zap` | OWASP ZAP web scanner |

</details>

<details>
<summary><strong>CI/CD, GitOps & Automation</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_gitea` | Self-hosted Gitea Git service |
| `ctlabs_jenkins` | Jenkins automation server |
| `ctlabs_atlantis` | Terraform pull-request automation |
| `ctlabs_rundeck` | Rundeck job scheduler and runbook automation |
| `ctlabs_semaphore_ui` | Semaphore Ansible UI |
| `ctlabs_foreman` | Foreman lifecycle management |

</details>

<details>
<summary><strong>Databases, Messaging, Storage & Search</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_postgresql` | PostgreSQL database server |
| `ctlabs_mariadb` | MariaDB database server |
| `ctlabs_redis` | Redis in-memory store |
| `ctlabs_kafka` | Apache Kafka event streaming |
| `ctlabs_juicefs` | JuiceFS distributed filesystem |
| `ctlabs_meilisearch` | Meilisearch search engine |
| `ctlabs_manticore` | Manticore Search |
| `ctlabs_tika` | Apache Tika content extraction |

</details>

<details>
<summary><strong>Mail & Archiving</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_postfix` | Postfix MTA |
| `ctlabs_dkim` | DKIM mail signing |
| `ctlabs_opendkim` | OpenDKIM milter |
| `ctlabs_mailpiler` | Mailpiler email archiving |
| `ctlabs_openarchiver` | OpenArchiver mail archiving |

</details>

<details>
<summary><strong>Applications, Dev & AI Agents</strong></summary>

| Role | Purpose |
|---|---|
| `ctlabs_netbox` | NetBox IPAM/DCIM with Gunicorn, Apache, LDAP, and backups |
| `ctlabs_airflow` | Apache Airflow workflow orchestration |
| `ctlabs_jupyter` | Jupyter notebook server |
| `ctlabs_guacamole` | Apache Guacamole clientless remote desktop gateway |
| `ctlabs_xrdp` | XRDP remote desktop server |
| `ctlabs_gotify` | Gotify push notification server |
| `ctlabs_asciinema` | Asciinema terminal recorder/server |
| `ctlabs_php` | PHP runtime |
| `ctlabs_fpm` | PHP-FPM process manager |
| `ctlabs_tomcat` | Apache Tomcat servlet container |
| `ctlabs_bacula` | Bacula network backup |
| `ctlabs_antigravity` | Antigravity CLI and workspace permissions |
| `ctlabs_claude` | Claude CLI tooling |
| `ctlabs_gemini_cli` | Gemini CLI tooling |
| `ctlabs_opencode` | OpenCode CLI tooling |
| `ctlabs_openclaw` | OpenClaw agent tooling |
| `ctlabs_hermes` | Hermes agent tooling |
| `ctlabs_graphify` | Graphify tooling |
| `ctlabs_picode` | Picode tooling |

</details>

---

## 📁 Repository Layout

```text
ctlabs-ansible/
├── ansible.cfg                        # Pipelining, SSH args, profile_tasks, roles_path
├── inventories/
│   ├── group_vars/all/ctlabs.yml      # Global ctg_* abstractions (OS, facts, Vault, IPs)
│   └── <lab>.ini                      # Lab-generated inventories
├── playbooks/
│   ├── up.yml                         # Phase 1: wait_for_connection across nodes
│   ├── setup.yml                      # Phase 2: deploy local facts to hosts
│   ├── ctlabs.yml                     # Phase 3: main role orchestration playbook
│   └── init.yml                       # Standalone bootstrap playbook
└── roles/
    ├── conftest.py                    # Shared pytest fixtures (role_dir, ansible_repo_root)
    └── ctlabs_<name>/                 # Self-contained roles with defaults, tasks, templates, handlers, tests, README
```

---

## 🚀 Quick Start

### 1. Run a Full Lab Playbook

```bash
ansible-playbook -i inventories/net01.ini playbooks/ctlabs.yml
```

### 2. Target Specific Roles or Hosts with Tags

Every play and role task hierarchy is tagged so you can iterate fast without re-running the entire lab:

```bash
# Run only BIND and FRR plays
ansible-playbook -i inventories/net01.ini playbooks/ctlabs.yml -t bind,frr

# Limit execution to a single host
ansible-playbook -i inventories/net01.ini playbooks/ctlabs.yml -t bind -l ns1
```

### 3. Run Directly from CTLABS Web UI

Inside **CTLABS**, open the **Automation -> Ansible** tab to edit playbooks, tweak local facts, and stream live unbuffered playbook output against your running lab nodes.

---

## 🏗️ Architecture & Conventions

- **Global Variables (`ctg_*`):** Defined in [`inventories/group_vars/all/ctlabs.yml`](inventories/group_vars/all/ctlabs.yml) (e.g., `ctg_facts`, `ctg_os`, `ctg_os_family`, `ctg_virtype`, `ctg_host`, `ctg_ipv4`, `ctg_vault_addr`).
- **Role Structure:** Each role follows a uniform layout:
  - `defaults/main.yml` — pinned `versions` dict and `ctlabs_<role>.defaults.*`
  - `tasks/main.yml` — imports `precheck.yml`, `package.yml`, `config.yml`, `service.yml` (plus optional `facts.yml`)
  - `templates/` — Jinja2 configs and `facts.json.j2` / `facts.ps1.j2`
  - `handlers/main.yml` — service reload/restart handlers
  - `README.md` — role tags, OS prechecks, and local fact examples
  - `tests/` — `pytest` + `--syntax-check` suite

---

## 🧪 Testing

Shared fixtures in [`roles/conftest.py`](roles/conftest.py) (`role_dir`, `ansible_repo_root`) support per-role `pytest` suites under `roles/<role>/tests/`:

```bash
# Run tests for a specific role
pytest -sv roles/ctlabs_frr/tests/

# Run all role tests
pytest -sv roles/
```

---

## 🤝 Contributing

Contributions, new roles, and bug fixes are welcome!
Open an [Issue](https://github.com/oxdeca/ctlabs-ansible/issues) or submit a [Pull Request](https://github.com/oxdeca/ctlabs-ansible/pulls):

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-role`)
3. Add or update role tests and `README.md`
4. Commit and open a Pull Request

---

## 📄 License

Distributed under the MIT License. See [`LICENSE`](LICENSE) for details.
