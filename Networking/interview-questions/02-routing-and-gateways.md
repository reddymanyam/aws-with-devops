# 02. Routing and gateways

### Q1. What is a routing table?

**Answer:** A collection of destination prefixes and next hops or interfaces used to select packet paths. Inspect it with `ip route`.

### Q2. What is a default gateway?

**Answer:** The next-hop router used when no more specific route matches. The IPv4 default route is 0.0.0.0/0.

### Q3. What is longest prefix match?

**Answer:** The most specific matching destination prefix wins. A /24 route beats a matching /16 route, regardless of ordinary route metrics.

### Q4. What is a route metric?

**Answer:** A preference value used among otherwise equivalent routes. Lower metrics are generally preferred.

### Q5. How do you identify the selected route?

**Answer:** Run `ip route get 8.8.8.8`. Inspect via, dev and src for next hop, interface and preferred source address.

### Q6. Does the destination IP become the gateway IP?

**Answer:** No. The Ethernet destination is normally the gateway MAC; the IP destination remains the remote host unless translation occurs.

### Q7. Which route handles 172.16.90.50 if ens4 has 172.16.64.0/18?

**Answer:** The connected /18 route via ens4, because the third octet falls between 64 and 127.

### Q8. Why might two default routes cause problems?

**Answer:** Unexpected egress or asymmetric routing can occur. Inspect `ip route` and `ip rule`; use appropriate metrics or policy routing.
