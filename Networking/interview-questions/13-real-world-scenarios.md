# 13. Real-world DevOps scenarios

### Q1. An EC2 private instance cannot install packages. What do you check?

**Answer:** Check IP and DNS, private route to NAT Gateway, NAT public subnet route to IGW, NAT status and EIP, SG egress and NACL return rules. Test with curl and dig.

### Q2. SSH works but the website times out. What do you do?

**Answer:** Check `ss -tlnp`, local curl, Apache or Nginx status, host firewall, SG port 443, NACL and external routing. SSH success only proves its own path works.

### Q3. A website works locally but not remotely. Why?

**Answer:** Check whether the service binds only to loopback, then verify firewall, security groups, public address and route. Test from another authorized host.

### Q4. A domain points to the old server after migration. Why?

**Answer:** Compare authoritative DNS answers and recursive cache answers using dig. Check TTL, A/AAAA records and delegation. Avoid assuming every resolver updates instantly.

### Q5. A Kubernetes pod resolves DNS on one node but not another. How do you investigate?

**Answer:** Compare pod resolv.conf, query the DNS service IP from both nodes, inspect CoreDNS endpoints, CNI routes, kube-proxy or equivalent dataplane, NetworkPolicies and node firewalls.

### Q6. A load balancer returns 502. What do you check?

**Answer:** Inspect target health, backend port and protocol, listener configuration, backend logs and network permissions. Test the backend directly from an authorized network.

### Q7. Two VPC subnets cannot communicate. What do you check?

**Answer:** Verify nonoverlapping CIDRs, local or custom routes, SG rules, both NACL directions, host firewall and application listener. NAT is normally unnecessary.

### Q8. A server has two NICs and replies leave the wrong NIC. What do you check?

**Answer:** Inspect `ip route`, `ip rule`, source-specific route lookups and reverse-path filtering. Consider policy routing instead of blindly changing default routes.

### Q9. An HTTPS certificate expired. How do you recover?

**Answer:** Inspect served certificate with openssl, check renewal logs and certificate paths, renew using the configured CA client, validate server configuration and reload safely. Verify externally.

### Q10. A TCP SYN reaches the server but no SYN-ACK is seen. What next?

**Answer:** Check listener, destination address, host firewall and return route. Capture on relevant interfaces; a missing response alone does not establish the cause.

### Q11. An AWS subnet is running out of IPs. What do you do?

**Answer:** Inspect available addresses and ENI consumers, remove only confirmed unused resources, plan additional nonoverlapping subnets and migrate or scale workloads as appropriate.

### Q12. A VM is behind NAT and a colleague cannot SCP into it. Why?

**Answer:** Unsolicited inbound traffic may lack a forwarding mapping. Use authorized port forwarding, VPN, bastion or initiate transfer from the VM; confirm SSH permissions and firewall.
