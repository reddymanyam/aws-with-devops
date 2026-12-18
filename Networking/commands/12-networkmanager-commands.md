# 12. NetworkManager commands

[Back to command index](README.md)

Manage persistent connection profiles on Rocky Linux and RHEL.

## Command reference

### Check service

```bash
systemctl status NetworkManager
```

### Overall state

```bash
nmcli general status
```

### Devices and active profiles

```bash
nmcli device status
```

### Saved profiles

```bash
nmcli connection show
```

### Active profiles

```bash
nmcli connection show --active
```

### Applied device configuration

```bash
nmcli device show ens3
```

### Saved profile details; use actual profile name

```bash
nmcli connection show ens3
```

### LAB: append persistent address

```bash
nmcli connection modify ens4 +ipv4.addresses 192.168.100.50/24
```

### LAB: remove example address

```bash
nmcli connection modify ens4 -ipv4.addresses 192.168.100.50/24
```

### LAB: prevent default route on internal profile

```bash
nmcli connection modify ens4 ipv4.never-default yes
```

### LAB: set route metric

```bash
nmcli connection modify ens4 ipv4.route-metric 200
```

### LAB: set manual DNS

```bash
nmcli connection modify ens4 ipv4.dns '1.1.1.1 8.8.8.8' ipv4.ignore-auto-dns yes
```

### LAB: activate saved profile

```bash
nmcli connection up ens4
```

### Reload profile files from disk

```bash
nmcli connection reload
```

### Terminal configuration interface

```bash
nmtui
```

## Troubleshooting notes

Device names and profile names can differ. Saved settings may not be applied until reactivation or supported reapply. Use console access for changes that could interrupt SSH.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
