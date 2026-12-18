# 05. TCP, UDP and ports

### Q1. What is the difference between TCP and UDP?

**Answer:** TCP provides a reliable ordered byte stream with connection establishment. UDP provides datagrams without built-in delivery guarantees or ordering.

### Q2. Explain the TCP three-way handshake.

**Answer:** Client sends SYN, server replies SYN-ACK, client sends ACK. This establishes TCP connection state and initial sequence numbers.

### Q3. What is a port?

**Answer:** A transport-layer number used to identify an application endpoint. TCP and UDP have separate port spaces.

### Q4. What is an ephemeral port?

**Answer:** A temporary client-side port usually chosen by the OS. Inspect Linux range with `sysctl net.ipv4.ip_local_port_range`.

### Q5. What identifies a TCP connection?

**Answer:** Source IP, source port, destination IP and destination port, together with the transport protocol.

### Q6. How do you find a listening process?

**Answer:** Run `sudo ss -tulnp`. The flags select TCP, UDP, listening sockets, numeric output and process information.

### Q7. What is the difference between connection refused and timeout?

**Answer:** Refused often indicates no listener or an active rejection. Timeout means no timely response, possibly due to filtering, routing or host failure.

### Q8. Can DNS use TCP? Can HTTPS use UDP?

**Answer:** Yes. DNS uses both UDP and TCP. HTTP/3 uses QUIC over UDP, typically port 443.

### Q9. Why does a service bound to localhost fail from another machine?

**Answer:** It accepts connections only through loopback. Use an appropriate bind address and restrict access through security controls.
