# 11. Network troubleshooting

### Q1. What is your troubleshooting order?

**Answer:** Check interface and IP, routes, reachability, DNS, transport port, application, then security rules and packet captures.

### Q2. Does ping failure prove a server is down?

**Answer:** No. ICMP can be blocked while TCP services remain available. Test the actual service using curl or nc.

### Q3. What is traceroute?

**Answer:** A tool that uses increasing TTL values to discover responding hops. Missing hop replies do not necessarily indicate a broken path.

### Q4. What is mtr?

**Answer:** A tool combining repeated reachability probes with path discovery. Intermediate loss without downstream loss may reflect ICMP rate limiting.

### Q5. How do you test TCP port 443?

**Answer:** Run `nc -zv example.com 443`; use `curl -Iv https://example.com` to test TLS and HTTP as well.

### Q6. How do you capture HTTPS connection packets?

**Answer:** On an authorized host run `sudo tcpdump -nn -i ens3 -c 30 'tcp port 443'`. Captures can contain sensitive metadata.

### Q7. How do you bypass DNS for a specific curl test?

**Answer:** Use `curl -Iv --resolve example.com:443:192.0.2.10 https://example.com` with the actual authorized server IP. This preserves hostname and SNI.

### Q8. How do you diagnose a TCP handshake timeout?

**Answer:** Capture on both endpoints if authorized. Check whether SYN arrives, whether SYN-ACK leaves and whether it returns; inspect routes and filtering.
