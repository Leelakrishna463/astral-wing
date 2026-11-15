# astral-wing

Infrastructure as code for a single-node homelab: Proxmox VE runs an Ubuntu VM that hosts self-hosted services with Docker Compose. Every layer above the hypervisor is rebuilt from this repository. OpenTofu creates the VMs, Ansible configures them and deploys the stack, and sops + age keep secrets encrypted in Git.

The lab is **LAN-only by design**. Nothing is reachable from the internet.

![Homelab infrastructure diagram](docs/architecture.svg)

## Services

| Service | Purpose | Reached through |
|---|---|---|
| Caddy | Reverse proxy and TLS termination | HTTPS 443 on the LAN |
| Vaultwarden | Password manager (Bitwarden-compatible) | Caddy only, no host port |
| Jellyfin | Media server | Caddy only, no host port (LAN discovery on UDP 7359) |
| Dockhand | Docker management UI | localhost only, via SSH tunnel |
| Immich | Family photo backup | *planned* |

Each service has its own subdomain under one wildcard certificate. Caddy routes requests by SNI, and requests for unknown subdomains are dropped.

## How it works

```
OpenTofu ──► Proxmox API ──► VMs (cloud image + cloud-init, static IP, pinned MAC)
                                │
Proxmox host ──► HDD volumes ───┤  raw LVM volumes attached to the VM by serial
                                │
Ansible ──► VM over SSH ────────┘  base OS → Docker → data disks → stack
                                       │
                                       ├─ pulls this repo with a read-only deploy key
                                       ├─ decrypts secrets/stack.sops.env into .env
                                       ├─ docker compose up
                                       └─ reloads Caddy when the config changed
```

**Request path:** a client resolves `<service>.<name>`, which points to a LAN address. It connects to Caddy on port 443, and Caddy picks the site from SNI and presents the wildcard certificate. Caddy then proxies the request over the internal Docker network to the container.

**Certificates:** Let's Encrypt issues them through the DNS-01 challenge, using a DuckDNS plugin built into Caddy. No inbound port is needed, so certificates work on a network with no port forwarding.

## Repository layout

```
.
├── docker/                  what runs
│   ├── compose.yaml         all services (Compose project: homelab)
│   ├── CaddyBuilderDockerfile
│   ├── .env.example         variable names only
│   └── caddy/
│       └── Caddyfile        routing only; every value comes from env
├── ansible/                 how VMs are configured
│   ├── vm.yml               common → docker → data_disks_vm → stack
│   ├── host-disks.yml       creates HDD volumes and attaches them to VMs
│   ├── group_vars/          data-disk list
│   ├── host_vars/           test-VM overrides (staging CA)
│   └── roles/
├── tofu/                    where it runs (VM definitions)
├── secrets/                 sops + age encrypted
└── docs/                    architecture diagram
```

## Design principles

- **Disposable compute, durable data.** The SSD holds only Proxmox and VM system disks, so a VM can be destroyed and rebuilt at any time. All service data lives on HDD volumes that are attached to the VM and are never formatted by code.
- **One source of truth.** Hostnames, upstreams and settings live in one encrypted env file. `compose.yaml` and the `Caddyfile` contain variable names only. The Ansible inventory is generated from OpenTofu output, never edited by hand.
- **Test before production.** A test VM runs the same code against the Let's Encrypt staging CA before a change reaches production.
- **Idempotent.** A second run of every playbook reports `changed=0`.

## Security model

- No port forwarding and UPnP off on the router; the lab makes outbound connections only.
- DNS names resolve to a private LAN address only.
- No global IPv6 on lab VMs.
- Only Caddy publishes web ports. Application containers are reachable only on the internal Docker network.
- The Docker UI has Docker-socket access (root-equivalent), so it listens on localhost and is reached through an SSH tunnel.
- **Secrets:** everything in Git is either public by nature or encrypted with sops to one age key. The age key itself is kept offline. VMs get a read-only deploy key; only the host can push.
- **OpenTofu credentials:** OpenTofu uses an API token scoped to its own resource pool. It cannot touch VMs outside that pool.

## Rebuild from scratch

Prerequisites on the Proxmox host: this repository cloned, the age key in place, OpenTofu, Ansible and sops installed.

```bash
cd tofu
./run.sh init -input=false
./run.sh apply -input=false                              # create the VMs
./run.sh output -raw inventory > ../ansible/inventory.yml

cd ../ansible
ansible-playbook host-disks.yml                          # attach data volumes
ansible-playbook vm.yml                                  # configure VMs and deploy the stack
```

`run.sh` decrypts the Proxmox API token for the duration of a single OpenTofu run.

## Deploying a change

1. Edit on the host and commit. Secrets are edited with `sops secrets/stack.sops.env`.
2. Deploy to the test VM and verify: `ansible-playbook vm.yml --limit <test-host>`.
3. Deploy to production: `ansible-playbook vm.yml --limit <prod-host>`.

## Backups

| What | How | Status |
|---|---|---|
| Configuration and secrets | This repository (encrypted with sops) | Active |
| Age key | Offline copies | Active |
| Service data (HDD) | Encrypted, compressed off-site copy | Planned |

## Roadmap

- Immich for family photo backup
- Off-site encrypted backup of the data volumes
- Host provisioning playbook and unattended Proxmox install (`answer.toml`)
- Pinned image tags and monitoring for disks and the thin pool


## License

See [LICENSE](LICENSE).
