# 02. Routing and Gateways

[Back to notes index](README.md)

## Overview

Linux selects routes using destination prefixes and routing policy. Within a routing table, the longest matching prefix wins; metrics distinguish otherwise equivalent routes. A connected route reaches a destination directly; a gateway is a next hop. The default route is 0.0.0.0/0.

## How Linux chooses a path
A router forwards packets between networks. A gateway is the next-hop router used for a particular route. Linux first consults routing policy rules, then the selected routing table. Within a table, the longest matching destination prefix wins; metrics help select otherwise equivalent routes. A default route matches every IPv4 destination but is least specific.

```text
default via 164.52.200.1 dev ens3 metric 100
164.52.200.0/21 dev ens3 scope link src 164.52.203.206
172.16.64.0/18 dev ens4 scope link src 172.16.102.81
```

`via` identifies the next hop, `dev` the output interface, `src` the preferred source, and `scope link` a directly connected route. `proto kernel` often marks automatically installed connected routes; `proto static` indicates a static route. For 172.16.90.50, ens4 wins; for 164.52.205.100, ens3 wins directly; for 8.8.8.8, the default gateway wins. The packet destination stays 8.8.8.8 while the Ethernet frame targets the gateway MAC.

| Destination prefix | Next hop |
|---|---|
| 10.0.0.0/8 | A |
| 10.10.0.0/16 | B |
| 10.10.20.0/24 | C |
| 0.0.0.0/0 | D |

10.10.20.50 selects C even if D has a lower metric. Multiple routing tables and source-based policy rules can alter the lookup; use `ip rule` to inspect them. Return routes are equally important: a packet reaching its destination does not guarantee the response can return.
## Visual workflow

```mermaid
flowchart TD
    Packet --> Policy[Routing policy]
    Policy --> Table[Selected routing table]
    Table --> Match[Longest prefix match]
    Match --> Hop[Interface and next hop]
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ip route show table all` | Inspect all routing tables |
| `ip rule show` | Inspect policy selection |
| `ip route get 172.16.90.50` | Verify private destination route |
| `ip route get 8.8.8.8` | Verify default path |

On a disposable lab VM only, `ip route add 10.20.0.0/16 via 192.168.1.1` installs a temporary route if that gateway is reachable. Remove it with `ip route del 10.20.0.0/16`. Do not replace a remote server's default route without console access.

## AWS and DevOps application

VPC route tables also use longest prefix matching. OS and VPC routes are separate layers.

## Hands-on practice and answered interview scenarios

**Scenario:** A server can reach its local subnet but not the internet. Check `ip route`, gateway neighbor state and upstream connectivity before changing DNS. **Question:** Does a default route guarantee internet access? No: the next hop, upstream routes, NAT and security must also work.

**Lab:** Compare `ip route get` for a local IP, a remote IP and your own IP. Identify the interface, preferred source and whether a gateway is used.

## Key takeaway

Check the selected interface, source IP and next hop with ip route get.
