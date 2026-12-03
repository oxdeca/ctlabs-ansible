# Ansible Role `ctlabs_dnsmasq`

Configures `dnsmasq` as a lightweight DNS forwarder / split-DNS resolver via `/etc/dnsmasq.d/ctlabs.conf`.

## Ansible Tags

- `ctlabs_dnsmasq`
- `ctlabs_dnsmasq.precheck`
- `ctlabs_dnsmasq.package`
- `ctlabs_dnsmasq.config`
- `ctlabs_dnsmasq.service`

## Prechecks

- Supported OS: `redhat8`, `redhat9`, `centos8`, `centos9`, `debian11`, `debian12`

## Config

Configured via `/etc/ansible/facts.d/ctlabs_dnsmasq.fact` (or `ctlabs_dnsmasq_*` role vars):

```json
{
  "listen_addresses": ["127.0.0.1", "192.168.45.10"],
  "bind_interfaces": true,
  "no_resolv": true,
  "port": 53,
  "cache_size": 1000,
  "servers": [
    "169.254.169.254",
    { "domain": "ctlabs.internal", "servers": ["192.168.10.11", "192.168.20.11"] },
    { "domain": "svc.ctlabs.internal", "server": "192.168.10.11" }
  ]
}
```
