# 02. IP address management

[Back to command index](README.md)

Inspect IPv4 and IPv6 addresses and configure temporary addresses.

## Command reference

### All interface addresses

```bash
ip addr show
```

### IPv4 only

```bash
ip -4 addr show
```

### IPv6 only

```bash
ip -6 addr show
```

### Addresses on ens4

```bash
ip addr show dev ens4
```

### Local addresses, not necessarily public IPs

```bash
hostname -I
```

### LAB: add a temporary secondary address

```bash
ip addr add 192.168.100.50/24 dev ens4
```

### LAB: remove that address

```bash
ip addr del 192.168.100.50/24 dev ens4
```

### Calculate network details if ipcalc is installed

```bash
ipcalc 192.168.100.50/24
```

### LAB: probe for duplicate IPv4 address on local link

```bash
arping -D -I ens4 -c 3 192.168.100.50
```

## Troubleshooting notes

Check address ownership with your cloud provider before adding an address. ip addr changes are not persistent. Duplicate detection is not a guarantee that an address is free.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
