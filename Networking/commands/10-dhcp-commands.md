# 10. DHCP commands

[Back to command index](README.md)

Inspect automatically assigned IP settings and leases.

## Command reference

### Inspect IPv4 and DHCP options

```bash
nmcli -f GENERAL,IP4,DHCP4 device show ens3
```

### Identify active profile

```bash
nmcli connection show --active
```

### Check profile addressing method; replace profile name if needed

```bash
nmcli -g ipv4.method connection show ens3
```

### Current boot NetworkManager logs

```bash
journalctl -u NetworkManager -b
```

### Inspect possible lease/state files

```bash
ls -l /var/lib/NetworkManager/
```

### Verify assigned address

```bash
ip addr show dev ens3
```

### Verify gateway

```bash
ip route show default
```

### Observe DHCPv4 traffic when present

```bash
tcpdump -ni ens3 -c 20 'udp port 67 or udp port 68'
```

## Troubleshooting notes

DHCP lease file locations depend on the client. DORA uses UDP 67/68. Do not release or renew the lease of a remote SSH interface merely for practice.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
