# 11. Network troubleshooting

[Back to command index](README.md)

Follow a layered diagnostic workflow rather than restarting services randomly.

## Command reference

### ICMP reachability and RTT

```bash
ping -c 4 8.8.8.8
```

### Bound per-probe wait

```bash
ping -c 4 -W 2 example.com
```

### Trace route without DNS lookups

```bash
traceroute -n 8.8.8.8
```

### TCP traceroute, may require privileges

```bash
traceroute -T -p 443 example.com
```

### Report path latency and loss

```bash
mtr -rw -c 10 example.com
```

### Path and possible path MTU information

```bash
tracepath example.com
```

### Check routing decision

```bash
ip route get 8.8.8.8
```

### Check system DNS resolution

```bash
getent ahosts example.com
```

### Check TCP connectivity

```bash
nc -zv -w 5 example.com 443
```

### Check application and TLS

```bash
curl -v --max-time 15 https://example.com
```

### Check Apache service

```bash
systemctl status httpd
```

### Recent Apache logs

```bash
journalctl -u httpd -n 50 --no-pager
```

## Troubleshooting notes

Check link, address, route, DNS, TCP, TLS and application in order. Ping failure alone does not prove a host is down. Intermediate traceroute or MTR loss may reflect ICMP rate limiting if later hops respond.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
