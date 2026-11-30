# Ansible Role `ctlabs_antigravity`

## Ansible Tags

- `ctlabs_antigravity`
- `ctlabs_antigravity.precheck`
- `ctlabs_antigravity.package`
- `ctlabs_antigravity.config`
- `ctlabs_antigravity.service`
- `ctlabs_antigravity.facts` (also tagged `setup`)

## Prechecks

- OS: debian12, kali2025, kali2026, parrot6, parrot7, centos9
- Virtualization: KVM, container
- Validates `agent_mode` (`""`, `accept-edits`, `auto`, `plan`) and `tool_permission` (`request-review`, `proceed-in-sandbox`, `always-proceed`, `strict`).

## Description

Installs and configures the [Antigravity CLI](https://antigravity-cli-auto-updater-974169037036.us-central1.run.app) (`antigravity` / `agy`) tool.

Downloads the binary from a remote manifest (supports both `tar.gz` archives and raw binaries), verifies via SHA512, installs it to `/usr/local/bin/antigravity`, and creates a `/usr/local/bin/agy` symlink. Creates a system user/group (`agy`), deploys `/etc/profile.d/agy.sh`, and renders both global CLI settings (`~/.gemini/antigravity-cli/settings.json`) and project-level permission grants (`~/.gemini/config/projects/default-cli-project.json`) from local facts (`ctg_facts.ctlabs_antigravity`) with role defaults fallback.

> **Disabling the terminal sandbox:** Antigravity CLI 1.5.7+ defaults `agentMode` to `"auto"`, which forces commands into `sbox` even when `enableTerminalSandbox` is `false`. Both `agent_mode: accept-edits` (or `""`) and `enable_terminal_sandbox: false` are required to keep the sandbox disabled.

> **`trusted_workspaces` glob expansion:** Entries ending in `/*` (such as `/root/ctlabs-ai/agents/*`) are expanded on the target host into concrete subdirectories via `find` (sorted, deduplicated); literal paths are preserved as-is.

## Configuration

| Variable                                                               | Default                                                 | Description                                            |
|------------------------------------------------------------------------|---------------------------------------------------------|--------------------------------------------------------|
| `ctlabs_antigravity.defaults.install.manifest_base`                    | `https://...run.app`                                    | Base URL for platform manifests                        |
| `ctlabs_antigravity.defaults.install.dir`                              | `/usr/local/lib/antigravity`                            | Download/extract directory                             |
| `ctlabs_antigravity.defaults.install.bin`                              | `/usr/local/bin/antigravity`                            | Installed binary path                                  |
| `ctlabs_antigravity.defaults.install.link`                             | `/usr/local/bin/agy`                                    | Symlink path for the `agy` command                     |
| `ctlabs_antigravity.defaults.config.user`                              | `agy`                                                   | System user                                            |
| `ctlabs_antigravity.defaults.config.group`                             | `agy`                                                   | System group                                           |
| `ctlabs_antigravity.defaults.config.dir`                               | `/home/agy`                                             | User home directory                                    |
| `ctlabs_antigravity.defaults.config.settings.file`                     | `~/.gemini/antigravity-cli/settings.json`               | Antigravity CLI global settings file                   |
| `ctlabs_antigravity.defaults.config.settings.agent_mode`               | `accept-edits`                                          | Startup execution mode (`""`, `accept-edits`, `auto`, `plan`) |
| `ctlabs_antigravity.defaults.config.settings.enable_terminal_sandbox`  | `false`                                                 | `enableTerminalSandbox` value in `settings.json`       |
| `ctlabs_antigravity.defaults.config.settings.model`                    | `Gemini 4 Hydrogen (Medium)`                            | Default model label (`agy models`); omitted if `""`    |
| `ctlabs_antigravity.defaults.config.settings.tool_permission`          | `request-review`                                        | Baseline tool permission policy                        |
| `ctlabs_antigravity.defaults.config.settings.trusted_workspaces`       | `["/root/ctlabs-ai/agents/*"]`                          | Trusted workspace directories (`/*` globs expanded on host) |
| `ctlabs_antigravity.defaults.config.settings.permissions`              | `{allow: ["command(*)"], ask: [], deny: []}`            | Global permission rules (`allow`, `ask`, `deny`)       |
| `ctlabs_antigravity.defaults.config.project.file`                      | `~/.gemini/config/projects/default-cli-project.json`    | Project-level permissions file                         |
| `ctlabs_antigravity.defaults.config.project.id`                        | `default-cli-project`                                   | Project ID                                             |
| `ctlabs_antigravity.defaults.config.project.name`                      | `CLI Project`                                           | Project display name                                   |
| `ctlabs_antigravity.defaults.config.project.permissions`               | `{allow: ["read_file(*)", "write_file(*)"], ask: [], deny: []}` | Project-level permission grants (`allow`, `ask`, `deny`) |

### Local Facts (`/etc/ansible/facts.d/ctlabs_antigravity.fact`)

Written by `tasks/facts.yml` from `templates/facts.json.j2` (merging `ctlabs_role_facts` over role defaults). Example override in `setup_profiles.yml` or `play.setup`:

```yaml
antigravity:
  settings:
    agent_mode: accept-edits
    enable_terminal_sandbox: false
    model: "Gemini 4 Hydrogen (Medium)"
    tool_permission: request-review
    trusted_workspaces:
      - /root/ctlabs-ai/agents/*
    permissions:
      allow:
        - "command(*)"
  project:
    permissions:
      allow:
        - "read_file(*)"
        - "write_file(*)"
```

## Tests

```sh
pytest -sv roles/ctlabs_antigravity/tests
```

Validates template/task file existence, JSON rendering of `settings.json.j2`, `project.json.j2`, and `facts.json.j2`, `trusted_workspaces` glob regex handling, and `--syntax-check` of the role via a localhost playbook.
