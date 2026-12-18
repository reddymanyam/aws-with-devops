# 08. Firewall commands

[Back to command index](README.md)

Inspect and manage firewalld and underlying firewall rules.

## Command reference

### Check firewalld state

```bash
firewall-cmd --state
```

### Active zones and interfaces

```bash
firewall-cmd --get-active-zones
```

### Default zone

```bash
firewall-cmd --get-default-zone
```

### Runtime configuration of all zones

```bash
firewall-cmd --list-all-zones
```

### Public zone runtime rules

```bash
firewall-cmd --zone=public --list-all
```

### Saved public zone rules

```bash
firewall-cmd --permanent --zone=public --list-all
```

### Inspect service definition

```bash
firewall-cmd --info-service=ssh
```

### Check explicit port rule

```bash
firewall-cmd --zone=public --query-port=443/tcp
```

### LAB: allow runtime port

```bash
firewall-cmd --zone=public --add-port=8080/tcp
```

### LAB: remove runtime port

```bash
firewall-cmd --zone=public --remove-port=8080/tcp
```

### LAB: save HTTPS rule

```bash
firewall-cmd --permanent --zone=public --add-service=https
```

### LAB: apply saved rules, replacing runtime-only changes

```bash
firewall-cmd --reload
```

### Inspect nftables rules

```bash
nft list ruleset
```

### Inspect iptables filter rules where available

```bash
iptables -S
```

### Ubuntu alternative if UFW is installed

```bash
ufw status verbose
```

## Troubleshooting notes

A firewall allow rule does not create a listener. Check the interface zone, service definition, cloud security group and NACL. Never remove SSH access or reload unfamiliar rules remotely without recovery access.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
