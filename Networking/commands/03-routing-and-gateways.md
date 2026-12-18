# 03. Routing and gateways

[Back to command index](README.md)

Determine the next hop and outgoing interface.

## Command reference

### Main IPv4 routing table

```bash
ip route
```

### IPv6 routing table

```bash
ip -6 route
```

### Selected route and source IP

```bash
ip route get 8.8.8.8
```

### All IPv4 routing tables

```bash
ip route show table all
```

### Policy routing rules

```bash
ip rule show
```

### Default routes

```bash
ip route show default
```

### Check internal destination route

```bash
ip route get 172.16.90.50
```

### LAB: add route through reachable gateway

```bash
ip route add 10.20.0.0/16 via 192.168.100.1 dev ens4
```

### LAB: remove example route

```bash
ip route del 10.20.0.0/16 via 192.168.100.1 dev ens4
```

## Troubleshooting notes

Longest prefix match wins within the selected routing table; metrics distinguish otherwise comparable routes. Check policy rules and return routes too.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
