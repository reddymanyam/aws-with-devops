# 07. Firewalls and Security

[Back to notes index](README.md)

## Overview

Firewalls filter traffic. Inbound and outbound are relative to the protected resource. Firewalld uses zones and runtime/persistent settings. AWS security groups are stateful allow-only controls on network interfaces; NACLs are stateless subnet controls with ordered allow/deny rules.

## Firewall layers and state tracking
A firewall permits or rejects traffic according to protocol, addresses, ports, interface and connection state. Inbound means entering the protected resource; outbound means leaving it. A stateful firewall tracks connections and can permit their replies automatically. A stateless firewall evaluates each packet independently.

Rocky Linux commonly uses firewalld, which organizes interfaces or sources into zones such as public, internal, trusted, block and drop. A service definition maps a name such as https to protocol/port settings. An explicit port rule permits a specified protocol and port. Runtime rules are active now; permanent rules are saved for later activation. `--reload` applies permanent configuration and may discard runtime-only changes.

| Feature | AWS Security Group | AWS NACL |
|---|---|---|
| Scope | Network interface/resource | Subnet |
| State | Stateful | Stateless |
| Rules | Allow only | Allow and deny |
| Evaluation | Aggregate applicable allows | Lowest matching rule number first |
| Return traffic | Automatically allowed for tracked connections | Explicit matching rules needed |

For a client connecting to TCP 443, a stateless NACL needs appropriate outbound return rules to the client's ephemeral port. Default NACL permits all traffic; custom NACL initially denies all. Security group defaults depend on whether it is the VPC default group or a newly created group; new custom groups start without inbound rules and with outbound allow rules.

Example firewalld output: `interfaces: ens3 ens4`, `services: http https ssh`, `ports: 220/tcp`, `forward: yes`, `masquerade: no`. Both interfaces use the zone; TCP 220 is permitted but may have no listener. Zone forwarding is not identical to kernel IP forwarding. Masquerade is a source NAT feature, not a general firewall switch.
## Visual workflow

```mermaid
flowchart TD
    Internet --> NACL[Subnet NACL]
    NACL --> SG[Security group]
    SG --> FW[Host firewall]
    FW --> App[Application listener]
```

## Practical command reference

| Command | Purpose |
|---|---|
| `firewall-cmd --get-active-zones` | Active zones and interfaces |
| `firewall-cmd --list-all --zone=public` | Runtime rules |
| `firewall-cmd --permanent --list-all --zone=public` | Saved rules |
| `firewall-cmd --info-service=ssh` | SSH service definition |
| `ss -tlnp` | Actual TCP listeners |

On an isolated lab VM, `firewall-cmd --zone=public --add-port=8080/tcp` adds a runtime rule; remove with `--remove-port=8080/tcp`. Add `--permanent` only if persistence is intended. Never remove SSH access or reload remote firewall rules without a recovery plan.

## AWS and DevOps application

Use narrowly scoped security groups; keep databases private.

## Hands-on practice and answered interview scenarios

**Scenario:** Security group permits HTTPS but the site times out. Verify subnet route, NACL, host firewall, listener and return path. **Interview:** Why should a database security group allow traffic from an application security group rather than the entire internet? It limits the permitted source to the intended application resources.

**Lab:** Compare runtime and permanent zones; match permitted ports against `ss -tulnp`. No changes required.

## Key takeaway

Check routes, NACL, security group, host firewall and listener. Do not disable production firewalls to diagnose blindly.
