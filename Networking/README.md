# Networking for AWS & DevOps

A beginner-friendly guide to computer networking, Linux networking and cloud infrastructure. This repository documents my learning journey with simple explanations, practical commands, hands-on exercises and troubleshooting scenarios.

## Learning Objectives

- Understand how computers communicate over networks.
- Learn IP addressing, subnetting, routing and DNS.
- Configure and troubleshoot Linux networks.
- Understand networking in AWS, Docker and Kubernetes.
- Prepare for real-world DevOps tasks and technical interviews.

## Learning Progress

**12 / 20 chapters covered — 60%**

| Chapter | Topic | Status |
| --- | --- | --- |
| 01 | IP Addresses, Subnet Masks and CIDR | Covered |
| 02 | Routing Tables and Default Gateways | Covered |
| 03 | ARP and MAC Addresses | Covered |
| 04 | DNS | Covered |
| 05 | TCP, UDP and Ports | Covered |
| 06 | HTTP, HTTPS and TLS | Covered |
| 07 | Firewalls, Security Groups and NACLs | Covered |
| 08 | NAT, PAT and Internet Gateways | Covered |
| 09 | Subnetting and VLSM | Covered |
| 10 | DHCP and IP Allocation | Covered |
| 11 | Network Troubleshooting Tools | Covered |
| 12 | Linux Network Configuration | Covered |
| 13 | VLANs and Network Segmentation | Upcoming |
| 14 | VPN, Tunnelling and IPsec | Upcoming |
| 15 | Load Balancing and Reverse Proxies | Upcoming |
| 16 | Proxies and Network Architecture | Upcoming |
| 17 | IPv6 Fundamentals | Upcoming |
| 18 | MTU, Fragmentation and Packet Analysis | Upcoming |
| 19 | AWS VPC Networking in Depth | Upcoming |
| 20 | Kubernetes Networking and CNI | Upcoming |

## Concepts Covered

| Topic | What I learned |
| --- | --- |
| IP addressing | IPv4, private and public IPs, CIDR and network ranges |
| Routing | Connected routes, gateways, longest prefix match and metrics |
| ARP | How IPv4 next-hop addresses are mapped to MAC addresses |
| DNS | Name resolution, DNS records, TTL and DNS troubleshooting |
| TCP and UDP | Connections, handshakes, ports and sockets |
| HTTP and HTTPS | Web communication, TLS encryption and certificates |
| Firewalls | Linux firewalld, AWS Security Groups and NACLs |
| NAT and PAT | Address translation, public/private subnets and NAT Gateway |
| Subnetting | Network division, VLSM and AWS reserved IP addresses |
| DHCP | Automatic IP allocation, DORA and leases |
| Troubleshooting | Diagnosing connectivity, DNS, ports and packet flow |
| Linux configuration | NetworkManager, static IPs, profiles, DNS and IP forwarding |

## Essential Linux Networking Commands

| Command | Purpose |
| --- | --- |
| `ip -br addr` | Display interfaces and IP addresses |
| `ip link` | Check interface status |
| `ip route` | Display the routing table |
| `ip route get 8.8.8.8` | Check the selected route |
| `ip neigh` | Display the neighbour cache |
| `ping -c 4 8.8.8.8` | Test ICMP connectivity |
| `traceroute example.com` | Trace the network path |
| `mtr -rw -c 10 example.com` | Check path latency and packet loss |
| `dig example.com` | Query DNS records |
| `getent hosts example.com` | Check system hostname resolution |
| `ss -tulnp` | Display listening ports and processes |
| `nc -zv example.com 443` | Test TCP port connectivity |
| `curl -Iv https://example.com` | Inspect HTTPS connectivity and headers |
| `openssl s_client -connect example.com:443 -servername example.com` | Inspect a TLS connection |
| `firewall-cmd --list-all` | Inspect the default firewalld zone |
| `nmcli device status` | Check NetworkManager devices |
| `nmcli connection show` | Display network profiles |
| `ethtool ens3` | Inspect Ethernet link information |
| `tcpdump -nn -i ens3 -c 10` | Capture ten packets |
| `sysctl net.ipv4.ip_forward` | Check IPv4 forwarding |

Some commands require additional packages or administrator privileges. Replace `ens3` with your actual interface name.

## Network Troubleshooting Workflow

```text
Check interface and IP address
            |
Check routing and gateway
            |
Test network connectivity
            |
Check DNS resolution
            |
Check ports and firewall rules
            |
Test the application and TLS
            |
Inspect packets if necessary
```

Always collect evidence before changing network settings. A failed ping does not necessarily mean the server is down.

## Practical Learning

- Calculate network addresses and subnet ranges.
- Analyse Linux routing tables and neighbour caches.
- Test DNS records and application connectivity.
- Inspect listening ports and firewall rules.
- Understand public and private AWS subnet routing.
- Inspect NetworkManager profiles and practise static IP configuration in a lab VM.
- Capture and analyse network packets.

## Tools and Technologies

- Rocky Linux / Linux
- NetworkManager and firewalld
- AWS EC2, VPC, Security Groups, NACLs and NAT Gateway
- Docker and Kubernetes (upcoming networking topics)
- Git and GitHub

## Suggested Repository Structure

```text
networking-for-devops/
├── README.md
├── notes/
├── cheat-sheets/
├── commands/
├── labs/
└── interview-questions/
```

## How to Use This Repository

1. Study the chapters in order.
2. Practise commands on a Linux lab machine.
3. Revise using cheat sheets.
4. Solve practical troubleshooting scenarios.
5. Review interview questions before moving to the next topic.

> Use a lab VM for network configuration changes. Changing IP addresses, routes or firewall rules on a remote server can disconnect SSH access.

## Goal

Build a strong foundation in networking and apply it confidently to real-world AWS and DevOps environments.

This repository is a work in progress and will be updated as I continue learning.
