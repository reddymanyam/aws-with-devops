# 10. DHCP and IP Allocation

[Back to notes index](README.md)

## Overview

DHCP automatically supplies IP configuration. DHCPv4 DORA means Discover, Offer, Request, Acknowledge. Server UDP port is 67; client port is 68. Leases are temporary; typical renewal and rebinding times are 50% and 87.5% of the lease.

## DHCP leases and automatic configuration
DHCPv4 supplies IP address, prefix/mask, default gateway, DNS and lease duration. Before a client has an address it can send a broadcast Discover from UDP 68 to UDP 67. The server offers an address, the client requests it, and the server acknowledges the lease. This is DORA: Discover, Offer, Request, Acknowledge. A DHCP relay can forward requests between networks; broadcasts normally do not cross routers.

A lease is temporary permission to use an address. Typical renewal T1 is 50% of the lease; rebinding T2 is 87.5%. For a 24-hour lease these are 12 and 21 hours. At renewal the client normally contacts the original server; at rebinding it may contact any suitable server. If the lease expires without renewal, it must stop using that leased address. DHCP reservations associate a client identifier with a chosen address; static OS configuration is manually set and must avoid conflicts with DHCP pools.

| Setting | Example |
|---|---|
| Address | 192.168.1.50/24 |
| Gateway | 192.168.1.1 |
| DNS | 192.168.1.1 |
| Lease | 24 hours |

AWS assigns private IPs to ENIs and provides DHCP configuration to instances. DHCP option sets can specify DNS servers, domain names and other supported options. Do not manually choose an unassigned IP inside an EC2 OS. DHCP supplies configuration; it does not forward traffic or perform DNS lookups.
## Visual workflow

```mermaid
sequenceDiagram
    participant C as DHCP client UDP 68
    participant S as DHCP server UDP 67
    C->>S: Discover
    S-->>C: Offer
    C->>S: Request
    S-->>C: Acknowledge
```

## Practical command reference

| Command | Purpose |
|---|---|
| `nmcli -f GENERAL,IP4,DHCP4 device show ens3` | Inspect acquired options |
| `nmcli connection show --active` | Active profiles |
| `journalctl -u NetworkManager -n 50` | Recent network logs |
| `sudo tcpdump -nn -i ens3 -c 10 'udp port 67 or udp port 68'` | Observe DHCP if exchanges occur |

Do not force lease release or interface restart over SSH. A capture may show nothing if no renewal is occurring.

## AWS and DevOps application

AWS DHCP infrastructure supplies instance network settings; DHCP option sets configure options such as DNS.

## Hands-on practice and answered interview scenarios

**Scenario:** A new VM receives no IPv4 address. Check carrier, profile method, DHCP server or relay, address pool exhaustion and logs. **Interview:** What is DORA and which ports are used? Discover, Offer, Request, Acknowledge; server UDP 67, client UDP 68.

**Lab:** Inspect DHCP4 options on a lab VM and identify address, gateway, DNS and lease time if available. Calculate T1 and T2 for an eight-hour lease: typically four and seven hours.

## Key takeaway

Check lease information, link status and DHCP logs. Avoid releasing the lease over SSH.
