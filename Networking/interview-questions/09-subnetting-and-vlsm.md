# 09. Subnetting and VLSM

### Q1. How many addresses are in a /26?

**Answer:** 2\^(32-26) = 64 total; 62 conventional usable host addresses or 59 usable in a standard AWS subnet.

### Q2. Split 192.168.10.0/24 into four equal subnets.

**Answer:** Use /26: 192.168.10.0, .64, .128 and .192, each with 64 total addresses.

### Q3. What is VLSM?

**Answer:** Variable Length Subnet Masking allocates different prefix lengths according to host requirements, reducing wasted address space.

### Q4. What prefix fits 100 conventional IPv4 hosts?

**Answer:** /25 gives 128 total and 126 conventional usable addresses; it also gives 123 usable in standard AWS subnets.

### Q5. Which five addresses does AWS reserve in 10.0.1.0/24?

**Answer:** 10.0.1.0 network, .1 VPC router, .2 reserved for DNS, .3 future use, and .255 broadcast reservation.

### Q6. What is the smallest standard AWS IPv4 subnet?

**Answer:** /28, with 16 total and 11 usable addresses. AWS does not support /29 as a normal VPC subnet.

### Q7. Can AWS subnets overlap within a VPC?

**Answer:** No. Each subnet CIDR must be within a VPC CIDR and must not overlap another subnet in that VPC.

### Q8. Why plan extra subnet capacity for EKS?

**Answer:** Pods and nodes may consume VPC addresses depending on CNI configuration. Load balancers and other ENIs also consume addresses.
