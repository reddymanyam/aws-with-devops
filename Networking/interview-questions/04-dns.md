# 04. DNS

### Q1. What is DNS?

**Answer:** A distributed naming system that resolves names into records such as IP addresses and mail routing information.

### Q2. Explain DNS resolution.

**Answer:** A client asks a recursive resolver. On a cache miss the resolver may query root, TLD and authoritative servers, then cache and return the answer.

### Q3. What are A, AAAA and CNAME records?

**Answer:** A maps a name to IPv4, AAAA to IPv6, and CNAME aliases a name to another DNS name.

### Q4. What are MX, TXT, NS and PTR records?

**Answer:** MX identifies mail exchangers; TXT carries text; NS identifies authoritative nameservers; PTR commonly supports reverse DNS.

### Q5. What is TTL?

**Answer:** The time in seconds a DNS record may be cached. Old answers can remain until their cached TTL expires.

### Q6. What is the difference between dig and getent?

**Answer:** `dig` queries DNS directly; `getent hosts` uses the OS name-service configuration, which may include /etc/hosts.

### Q7. Why can ping to an IP work but domain resolution fail?

**Answer:** IP connectivity may be fine while the resolver is unreachable or misconfigured. Check `cat /etc/resolv.conf`, `dig example.com` and `getent hosts example.com`.

### Q8. What is CoreDNS in Kubernetes?

**Answer:** A cluster DNS service that resolves Kubernetes service names and forwards other queries according to its configuration.

### Q9. What is Route 53?

**Answer:** AWS managed DNS supporting hosted zones, records, routing policies and health checks.
