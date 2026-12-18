# 07. Firewalls and security

### Q1. What is a firewall?

**Answer:** A mechanism that permits or blocks network traffic based on rules such as addresses, protocols, ports and connection state.

### Q2. What is a stateful firewall?

**Answer:** It tracks connections and can allow associated return traffic automatically. Stateless filtering evaluates packets independently.

### Q3. What is firewalld?

**Answer:** A Linux firewall management service using zones and rules. Inspect with `firewall-cmd --list-all` and `firewall-cmd --get-active-zones`.

### Q4. What is runtime versus permanent firewalld configuration?

**Answer:** Runtime rules apply now; permanent rules survive reloads and reboot. Permanent changes normally need reload to become active.

### Q5. Does opening a firewall port start a service?

**Answer:** No. A process must listen on that port. Verify with `ss -tlnp`.

### Q6. What is the difference between AWS Security Groups and NACLs?

**Answer:** Security Groups are stateful, apply to associated interfaces and have allow rules. NACLs are stateless subnet controls with ordered allow and deny rules.

### Q7. Why do NACLs need ephemeral port rules?

**Answer:** Return traffic must independently match the opposite-direction rules, often using the client ephemeral port range.

### Q8. How would you troubleshoot blocked HTTPS?

**Answer:** Check listener, local curl, host firewall, Security Group, NACL and routes. Test externally; do not disable the firewall blindly.
