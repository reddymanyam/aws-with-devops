# 06. Ports and connections

[Back to command index](README.md)

Inspect sockets and test TCP reachability.

## Command reference

### Listening TCP and UDP sockets with processes

```bash
ss -tulnp
```

### Listening TCP sockets

```bash
ss -tlnp
```

### UDP sockets

```bash
ss -ulnp
```

### All TCP sockets and states

```bash
ss -tan
```

### Established TCP connections

```bash
ss -tn state established
```

### Socket summary

```bash
ss -s
```

### HTTPS listener

```bash
ss -ltnp 'sport = :443'
```

### Process listening on TCP 443

```bash
lsof -nP -iTCP:443 -sTCP:LISTEN
```

### TCP connection test

```bash
nc -zv -w 5 example.com 443
```

### Conventional service-port mappings

```bash
cat /etc/services
```

## Troubleshooting notes

A listener bound to 127.0.0.1 is local only. Connection refused can mean no listener or an active reject; timeout can mean filtering or no response. UDP tests do not establish reachability as reliably as TCP.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
