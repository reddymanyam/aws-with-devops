# 10. DHCP and IP allocation

### Q1. What is DHCP?

**Answer:** Dynamic Host Configuration Protocol automatically supplies IP configuration such as address, prefix, gateway and DNS servers.

### Q2. Explain DORA.

**Answer:** Discover, Offer, Request, Acknowledge: the client discovers a server, receives an offer, requests it and receives confirmation.

### Q3. Which ports does DHCPv4 use?

**Answer:** UDP 67 on the server and UDP 68 on the client.

### Q4. What is a DHCP lease?

**Answer:** A time-limited allocation. Clients normally attempt renewal before expiration, often at T1 (50 percent of lease duration).

### Q5. What is DHCP relay?

**Answer:** A mechanism forwarding DHCP messages between clients and servers on different networks when broadcasts cannot cross routers.

### Q6. How do you inspect DHCP settings on Rocky Linux?

**Answer:** Use `nmcli -f GENERAL,IP4,DHCP4 device show ens3` and `journalctl -u NetworkManager`.

### Q7. What is an AWS DHCP options set?

**Answer:** A VPC configuration controlling options such as DNS servers and domain name delivered to instances.

### Q8. Why should you avoid renewing DHCP blindly over SSH?

**Answer:** A lease change or interface interruption may disconnect your session. Use console access and a recovery plan.
