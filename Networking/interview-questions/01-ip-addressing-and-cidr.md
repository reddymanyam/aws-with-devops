# 01. IP addressing and CIDR

### Q1. What is an IP address?

**Answer:** A logical network-layer address used to identify a network interface and route packets. IPv4 has 32 bits; IPv6 has 128 bits.

### Q2. What is a subnet mask?

**Answer:** It separates network bits from host bits. A /24 has 24 network bits and mask 255.255.255.0.

### Q3. How do you determine whether two IPv4 addresses are on the same subnet?

**Answer:** Apply the subnet mask using bitwise AND to both addresses and compare network addresses. The host also consults its routing table.

### Q4. Are 192.168.1.10/24 and 192.168.2.10/24 on the same subnet?

**Answer:** No. Their networks are 192.168.1.0/24 and 192.168.2.0/24. Communication normally requires routing.

### Q5. What is the difference between 127.0.0.1 and 0.0.0.0?

**Answer:** 127.0.0.1 is loopback. In a server bind, 0.0.0.0 means all local IPv4 interfaces; it does not bypass firewalls.

### Q6. What are private IPv4 ranges?

**Answer:** 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16. They are not globally routed on the public internet.

### Q7. How do you inspect IP addresses on Linux?

**Answer:** Run `ip -br addr` for a summary and `ip addr show dev ens3` for details.

### Q8. Why does an EC2 public IP not appear in ip addr?

**Answer:** AWS normally maps public IPv4 to the ENI private IPv4 at the internet gateway. The guest OS sees the private address.
