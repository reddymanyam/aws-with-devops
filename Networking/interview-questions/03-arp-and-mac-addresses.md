# 03. ARP and MAC addresses

### Q1. What is ARP?

**Answer:** Address Resolution Protocol maps an IPv4 next-hop address to a link-layer address on the local network.

### Q2. What is a MAC address?

**Answer:** A link-layer identifier used for Ethernet frame delivery. It is distinct from an IP address and can be virtual or changed.

### Q3. How does ARP work?

**Answer:** The sender checks its neighbor cache, broadcasts an ARP request if needed, receives a reply and caches the mapping.

### Q4. Does ARP resolve a remote internet server MAC?

**Answer:** No. For off-link destinations the host resolves its local next-hop router MAC instead.

### Q5. Do MAC addresses remain the same across routers?

**Answer:** No. Routers normally remove the incoming link-layer frame and create a new frame for the next link.

### Q6. How do you inspect the ARP cache?

**Answer:** Use `ip neigh` or `ip neigh show dev ens3`. FAILED can indicate unresolved neighbors; STALE is not necessarily an error.

### Q7. What is ARP spoofing?

**Answer:** An attacker supplies misleading ARP mappings to redirect local traffic. Segmentation, switch protections and encrypted protocols help mitigate it.

### Q8. What replaces ARP in IPv6?

**Answer:** Neighbor Discovery Protocol, using ICMPv6 messages.
