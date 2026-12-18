# 04. DNS

[Back to notes index](README.md)

## Overview

DNS maps names to records. A recursive resolver uses cached answers or queries root, TLD and authoritative servers. TTL controls caching. A and AAAA store IPv4 and IPv6 addresses; CNAME aliases names; MX identifies mail servers; TXT stores text; NS identifies nameservers; PTR supports reverse lookup; SRV describes services.

## DNS resolution from start to finish
DNS is a distributed naming system, not a single global server. Applications may use a browser cache, operating-system resolver, local hosts file or their own DNS implementation. A recursive resolver returns cached answers or follows delegations: root servers point to TLD servers, TLD servers point to authoritative nameservers, and authoritative servers provide zone records. The resolver returns the result and caches it according to TTL.

| Record | Example purpose |
|---|---|
| A / AAAA | IPv4 / IPv6 address |
| CNAME | Alias to another DNS name |
| MX | Mail exchanger and priority |
| TXT | Verification and email policy data |
| NS | Authoritative nameservers |
| PTR | Reverse address lookup |
| SRV | Service target and port |
| SOA | Zone authority and timing metadata |

DNS commonly uses UDP 53 and also TCP 53, including for large or truncated responses. DNS over TLS and HTTPS are alternative transports. TTL 300 means a cached answer may remain for five minutes; lowering TTL before a migration can reduce stale-cache duration, but previously cached records retain their earlier TTL. NXDOMAIN means the queried name does not exist; SERVFAIL indicates resolution failure; NOERROR with no answer may mean the requested record type is absent.

`/etc/resolv.conf` lists resolvers or a local stub. `/etc/nsswitch.conf` controls system lookup sources such as files and DNS. `dig` queries DNS directly, whereas `getent hosts` follows system name-service configuration. Route 53 provides public/private hosted zones and routing policies. Kubernetes CoreDNS resolves service names such as `web.default.svc.cluster.local` using the cluster's configured DNS domain.
## Visual workflow

```mermaid
flowchart TD
    Client --> Resolver[Recursive resolver]
    Resolver --> Root[Root DNS]
    Resolver --> TLD[TLD DNS]
    Resolver --> Auth[Authoritative DNS]
    Auth --> Resolver
    Resolver --> Client
```

## Practical command reference

| Command | Purpose |
|---|---|
| `dig example.com A` | IPv4 answer and TTL |
| `dig example.com AAAA` | IPv6 answer |
| `dig example.com MX` | Mail records |
| `dig @1.1.1.1 example.com` | Compare a public resolver |
| `dig +trace example.com` | Follow delegations directly |
| `dig -x 8.8.8.8` | Reverse lookup |
| `getent hosts example.com` | System resolver result |

In `dig` output, inspect status, ANSWER SECTION, TTL, SERVER and query time. Public resolvers may be blocked or unable to resolve private zones; use the configured internal resolver for private names.

## AWS and DevOps application

Route 53 provides managed DNS. CoreDNS resolves Kubernetes service names.

## Hands-on practice and answered interview scenarios

**Scenario:** IP connectivity works but a hostname fails. Inspect `/etc/resolv.conf`, query the configured resolver, compare `getent` and `dig`, and verify authoritative records if public DNS is involved. **Interview:** Does DNS carry the web page? No; it supplies naming information used to establish a separate connection.

**Lab:** Query A, AAAA, NS and MX records for example.com. Record TTL and status; repeat the query and observe caching where applicable.

## Key takeaway

If IP connectivity works but names fail, inspect resolver settings and compare DNS responses. dig bypasses /etc/hosts for the queried name.
