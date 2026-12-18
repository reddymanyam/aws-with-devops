# 03. ARP and MAC Addresses

[Back to notes index](README.md)

## Overview

MAC addresses identify link-layer endpoints. ARP resolves an IPv4 next-hop address to a MAC address. A host checks its neighbor cache, broadcasts an ARP request if needed, and learns the reply. Routers replace link-layer headers at each hop.

## Ethernet and ARP in detail
Ethernet frames carry source and destination MAC addresses. A MAC address is commonly 48 bits, written as six hexadecimal pairs. IP packets are carried inside frames. Switches forward frames within a Layer 2 network using learned MAC addresses; routers forward IP packets between networks.

ARP (Address Resolution Protocol) resolves an IPv4 address to a link-layer address on the local network. The sender first checks its neighbor cache. If no usable entry exists, it broadcasts an ARP request to ff:ff:ff:ff:ff:ff. The owner normally responds with a unicast ARP reply. The sender stores the mapping and transmits the frame. ARP requests are not normally forwarded by routers. IPv6 uses Neighbor Discovery rather than ARP.

For host 192.168.1.10 sending to 192.168.1.20/24, ARP resolves .20. For a remote destination 8.8.8.8, ARP resolves the local gateway, for example .1. Each router removes the old link-layer header and constructs a new one for its next hop; IP addresses normally stay unchanged except for NAT.

| Neighbor state | Meaning |
|---|---|
| REACHABLE | Recently confirmed |
| STALE | Cached, not recently confirmed; not necessarily broken |
| DELAY / PROBE | Reachability verification underway |
| INCOMPLETE | Resolution pending |
| FAILED | Resolution unsuccessful |
| PERMANENT | Manually fixed entry |

ARP has no inherent authentication. Duplicate IPs and forged ARP replies can disrupt local connectivity. Managed switches and cloud virtual networks may provide protections; never assume physical Ethernet behavior is identical in every cloud.
## Visual workflow

```mermaid
sequenceDiagram
    participant A as Host A
    participant B as Next hop
    A->>B: Broadcast ARP request
    B-->>A: ARP reply with MAC
    A->>B: Ethernet frame carrying IP packet
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ip neigh show` | Neighbor cache |
| `ip neigh show dev ens3` | Entries on one interface |
| `arp -n` | Legacy IPv4 ARP display |
| `sudo arping -c 3 -I ens3 192.168.1.1` | Test an authorized local IPv4 neighbor |
| `sudo tcpdump -nn -i ens3 -c 10 arp` | Observe ARP frames |

Use the actual local gateway rather than the example address. A failed neighbor lookup can indicate wrong VLAN, wrong prefix, disconnected link or unavailable neighbor.

## AWS and DevOps application

Virtual cloud networking may abstract Ethernet behavior; neighbor diagnostics still help.

## Hands-on practice and answered interview scenarios

**Scenario:** `ip neigh` shows FAILED for the default gateway. Check interface carrier, subnet and gateway assignment first. DNS changes cannot repair this failure.

**Lab:** Record `ip neigh`, ping your authorized gateway twice, then compare the cache. **Interview:** Why does the remote server MAC not appear in the local ARP cache? Because only the local next hop needs a link-layer address.

## Key takeaway

INCOMPLETE or FAILED neighbors may indicate link, VLAN or address problems. STALE is not necessarily an error.
