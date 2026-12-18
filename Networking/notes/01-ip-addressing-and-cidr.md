# 01. IP Addressing and CIDR

[Back to notes index](README.md)

## Overview

An IPv4 address contains 32 bits divided into four octets. A prefix such as /24 identifies the network bits. Apply the subnet mask to the address using bitwise AND to find the network. Hosts on the same connected subnet can normally communicate directly.

## How an IPv4 address works
An IP address identifies a network-layer endpoint. It is not a permanent hardware identifier. IPv4 uses four octets, each ranging from 0 to 255. For example, 192.168.1.10 is `11000000.10101000.00000001.00001010` in binary. A subnet mask separates network bits from host bits. A /24 has 24 network bits and eight host bits; its mask is 255.255.255.0. Applying bitwise AND to the address and mask gives the network address. The remaining bits identify addresses inside that network.

| Prefix | Mask | Total addresses |
|---|---|---:|
| /16 | 255.255.0.0 | 65536 |
| /18 | 255.255.192.0 | 16384 |
| /21 | 255.255.248.0 | 2048 |
| /24 | 255.255.255.0 | 256 |

For 164.52.203.206/21, the third octet has blocks of eight. 203 falls in 200–207, so the network is 164.52.200.0 and broadcast is 164.52.207.255. For 172.16.102.81/18, blocks are 64; the network is 172.16.64.0 and broadcast is 172.16.127.255. These are illustrative dual-interface Linux configurations. Conventional broadcast subnets reserve network and broadcast addresses; /31 point-to-point and /32 host routes are exceptions.

Private IPv4 ranges are 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16. Public addresses may be globally routed, but reachability still depends on routing and security. 127.0.0.1 is loopback; 0.0.0.0 in a server bind means all local IPv4 addresses. IPv6 uses 128 bits and is covered later.

## Visual workflow

```mermaid
flowchart TD
    Host A --> Decision{Destination on-link?}
    Decision -->|Yes| Neighbor[Resolve destination MAC]
    Decision -->|No| Gateway[Resolve gateway MAC]
```

## Practical command reference

| Command | Interpretation |
|---|---|
| `ip -br addr` | Compact interface names, state and addresses |
| `ip link show ens3` | MAC, MTU and link flags |
| `ip -4 addr show` | IPv4 addresses and prefixes |
| `ip route get 192.168.1.20` | Actual route and source selection |

`UP` means administratively enabled; `LOWER_UP` indicates lower-layer carrier. `scope host` is local-only; `scope link` is link-local; `scope global` does not necessarily mean public internet. MTU is the maximum IP packet size normally carried by the interface.

## AWS and DevOps application

An EC2 private IP belongs to its ENI subnet. Choose non-overlapping CIDRs.

## Hands-on practice and answered interview scenarios

Calculate the network, broadcast and ordinary usable range of 192.168.5.130/26. **Answer:** .128, .191, .129–.190. Verify using Python: `python3 -c "import ipaddress; print(ipaddress.ip_interface('192.168.5.130/26').network)"`.

**Scenario:** Two hosts have addresses 192.168.1.10/24 and 192.168.2.10/24. Can they communicate directly? Normally no; a route through a router is needed. A mismatched mask can cause asymmetric on-link decisions.

## Key takeaway

If a host is unreachable, check its prefix and interface state before changing routes.
