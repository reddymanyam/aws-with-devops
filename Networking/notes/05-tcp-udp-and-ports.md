# 05. TCP, UDP and Ports

[Back to notes index](README.md)

## Overview

TCP provides a reliable ordered byte stream with acknowledgments and retransmissions. Its connection starts with SYN, SYN-ACK, ACK. UDP sends datagrams without built-in delivery guarantees. Ports identify transport endpoints; clients commonly use ephemeral source ports.

## Transport protocols and sockets
TCP provides a reliable ordered byte stream using sequence numbers, acknowledgments, retransmissions, flow control and congestion control. The three-way handshake establishes connection state. Closing commonly uses FIN and ACK in each direction; RST aborts a connection. UDP sends individual datagrams without built-in retransmission, ordering or connection establishment. Applications can add reliability themselves; QUIC, used by HTTP/3, runs over UDP.

A port is a 16-bit transport identifier (0–65535). A TCP connection is distinguished by protocol, source IP/port and destination IP/port. For example, 192.168.1.50:51524 connects to 192.168.1.100:22. Many clients can use the same server port because their connection tuples differ. Linux ephemeral ranges are configurable (`cat /proc/sys/net/ipv4/ip_local_port_range`). IANA ranges: 0–1023 well-known, 1024–49151 registered, 49152–65535 dynamic/private.

| Service | Common port/protocol |
|---|---|
| SSH | 22 TCP |
| DNS | 53 UDP/TCP |
| DHCPv4 | 67/68 UDP |
| HTTP / HTTPS | 80/443 TCP; HTTP/3 uses UDP 443 |
| SMTP / IMAP | 25/143 TCP |
| NTP | 123 UDP |
| MySQL / PostgreSQL | 3306/5432 TCP |
| Redis / MongoDB | 6379/27017 TCP |

A socket is an OS communication endpoint. LISTEN means a TCP socket accepts connection attempts; ESTABLISHED means a connection exists; TIME-WAIT protects against delayed packets after closure. UDP sockets do not use the TCP handshake. Binding to 127.0.0.1 restricts access to loopback; 0.0.0.0 binds all local IPv4 interfaces. Neither binding nor a firewall rule alone guarantees external access.
## Visual workflow

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: SYN
    S-->>C: SYN-ACK
    C->>S: ACK
    C->>S: Application data
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ss -tlnp` | TCP listeners and processes |
| `ss -ulnp` | UDP bound sockets |
| `ss -tn state established` | Established TCP connections |
| `nc -zv -w 3 example.com 443` | Test TCP connectivity |
| `lsof -i :8080` | Identify processes using port |

`ss` flags: t TCP, u UDP, l listening, n numeric, p process. Netcat success establishes TCP but does not validate HTTP or TLS. Refused often means no listener or active rejection; timeout means no timely response and requires further investigation.

## AWS and DevOps application

Security groups and host firewalls must permit the appropriate protocol and port.

## Hands-on practice and answered interview scenarios

**Lab:** On a disposable VM run `python3 -m http.server 8080 --bind 127.0.0.1` in one terminal and `curl http://127.0.0.1:8080` in another. Inspect `ss -tlnp`; stop the server with Ctrl+C. **Scenario:** Local curl succeeds but remote curl fails. Check binding, routes and firewalls. **Interview:** Why can thousands of clients connect to port 443? Their connection tuples differ.

## Key takeaway

Connection refused may indicate no listener or active rejection; timeout may indicate filtering or connectivity issues.
