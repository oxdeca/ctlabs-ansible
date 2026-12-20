# Ansible Role `ctlabs_ccattler`

Sets up a single-node [CCattler](https://ccattler.org) cluster (`etcd`, `cca-server`, `cca-agent`, `containerd`, `nftables`, and CNI plugins) on a QEMU (`kvm`) instance.

## Ansible Tags

| Tag                         | Description                              |
|-----------------------------|------------------------------------------|
| `ctlabs_ccattler`           | Full role execution                      |
| `ctlabs_ccattler.facts`     | Write local facts (`/etc/ansible/facts.d/ctlabs_ccattler.fact`) |
| `ctlabs_ccattler.precheck`  | OS, virtype, and config validation       |
| `ctlabs_ccattler.package`   | Install prerequisites, CNI, etcd, `cca`  |
| `ctlabs_ccattler.config`    | Kernel modules, sysctls, `cca init`      |
| `ctlabs_ccattler.service`   | Start and verify `cca-server` & `cca-agent` |

## Prechecks

- OS: `debian12`, `debian13`, `ubuntu22`, `ubuntu24`, `centos9`, `redhat9`
- Virt: `kvm`

## Local Facts

Written to `/etc/ansible/facts.d/ctlabs_ccattler.fact` via `tasks/facts.yml`.

```json
{
  "role"              : "server",
  "node_id"           : "cca1",
  "advertise_address" : "192.168.30.50",
  "cluster_cidr"      : "10.100.0.0/16",
  "vip_cidr"          : "10.101.0.0/16",
  "storage_backend"   : "local",
  "storage_dir"       : "/var/lib/cca/volumes",
  "proxy"             : {
    "enabled"  : true,
    "port"     : 80,
    "tls_port" : 443
  }
}
```

All fields are optional:
- `role`: Node role (`server` only for now; default `server`).
- `node_id`: Node identifier passed to `cca init --node-id` (defaults to `ctg_host`).
- `advertise_address`: Control-plane advertise IP passed to `cca init --advertise-address` (defaults to `ctg_ipv4`).
- `cluster_cidr`: Optional `--cluster-cidr` override.
- `vip_cidr`: Optional `--vip-cidr` override.
- `storage_backend` & `storage_dir`: Optional persistent volume backend (`local` or `nfs`) and absolute directory path; must be set together.
- `proxy`: Optional `cca-agent` HTTP/HTTPS reverse proxy (`--proxy --proxy-listen ... --proxy-tls-listen ...`). `proxy.enabled` defaults to `false`; binds to `advertise_address` (`ctg_ipv4` by default) on `proxy.port` (`80`) and `proxy.tls_port` (`443`), or override `proxy.listen` / `proxy.tls_listen` directly.
