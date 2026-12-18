# 09. Subnetting and VLSM

[Back to notes index](README.md)

## Overview

Total IPv4 addresses = 2^(32-prefix). Ordinary subnets generally reserve network and broadcast addresses. Standard AWS IPv4 subnets reserve the first four and last addresses; supported subnet sizes are /16 through /28. VLSM allocates different prefix sizes according to demand.

## Subnet calculations and capacity planning
Subnetting divides a larger CIDR into smaller non-overlapping CIDRs. Total IPv4 addresses = 2^(32-prefix). For ordinary broadcast subnets usable hosts = total minus two. Standard AWS IPv4 subnets reserve five addresses and support /16 through /28.

| Prefix | Total | Ordinary usable | AWS assignable |
|---|---:|---:|---:|
| /24 | 256 | 254 | 251 |
| /25 | 128 | 126 | 123 |
| /26 | 64 | 62 | 59 |
| /27 | 32 | 30 | 27 |
| /28 | 16 | 14 | 11 |
| /29 | 8 | 6 | Not supported |

For 192.168.10.0/24 split into /26, block size is 64. Networks are .0, .64, .128, .192; broadcasts are .63, .127, .191, .255. Each range begins on a valid CIDR boundary. VLSM allocates different sizes based on demand, largest first. For 100, 50, 20 and 10 ordinary hosts, allocate /25, /26, /27 and /28 respectively. These also meet those exact AWS host counts, but production needs spare capacity.

AWS example 10.0.12.0/28: .0 network, .1 VPC router, .2 reserved for DNS, .3 future use, .15 reserved broadcast address (AWS VPC does not support broadcast). .4–.14 are assignable. The five reservations apply independently to every subnet. The VPC router is AWS-managed virtual infrastructure; no customer-created router per subnet is required. The Amazon-provided DNS resolver is reachable at VPC primary CIDR base plus two and 169.254.169.253; the second address after the network address is reserved in every subnet. ENIs, load balancers and NAT gateways consume usable addresses. AWS subnets cannot contain other AWS subnets; they are non-overlapping ranges inside the VPC.

Plan separate public, application and database subnets across Availability Zones. Allow growth, avoid overlap with connected VPCs and on-premises networks, and remember that a subnet belongs to one AZ.
## Visual workflow

```mermaid
flowchart TD
    VPC[10.0.0.0/16] --> Public[10.0.1.0/24 public]
    VPC --> App[10.0.2.0/24 application]
    VPC --> DB[10.0.3.0/24 database]
```

## Practical command reference

```python
import ipaddress
network = ipaddress.ip_network('192.168.10.0/24')
for subnet in network.subnets(new_prefix=26):
    print(subnet, subnet.broadcast_address, subnet.num_addresses)
```
This uses the standard Python library to verify boundaries. For ordinary /26 networks, first host is network + 1 and last host is broadcast - 1; for standard AWS /26, first assignable is network + 4.

## AWS and DevOps application

Plan non-overlapping VPC subnets and reserve capacity for ENIs, load balancers and NAT gateways.

## Hands-on practice and answered interview scenarios

**Lab:** Allocate 10.0.0.0/24 for 100, 50, 20 and 10 hosts. **Answer:** 10.0.0.0/25, 10.0.0.128/26, 10.0.0.192/27, 10.0.0.224/28. Remaining .240/28 is free. **Scenario:** An EKS subnet has no free IPs. New pod ENIs or nodes may fail depending on CNI configuration; inspect subnet capacity and plan expansion rather than reusing assigned addresses.

## Key takeaway

Overlapping CIDRs and exhausted subnet IPs can prevent connectivity or resource creation.
