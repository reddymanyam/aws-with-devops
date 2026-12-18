# 06. HTTP, HTTPS and TLS

[Back to notes index](README.md)

## Overview

HTTP is a request-response application protocol. HTTPS protects HTTP using TLS, providing confidentiality, integrity and authentication. Certificates bind identities to public keys; private keys must remain secret. Modern TLS negotiates symmetric session keys using authenticated key exchange.

## HTTP requests, responses and TLS
HTTP is an application protocol. A request includes a method, target, headers and optionally a body. GET retrieves a representation, POST submits data, PUT replaces a resource representation, PATCH applies partial changes and DELETE requests removal. A response includes a status, headers and optional body.

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 301 / 302 | Redirect |
| 400 / 401 / 403 | Bad request / authentication required / forbidden |
| 404 | Resource not found |
| 500 | Server error |
| 502 / 503 / 504 | Bad gateway / unavailable / gateway timeout |

HTTPS uses TLS to protect HTTP. TLS provides confidentiality, integrity and server authentication (client authentication is optional). SSL is obsolete terminology. A certificate includes a public key, subject alternative names (SAN), issuer, validity and signature. The browser checks trust chain, hostname and validity. The private key must remain secret. Modern TLS uses authenticated key exchange to derive symmetric session keys; the public key does not encrypt every application message.

A simplified TLS 1.3 flow is ClientHello (supported parameters and key share), ServerHello (selected parameters and key share), server authentication using certificate and signature, Finished messages, then encrypted application data. SNI lets a client specify the desired hostname so a server can select a certificate. TLS termination can occur at Apache, Nginx or a load balancer; the upstream connection may use HTTP or HTTPS depending on requirements.

Example Apache TLS virtual host (lab paths must point to real certificate files):
```apache
<VirtualHost *:443>
    ServerName example.com
    DocumentRoot /var/www/html
    SSLEngine on
    SSLCertificateFile /path/to/fullchain.pem
    SSLCertificateKeyFile /path/to/privkey.pem
</VirtualHost>
```

## Visual workflow

```mermaid
sequenceDiagram
    participant C as Browser
    participant S as HTTPS server
    C->>S: ClientHello
    S-->>C: ServerHello and authentication
    C->>S: Finished
    C->>S: Encrypted HTTP request
    S-->>C: Encrypted HTTP response
```

## Practical command reference

| Command | Purpose |
|---|---|
| `curl -Iv https://example.com` | Inspect TLS and HTTP headers |
| `openssl s_client -connect example.com:443 -servername example.com` | Inspect TLS handshake and chain |
| `openssl x509 -in cert.pem -noout -dates -subject -issuer` | Inspect local certificate |
| `apachectl configtest` | Validate Apache configuration |

Check DNS, TCP listener, certificate chain and hostname before blaming the application. Do not use `curl -k` as a permanent solution to certificate errors.

## AWS and DevOps application

An AWS ALB can terminate TLS using a certificate, then forward requests to targets.

## Hands-on practice and answered interview scenarios

**Scenario:** A certificate is valid but the browser reports a hostname mismatch. Check SAN and SNI; the server may present the wrong virtual-host certificate. **Scenario:** HTTPS returns 502. TLS may be fine; inspect reverse proxy upstream health and logs.

**Lab:** Run `curl -Iv https://example.com` and identify certificate verification, negotiated protocol and response status. Inspect the certificate dates with OpenSSL.

## Key takeaway

Check listener, certificate expiration, SAN hostname, trust chain and reverse proxy configuration.
