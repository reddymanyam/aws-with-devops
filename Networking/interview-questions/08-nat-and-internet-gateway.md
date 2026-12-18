# 08. NAT and internet gateways

### Q1. What is NAT?

**Answer:** Network Address Translation changes IP addresses in packets, often to allow private hosts to access external networks.

### Q2. What is PAT?

**Answer:** Port Address Translation distinguishes connections by translating transport ports as well as addresses, allowing many hosts to share a public IP.

### Q3. What is an AWS Internet Gateway?

**Answer:** A VPC attachment that enables internet connectivity for appropriately routed and addressed resources.

### Q4. What is a public subnet?

**Answer:** A subnet with a direct route to an internet gateway. Instances still need suitable public addressing and security rules for IPv4 internet reachability.

### Q5. What is a public NAT Gateway?

**Answer:** An AWS-managed NAT resource in a public subnet with an Elastic IP, used for outbound IPv4 connectivity from private subnets.

### Q6. Can internet clients initiate connections through a NAT Gateway to private EC2?

**Answer:** No. Use an appropriate inbound entry point such as a public load balancer for that requirement.

### Q7. Does traffic between two subnets in the same VPC require NAT?

**Answer:** Normally no. The VPC local route handles communication, subject to routing and security controls.

### Q8. Where does a NAT Gateway get its IP?

**Answer:** Its private IP comes from its own subnet; a public NAT Gateway also uses an Elastic IP.

### Q9. Why deploy NAT Gateways in multiple AZs?

**Answer:** For zonal resilience and to avoid unnecessary cross-AZ traffic; balance this against cost.
