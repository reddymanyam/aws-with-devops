# 09. NAT and IP forwarding

[Back to command index](README.md)

Inspect routing and address translation on Linux routers.

## Command reference

### Check IPv4 forwarding

```bash
sysctl net.ipv4.ip_forward
```

### Check IPv6 forwarding

```bash
sysctl net.ipv6.conf.all.forwarding
```

### Check masquerading

```bash
firewall-cmd --zone=public --query-masquerade
```

### Inspect NAT and forwarding chains

```bash
nft list ruleset
```

### Inspect legacy NAT rules

```bash
iptables -t nat -S
```

### Inspect tracked connections if installed; output may be sensitive

```bash
conntrack -L
```

### LAB: enable runtime IPv4 forwarding

```bash
sysctl -w net.ipv4.ip_forward=1
```

### LAB: enable runtime masquerading in correct egress zone

```bash
firewall-cmd --zone=public --add-masquerade
```

### LAB: undo example masquerade rule

```bash
firewall-cmd --zone=public --remove-masquerade
```

## Troubleshooting notes

Forwarding, return routes and firewall policies must all work. NAT is not required for ordinary routing between private networks. AWS NAT Gateway is managed separately and is not configured with Linux firewall commands.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
