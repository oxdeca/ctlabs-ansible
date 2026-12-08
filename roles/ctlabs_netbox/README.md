# Ansible Role `ctlabs_netbox`

Installs and configures a NetBox instance (v4.1.11) with Python 3.11, Gunicorn, Apache (`httpd`) reverse proxy, LDAP authentication, systemd services, and automated backups.

## Ansible Tags

Tags defined in `tasks/main.yml`:

| Tag                     | Scope                                                                                 |
|-------------------------|---------------------------------------------------------------------------------------|
| `ctlabs_netbox`         | Full role (`precheck`, `package`, `config`, `service`)                                |
| `ctlabs_netbox.precheck`| OS support assertion and `service_facts`                                              |
| `ctlabs_netbox.package` | OS dependencies, NetBox tarball, user/group, scripts                                  |
| `ctlabs_netbox.config`  | `configuration.py`, `ldap_config.py`, `gunicorn.py`, `httpd`, DB migration, superuser |
| `ctlabs_netbox.service` | Systemd units (`netbox`, `netbox-rq`, `netbox-housekeeping`) and backup cron jobs     |

Additional task files (not imported in `tasks/main.yml` by default):

- `tasks/facts.yml` (`setup`, `ctlabs_netbox.facts`): renders `{{ ctg_facts_dir }}/ctlabs_netbox.fact` when `templates/facts.json.j2` is present.
- `tasks/update.yml` (`never`, `ctlabs_netbox.update` — commented out in `tasks/main.yml`): syncs VM, interface, and IP data into NetBox.
- `tasks/setup.yml`: seeds sites, device roles, manufacturers, device types, platforms, clusters, and custom links via `ctlabs_netbox_setup`.

## Prechecks

- **Supported OS** (`ctlabs_netbox.os`): `redhat8`, `redhat9`, `centos8`, `centos9`
- Hosts failing the OS assertion are skipped via `meta: end_host`.

## Configuration

All defaults live in `defaults/main.yml` under `versions` and `ctlabs_netbox.defaults`.

### Versions & Paths

| Setting              | Default                                                        |
|----------------------|----------------------------------------------------------------|
| `versions.netbox`    | `4.1.11`                                                       |
| `versions.python`    | `3.11`                                                         |
| Install root         | `/opt/netbox` (symlink to `/opt/netbox-{{ versions.netbox }}`) |
| Virtualenv           | `/opt/netbox/venv`                                             |
| App directory        | `/opt/netbox/netbox`                                           |
| Service user / group | `netbox` / `netbox`                                            |

### Database & Redis

| Component                                         | Default                                         |
|---------------------------------------------------|-------------------------------------------------|
| PostgreSQL (`ctlabs_netbox.defaults.config.db`)   | `192.168.50.5:5432`, db `netbox`, user `netbox` |
| Redis (`ctlabs_netbox.defaults.config.redis`)     | `192.168.50.5:6379`                             |

### Web, Auth & Plugins

- **Gunicorn** (`templates/gunicorn.py.j2`): binds `127.0.0.1:8080` (5 workers, 3 threads).
- **Apache** (`templates/netbox.conf.j2`): serves `/static` directly and proxies `/` to `http://127.0.0.1:8080/`.
- **LDAP** (`templates/ldap_config.py.j2`): configured with `netbox.authentication.LDAPBackend`, base `dc=ad,dc=ctlabs,dc=internal`, CA file `/etc/ca-ctlabs/ca-ctlabs.crt`.
- **Local pip requirements** (`templates/local_requirements.txt.j2`): `django_auth_ldap`, `netmiko`, `dulwich`, `netbox-topology-views`, `netbox-plugin-dns`.

### Services & Scripts

- **Systemd units**: `netbox.service`, `netbox-rq.service`, `netbox-housekeeping.service`.
- **Housekeeping**: `/etc/cron.daily/netbox-housekeeping` -> `/opt/netbox/contrib/netbox-housekeeping.sh`.
- **CLI helper** (`/usr/bin/netbox`): supports `update`, `admin`, `start`, `start_ng`, `start_rq`, `stop`, `stop_nb`.
- **Backups** (`/usr/bin/backrest.sh`): scheduled via cron to `/backup`:
  - `backup_db`: daily at `23:50` (`pg_dump` -> `nbdb4.dmp`)
  - `backup_files`: daily at `23:55` (`tar` of `media`, `scripts`, `reports`, `configuration.py`, `ldap_config.py` -> `nbfiles.tgz`)
