# Linux Networking Commands

A practical reference for networking chapters 1–12, focused on Rocky Linux and RHEL.

## Index

- [01. Network interfaces](01-network-interfaces.md)
- [02. IP address management](02-ip-address-management.md)
- [03. Routing and gateways](03-routing-and-gateways.md)
- [04. ARP and neighbors](04-arp-and-neighbors.md)
- [05. DNS commands](05-dns-commands.md)
- [06. Ports and connections](06-ports-and-connections.md)
- [07. HTTP, HTTPS and TLS](07-http-https-and-tls.md)
- [08. Firewall commands](08-firewall-commands.md)
- [09. NAT and IP forwarding](09-nat-and-ip-forwarding.md)
- [10. DHCP commands](10-dhcp-commands.md)
- [11. Network troubleshooting](11-network-troubleshooting.md)
- [12. NetworkManager commands](12-networkmanager-commands.md)
- [13. Packet capture and analysis](13-packet-capture-and-analysis.md)

## Install optional tools

Rocky Linux / RHEL (package availability depends on enabled repositories):

```bash
sudo dnf install bind-utils iproute iputils ethtool traceroute mtr nmap-ncat tcpdump lsof curl openssl
```

Ubuntu / Debian:

```bash
sudo apt install dnsutils iproute2 iputils-ping iputils-arping ethtool traceroute mtr-tiny netcat-openbsd tcpdump lsof curl openssl
```

## Quick diagnostic sequence

```bash
ip -br addr
ip route
ip route get 8.8.8.8
ping -c 4 8.8.8.8
getent ahosts example.com
ss -tulnp
nc -zv -w 5 example.com 443
curl -Iv --max-time 15 https://example.com
```

## Safety

Commands marked LAB change system state. Use an isolated VM, console access and known-good backups. Some inspection commands need root privileges. Do not publish packet captures or sensitive logs. This is a curated reference, not an exhaustive list of all Linux commands.
