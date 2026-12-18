# 11. Network Troubleshooting Tools

[Back to notes index](README.md)

## Overview

Diagnose systematically: interface and IP, routes, connectivity, DNS, transport ports, application, then packet capture. Collect evidence before changing configuration.

## A systematic diagnostic workflow
Start with the symptom and scope: one client, one service, one subnet or every host? Record expected behavior and recent changes. Test from the affected client and server. Move from interface and IP to routing, DNS, transport and application. Avoid restarting services or disabling security before collecting evidence.

| Tool | What it proves or helps inspect |
|---|---|
| ip | Interface, address, route and neighbor state |
| ping | ICMP response and round-trip time |
| traceroute | Responding hops using increasing TTL |
| mtr | Repeated path latency and loss observations |
| dig | DNS response, status and resolver |
| ss | Local sockets and processes |
| nc | TCP connection success or failure |
| curl | HTTP, TLS and application response |
| tcpdump | Actual packets visible at capture point |
| ethtool | Link and driver information |
| nmcli | NetworkManager devices and profiles |

Ping output `icmp_seq=1 ttl=117 time=15.2 ms` shows sequence, remaining TTL and RTT. No reply does not prove downtime. Traceroute stars may indicate filtered or rate-limited responses. Intermediate mtr loss that disappears at later hops often reflects control-plane rate limiting, not forwarding loss. `ss` LISTEN proves a local TCP listener exists, not external reachability. `nc` success proves TCP connection establishment, not application health. HTTP 502 may indicate upstream failure even when TLS and TCP work.

TCP capture interpretation: repeated SYN without SYN-ACK suggests no observed response; RST indicates rejection or reset; SYN/SYN-ACK/ACK shows handshake completion. Capture at both ends when possible to distinguish missing requests from missing replies. Captures can contain sensitive data; restrict filters, duration and access.
## Visual workflow

```mermaid
flowchart TD
    Interface --> Route --> Connectivity --> DNS --> Port --> Application --> Capture[Packet capture if needed]
```

## Practical command reference

```bash
ip -br addr
ip route get 8.8.8.8
ping -c 4 -W 2 8.8.8.8
traceroute -T -p 443 example.com
mtr -rw -c 10 example.com
dig example.com
ss -tulnp
nc -zv -w 3 example.com 443
curl -Iv --connect-timeout 5 https://example.com
sudo tcpdump -nn -i ens3 -c 20 'tcp port 443'
ethtool ens3
nmcli device status
```
On Rocky Linux, optional tools are commonly available as packages `bind-utils`, `traceroute`, `mtr`, `nmap-ncat`, `tcpdump`, `ethtool`. Install only with authorization. `tcpdump -w capture.pcap` saves packets; `tcpdump -r capture.pcap` reads them. `curl --resolve example.com:443:192.0.2.10 https://example.com` overrides DNS for a test while preserving hostname and SNI; replace the documentation IP with an authorized endpoint.

## AWS and DevOps application

Check VPC routes, security groups, NACLs, load balancer health and OS configuration.

## Hands-on practice and answered interview scenarios

**Scenario:** Website unavailable externally. Check `dig`, server `ss -tlnp`, local curl, external nc and curl, then firewall, cloud routes and packet captures. If local HTTP succeeds but remote TCP fails, investigate binding and network security. If remote TCP succeeds but TLS fails, inspect certificate and SNI. If TLS succeeds but HTTP returns 502, inspect upstream.

**Lab:** Run the diagnostic sequence and record command, observation, conclusion and next action. **Interview:** Why is ping not enough? It tests ICMP, not DNS, TCP, TLS or application behavior.

## Key takeaway

Ping failure alone does not prove downtime. Intermediate traceroute loss may be ICMP rate limiting. Packet captures can expose sensitive data.
