# 04. ARP and neighbors

[Back to command index](README.md)

Inspect IPv4 ARP and IPv6 neighbor discovery cache.

## Command reference

### All neighbor entries

```bash
ip neigh show
```

### Neighbors on ens3

```bash
ip neigh show dev ens3
```

### IPv4 ARP entries

```bash
ip -4 neigh show
```

### IPv6 neighbors

```bash
ip -6 neigh show
```

### Legacy IPv4 ARP display

```bash
arp -n
```

### Probe an on-link IPv4 neighbor

```bash
arping -I ens4 -c 3 192.168.100.1
```

### Inspect a specific neighbor entry

```bash
ip neigh get 192.168.100.1 dev ens4
```

### LAB: delete a specific cached neighbor

```bash
ip neigh del 192.168.100.1 dev ens4
```

## Troubleshooting notes

REACHABLE means recently confirmed; STALE is not necessarily an error. INCOMPLETE or FAILED can indicate unresolved neighbors. For remote IPs, inspect the gateway neighbor rather than the remote host.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
