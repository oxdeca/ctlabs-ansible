# Ansible Role `ctlabs_decepticon`

Installs [Decepticon](https://github.com/BitterSecurity/Decepticon) (autonomous Red Team agent framework) on a VM instance using **Podman** as the container runtime.

## Ansible Tags

- `ctlabs_decepticon`
- `ctlabs_decepticon.precheck`
- `ctlabs_decepticon.package`
- `ctlabs_decepticon.config`
- `ctlabs_decepticon.service`
- `ctlabs_decepticon.facts` (also tagged `setup`)

## Prechecks

- **OS:** `debian12`, `debian13`, `ubuntu22`, `ubuntu24`, `kali2025`, `kali2026`, `parrot6`, `parrot7`, `centos9`, `redhat9`
- **Virtualization:** `kvm`, `vmware`, `google` (requires a VM — container hosts are skipped)
- Validates `runtime` (`podman`, `docker`, `nerdctl`) and `channel` (`latest`, `stable`).

## What It Installs

1. **Container runtime (Podman):** installs `podman` (+ `uidmap`, `slirp4netns`, `podman-compose` on Debian/Kali/Parrot/Ubuntu 24+), the pinned standalone `docker-compose` binary (`/usr/local/bin/docker-compose`), a Podman-backed `/usr/local/bin/docker` shim (routes `docker compose` to `/usr/local/bin/docker-compose` over `podman.socket` for Podman < 4.7 such as Debian 12's Podman 4.3, and translates `docker info --format {{.ServerVersion}}` for `decepticon doctor`), `/etc/containers/nodocker`, `/etc/containers/registries.conf.d/99-decepticon.conf` (so unqualified stack images `postgres:17-alpine` and `neo4j:*` resolve against `docker.io`), and enables `podman.socket`.
2. **Launcher binary:** downloads the pinned release binary `decepticon-linux-{amd64,arm64}` from GitHub Releases, verifies SHA256 against `checksums.txt`, and installs it to `/usr/local/bin/decepticon`.
3. **Stack configuration (`/opt/decepticon`):** downloads `docker-compose.yml`, `.env.example`, and `config/litellm.yaml` (all verified against `config-checksums.txt`), downloads `containers/postgres-init/{01-create-web-db.sql,02-bloodhound-db.sh}`, creates `workspace/` and `.version`, and writes `/etc/profile.d/decepticon.sh` exporting `COLORTERM=truecolor`, upgrading `TERM=linux` → `xterm-256color` on `/dev/pts/*` PTYs (overrides VM image `99-ctlabs.sh` so Charm/Ink menus render properly), `DECEPTICON_HOME`, `DECEPTICON_CHANNEL`, and `DOCKER_HOST` (when using Podman).
4. **Optional `.env` & image pull:**
   - When `env` is empty (default), `.env` is not created so `decepticon onboard` runs interactively on first launch.
   - When `env` is non-empty, renders `{{ home }}/.env` (`0600`, `no_log: true`) including `DECEPTICON_HOME` and `DECEPTICON_CHANNEL`.
   - When `pull_images: true`, pulls the container stack images for `pull_profiles` (default `['cli']`).

> **Secrets:** `/etc/ansible/facts.d/ctlabs_decepticon.fact` is world-readable. Put non-secret settings (such as `OLLAMA_API_BASE` or `DECEPTICON_STACK_NAME`) in local facts, and pass API keys via role vars / extra-vars (`ctlabs_decepticon_env`) or run `decepticon onboard` interactively.

## Configuration

| Variable                                  | Default           | Description                                                      |
|-------------------------------------------|-------------------|------------------------------------------------------------------|
| `versions.decepticon`                     | `2.2.2`           | Pinned Decepticon release version                                |
| `versions.compose`                        | `5.8.1`           | Pinned standalone Compose binary version for `podman compose`    |
| `ctlabs_decepticon.defaults.config.home`  | `/opt/decepticon` | `DECEPTICON_HOME` install directory                              |
| `ctlabs_decepticon.defaults.config.runtime` | `podman`        | Container runtime (`podman`, `docker`, `nerdctl`)                |
| `ctlabs_decepticon.defaults.config.channel` | `latest`        | Update channel (`latest`, `stable`)                              |
| `ctlabs_decepticon.defaults.config.pull_images` | `false`     | Pull container stack images during role run                      |
| `ctlabs_decepticon.defaults.config.pull_profiles` | `['cli']` | Compose profiles passed to `pull` when `pull_images: true`       |
| `ctlabs_decepticon.defaults.config.env`   | `{}`              | Optional `.env` key/value map (renders `.env` only if non-empty) |

### Local Facts (`/etc/ansible/facts.d/ctlabs_decepticon.fact`)

Written by `tasks/facts.yml` from `templates/facts.json.j2`. Example override in `setup_profiles.yml` or `play.setup`:

```yaml
decepticon:
  home: /opt/decepticon
  runtime: podman
  channel: latest
  pull_images: true
  pull_profiles:
    - cli
  env:
    OLLAMA_API_BASE: "http://host.docker.internal:11434"
```

## Quick Start on Target VM

```sh
source /etc/profile.d/decepticon.sh
decepticon onboard
decepticon
```

## Tests

```sh
pytest -sv roles/ctlabs_decepticon/tests/
```
