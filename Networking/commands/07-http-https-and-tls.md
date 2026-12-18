# 07. HTTP, HTTPS and TLS

[Back to command index](README.md)

Test web endpoints and certificate configuration.

## Command reference

### Send HEAD request and show headers

```bash
curl -I https://example.com
```

### Verbose connection and TLS diagnostics

```bash
curl -v https://example.com
```

### Follow redirects

```bash
curl -L https://example.com
```

### Bound connection and total duration

```bash
curl --connect-timeout 5 --max-time 15 https://example.com
```

### Print HTTP status

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://example.com
```

### Force IPv4

```bash
curl -4 https://example.com
```

### Force IPv6

```bash
curl -6 https://example.com
```

### LAB: test specific server IP while preserving hostname and SNI

```bash
curl --resolve example.com:443:192.0.2.10 https://example.com
```

### Inspect and verify TLS connection

```bash
openssl s_client -connect example.com:443 -servername example.com -verify_hostname example.com -verify_return_error </dev/null
```

### Inspect local certificate

```bash
openssl x509 -in server.crt -noout -subject -issuer -dates
```

### Validate Apache configuration

```bash
apachectl configtest
```

### Validate Nginx configuration

```bash
nginx -t
```

## Troubleshooting notes

HTTP 401/403 indicate application or access-control responses, not necessarily a network failure. Do not use curl -k as a permanent fix for certificate errors.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
