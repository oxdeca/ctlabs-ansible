# Ansible Role `ctlabs_openvpn`

Configures point-to-point OpenVPN tunnels (static-key / site-to-site) between lab nodes and remote cloud gateways (e.g. `gcp-gw` ↔ `ro1`).

The shared static secret is generated once on the **ansible controller** (`delegate_to: localhost`, stored under `/etc/openvpn/<project>_<key_name>.key`) and distributed to each endpoint, ensuring consistent keys across separate plays and remote hosts.

## Ansible Tags

- `ctlabs_openvpn`
- `ctlabs_openvpn.precheck`
- `ctlabs_openvpn.package`
- `ctlabs_openvpn.config`
- `ctlabs_openvpn.service`
- `ctlabs_openvpn.facts`

## Supported Operating Systems

- `centos9`, `redhat9`
- `debian11`, `debian12`

## Configuration

| Variable                                      | Default            | Description                                              |
|-----------------------------------------------|--------------------|----------------------------------------------------------|
| `ctlabs_openvpn.defaults.config.dir`          | `/etc/openvpn`     | Base OpenVPN directory on node                          |
| `ctlabs_openvpn.defaults.config.server.dir`   | `/etc/openvpn/server` | Server configuration directory                         |
| `ctlabs_openvpn.defaults.config.server.file`  | `/etc/openvpn/server/server.conf` | Server configuration file               |
| `ctlabs_openvpn.defaults.config.server.key`   | `/etc/openvpn/server/ovpn.key`   | Server shared secret file               |
| `ctlabs_openvpn.defaults.config.client.dir`   | `/etc/openvpn/client` | Client configuration directory                         |
| `ctlabs_openvpn.defaults.config.client.file`  | `/etc/openvpn/client/client.conf` | Client configuration file               |
| `ctlabs_openvpn.defaults.config.client.key`   | `/etc/openvpn/client/ovpn.key`   | Client shared secret file               |
| `ctlabs_openvpn.defaults.config.controller_key_dir` | `/etc/openvpn` | Directory on controller storing generated shared keys |
| `ctlabs_openvpn.defaults.config.key_name`     | `ovpn`             | Default key identifier                                  |
| `ctlabs_openvpn.defaults.config.port`         | `1194`             | Default UDP/TCP port                                    |
| `ctlabs_openvpn.defaults.config.proto`        | `udp`              | Default protocol (`udp` or `tcp`)                       |
| `ctlabs_openvpn.defaults.config.dev`          | `tun0`             | Tun device name                                         |
| `ctlabs_openvpn.defaults.config.cipher`       | `AES-256-CBC`      | Encryption cipher                                       |
| `ctlabs_openvpn.defaults.config.auth`         | `SHA512`           | Message authentication digest                           |
| `ctlabs_openvpn.defaults.config.tun_mtu`      | `1380`             | Tunnel interface MTU                                    |
| `ctlabs_openvpn.defaults.config.mssfix`       | `1320`             | TCP MSS clamp for encapsulated packets                  |

## Local Facts

Local facts are generated in `/etc/ansible/facts.d/ctlabs_openvpn.fact`:

```json
{
  "type": "server",
  "server_ip": "10.8.15.1",
  "client_ip": "10.8.15.2",
  "dev": "tun0",
  "port": 1194
}
```

For client nodes, `remote` specifies the remote public or reachable endpoint:

```json
{
  "type": "client",
  "server_ip": "10.8.15.1",
  "client_ip": "10.8.15.2",
  "remote": "35.200.10.7",
  "dev": "tun0",
  "port": 1194
}
```

### Multi-Tunnel Mode

To run multiple tunnel instances on a single host, pass a `tunnels` list (each entry needs a unique `name` and `dev`):

```json
{
  "tunnels": [
    {
      "name": "data",
      "type": "server",
      "server_ip": "10.8.15.1",
      "client_ip": "10.8.15.2",
      "dev": "tun0",
      "port": 1194
    },
    {
      "name": "mgmt",
      "type": "server",
      "server_ip": "10.8.16.1",
      "client_ip": "10.8.16.2",
      "dev": "tun1",
      "port": 1195
    }
  ]
}
```

- Each tunnel renders `/etc/openvpn/<type>/<name>.conf` and manages `openvpn-<type>@<name>.service`.
- In multi-tunnel mode, `key_name` defaults to `name` (instead of `ovpn`) so each tunnel gets its own `/etc/openvpn/<type>/<key_name>.key` and controller key `/etc/openvpn/<project>_<key_name>.key`.

## Behavior & Design

- **Static Key Generation & Distribution**:
  - The shared key is generated once on the controller (`openvpn --genkey secret <path>`) under `/etc/openvpn/<project>_<key_name>.key`.
  - Guarded by `creates`: if the key file already exists, it is reused. This prevents re-generating mismatched keys when endpoints run in separate plays or during partial playbook reruns.
  - In single-tunnel mode, the key is copied to `/etc/openvpn/{server,client}/ovpn.key` with mode `0600`. In multi-tunnel mode, it is copied to `/etc/openvpn/<type>/<key_name>.key`.
- **Services**:
  - Manages `openvpn-<type>@<name>.service` via systemd (`openvpn-server@server.service` / `openvpn-client@client.service` in single-tunnel mode).

## Tests

```sh
PATH=/usr/local/bin:$PATH pytest -sv roles/ctlabs_openvpn/tests/ --rootdir=roles
```
