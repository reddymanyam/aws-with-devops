# 05. DNS commands

[Back to command index](README.md)

Distinguish DNS queries from operating-system hostname resolution.

## Command reference

### IPv4 record

```bash
dig example.com A
```

### IPv6 record

```bash
dig example.com AAAA
```

### Mail servers

```bash
dig example.com MX
```

### Authoritative nameservers

```bash
dig example.com NS
```

### Text records

```bash
dig example.com TXT
```

### Alias record

```bash
dig example.com CNAME
```

### Compact answer

```bash
dig +short example.com
```

### Query a specific resolver

```bash
dig @1.1.1.1 example.com
```

### Use TCP for DNS query

```bash
dig +tcp example.com
```

### Trace DNS delegation

```bash
dig +trace example.com
```

### Reverse DNS lookup

```bash
dig -x 8.8.8.8
```

### Alternative DNS query tool

```bash
nslookup example.com
```

### Simple DNS lookup

```bash
host example.com
```

### System resolver lookup

```bash
getent ahosts example.com
```

### Resolver configuration

```bash
cat /etc/resolv.conf
```

### Hostname lookup order

```bash
grep '^hosts:' /etc/nsswitch.conf
```

### Resolver status on systemd-resolved systems

```bash
resolvectl status
```

## Troubleshooting notes

NXDOMAIN means the queried name does not exist according to the answer; SERVFAIL means resolution failed. A timeout is different from both. dig bypasses /etc/hosts for the queried name; getent follows system resolver configuration.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
