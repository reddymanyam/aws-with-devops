# 08. NAT and Internet Gateway

[Back to notes index](README.md)

## Overview

NAT translates IP addresses; PAT can also translate ports. RFC1918 private ranges are 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16. A public AWS NAT Gateway uses a subnet private IP and an Elastic IP for internet egress through an Internet Gateway.

## NAT, PAT and AWS internet connectivity
Network Address Translation changes IP addresses in packets. Source NAT (SNAT) changes source addresses, often for outbound access. Destination NAT (DNAT) changes destination addresses, often for forwarding traffic to an internal service. PAT (port address translation) also changes transport ports, enabling many private hosts to share one public address. A translation table maps replies back to the original connection.

| Original source | Translated source (illustrative) |
|---|---|
| 10.0.2.10:50001 | 203.0.113.10:61001 |
| 10.0.2.20:50002 | 203.0.113.10:61002 |

A VPC is a logically isolated network. A public subnet has a direct route to an Internet Gateway (IGW); a private subnet does not. Public IPv4 connectivity also requires a public address mapping and suitable security. An IGW is a VPC attachment, not an EC2 router with a customer-assigned subnet IP. A conventional zonal public NAT Gateway lives in a public subnet, uses a private subnet address and an Elastic IP, and permits private instances to initiate internet connections. Unsolicited inbound connections cannot be initiated through it. Private NAT gateways serve private connectivity use cases.

| Route table | Destination | Target |
|---|---|---|
| Public | 10.0.0.0/16 | local |
| Public | 0.0.0.0/0 | IGW |
| Private | 10.0.0.0/16 | local |
| Private | 0.0.0.0/0 | NAT Gateway |

For a private EC2 downloading packages, the VPC router forwards traffic to NAT, NAT translates the source, IGW provides public connectivity, and replies reverse the translation. Inter-subnet communication within the VPC uses the local route, not NAT by default. For resilient zonal designs, use same-AZ NAT paths where appropriate; evaluate cost. NAT is not a substitute for firewall policy.

A desktop VM in NAT mode usually shares its host's external connectivity and is not directly reachable from outside without routing or port forwarding. Bridged mode connects the VM to the external Layer 2 network where supported.
## Visual workflow

```mermaid
flowchart TD
    Private[Private EC2] --> NAT[Public NAT Gateway]
    NAT --> IGW[Internet Gateway]
    IGW --> Internet
    Internet --> IGW
    IGW --> NAT
    NAT --> Private
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ip route get 8.8.8.8` | Check OS next hop |
| `curl -Iv https://example.com` | Test outbound HTTPS |
| `getent hosts example.com` | Verify DNS |
| `sysctl net.ipv4.ip_forward` | Inspect Linux router forwarding |

For AWS egress failure, inspect private subnet route, NAT status and addressing, public subnet route to IGW, NACLs and instance outbound rules. VPC endpoints can provide private access to supported AWS services without public NAT.

## AWS and DevOps application

A public subnet has a direct route to IGW; an instance also needs suitable addressing and security rules for public IPv4 reachability.

## Hands-on practice and answered interview scenarios

**Scenario:** A private EC2 can install packages but cannot receive direct internet SSH. This is expected for outbound NAT; use an authorized private access path such as Systems Manager or VPN. **Interview:** Does an IGW consume a usable subnet IP? No; a zonal NAT gateway does consume private subnet addresses.

**Lab:** Draw a VPC with public and private subnets and both route tables. Trace a request and reply. Use a paper lab first because NAT gateways and public IPv4 addresses may incur charges.

## Key takeaway

Check both subnet route tables, NAT state, DNS and security rules.
