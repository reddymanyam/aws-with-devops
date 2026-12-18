# Complete Networking Notes

# 01. IP Addressing and CIDR

[Back to notes index](README.md)

## Overview

An IPv4 address contains 32 bits divided into four octets. A prefix such as /24 identifies the network bits. Apply the subnet mask to the address using bitwise AND to find the network. Hosts on the same connected subnet can normally communicate directly.

## How an IPv4 address works
An IP address identifies a network-layer endpoint. It is not a permanent hardware identifier. IPv4 uses four octets, each ranging from 0 to 255. For example, 192.168.1.10 is `11000000.10101000.00000001.00001010` in binary. A subnet mask separates network bits from host bits. A /24 has 24 network bits and eight host bits; its mask is 255.255.255.0. Applying bitwise AND to the address and mask gives the network address. The remaining bits identify addresses inside that network.

| Prefix | Mask | Total addresses |
|---|---|---:|
| /16 | 255.255.0.0 | 65536 |
| /18 | 255.255.192.0 | 16384 |
| /21 | 255.255.248.0 | 2048 |
| /24 | 255.255.255.0 | 256 |

For 164.52.203.206/21, the third octet has blocks of eight. 203 falls in 200–207, so the network is 164.52.200.0 and broadcast is 164.52.207.255. For 172.16.102.81/18, blocks are 64; the network is 172.16.64.0 and broadcast is 172.16.127.255. These are illustrative dual-interface Linux configurations. Conventional broadcast subnets reserve network and broadcast addresses; /31 point-to-point and /32 host routes are exceptions.

Private IPv4 ranges are 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16. Public addresses may be globally routed, but reachability still depends on routing and security. 127.0.0.1 is loopback; 0.0.0.0 in a server bind means all local IPv4 addresses. IPv6 uses 128 bits and is covered later.

## Visual workflow

```mermaid
flowchart TD
    Host A --> Decision{Destination on-link?}
    Decision -->|Yes| Neighbor[Resolve destination MAC]
    Decision -->|No| Gateway[Resolve gateway MAC]
```

## Practical command reference

| Command | Interpretation |
|---|---|
| `ip -br addr` | Compact interface names, state and addresses |
| `ip link show ens3` | MAC, MTU and link flags |
| `ip -4 addr show` | IPv4 addresses and prefixes |
| `ip route get 192.168.1.20` | Actual route and source selection |

`UP` means administratively enabled; `LOWER_UP` indicates lower-layer carrier. `scope host` is local-only; `scope link` is link-local; `scope global` does not necessarily mean public internet. MTU is the maximum IP packet size normally carried by the interface.

## AWS and DevOps application

An EC2 private IP belongs to its ENI subnet. Choose non-overlapping CIDRs.

## Hands-on practice and answered interview scenarios

Calculate the network, broadcast and ordinary usable range of 192.168.5.130/26. **Answer:** .128, .191, .129–.190. Verify using Python: `python3 -c "import ipaddress; print(ipaddress.ip_interface('192.168.5.130/26').network)"`.

**Scenario:** Two hosts have addresses 192.168.1.10/24 and 192.168.2.10/24. Can they communicate directly? Normally no; a route through a router is needed. A mismatched mask can cause asymmetric on-link decisions.

## Key takeaway

If a host is unreachable, check its prefix and interface state before changing routes.


---

# 02. Routing and Gateways

[Back to notes index](README.md)

## Overview

Linux selects routes using destination prefixes and routing policy. Within a routing table, the longest matching prefix wins; metrics distinguish otherwise equivalent routes. A connected route reaches a destination directly; a gateway is a next hop. The default route is 0.0.0.0/0.

## How Linux chooses a path
A router forwards packets between networks. A gateway is the next-hop router used for a particular route. Linux first consults routing policy rules, then the selected routing table. Within a table, the longest matching destination prefix wins; metrics help select otherwise equivalent routes. A default route matches every IPv4 destination but is least specific.

```text
default via 164.52.200.1 dev ens3 metric 100
164.52.200.0/21 dev ens3 scope link src 164.52.203.206
172.16.64.0/18 dev ens4 scope link src 172.16.102.81
```

`via` identifies the next hop, `dev` the output interface, `src` the preferred source, and `scope link` a directly connected route. `proto kernel` often marks automatically installed connected routes; `proto static` indicates a static route. For 172.16.90.50, ens4 wins; for 164.52.205.100, ens3 wins directly; for 8.8.8.8, the default gateway wins. The packet destination stays 8.8.8.8 while the Ethernet frame targets the gateway MAC.

| Destination prefix | Next hop |
|---|---|
| 10.0.0.0/8 | A |
| 10.10.0.0/16 | B |
| 10.10.20.0/24 | C |
| 0.0.0.0/0 | D |

10.10.20.50 selects C even if D has a lower metric. Multiple routing tables and source-based policy rules can alter the lookup; use `ip rule` to inspect them. Return routes are equally important: a packet reaching its destination does not guarantee the response can return.
## Visual workflow

```mermaid
flowchart TD
    Packet --> Policy[Routing policy]
    Policy --> Table[Selected routing table]
    Table --> Match[Longest prefix match]
    Match --> Hop[Interface and next hop]
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ip route show table all` | Inspect all routing tables |
| `ip rule show` | Inspect policy selection |
| `ip route get 172.16.90.50` | Verify private destination route |
| `ip route get 8.8.8.8` | Verify default path |

On a disposable lab VM only, `ip route add 10.20.0.0/16 via 192.168.1.1` installs a temporary route if that gateway is reachable. Remove it with `ip route del 10.20.0.0/16`. Do not replace a remote server's default route without console access.

## AWS and DevOps application

VPC route tables also use longest prefix matching. OS and VPC routes are separate layers.

## Hands-on practice and answered interview scenarios

**Scenario:** A server can reach its local subnet but not the internet. Check `ip route`, gateway neighbor state and upstream connectivity before changing DNS. **Question:** Does a default route guarantee internet access? No: the next hop, upstream routes, NAT and security must also work.

**Lab:** Compare `ip route get` for a local IP, a remote IP and your own IP. Identify the interface, preferred source and whether a gateway is used.

## Key takeaway

Check the selected interface, source IP and next hop with ip route get.


---

# 03. ARP and MAC Addresses

[Back to notes index](README.md)

## Overview

MAC addresses identify link-layer endpoints. ARP resolves an IPv4 next-hop address to a MAC address. A host checks its neighbor cache, broadcasts an ARP request if needed, and learns the reply. Routers replace link-layer headers at each hop.

## Ethernet and ARP in detail
Ethernet frames carry source and destination MAC addresses. A MAC address is commonly 48 bits, written as six hexadecimal pairs. IP packets are carried inside frames. Switches forward frames within a Layer 2 network using learned MAC addresses; routers forward IP packets between networks.

ARP (Address Resolution Protocol) resolves an IPv4 address to a link-layer address on the local network. The sender first checks its neighbor cache. If no usable entry exists, it broadcasts an ARP request to ff:ff:ff:ff:ff:ff. The owner normally responds with a unicast ARP reply. The sender stores the mapping and transmits the frame. ARP requests are not normally forwarded by routers. IPv6 uses Neighbor Discovery rather than ARP.

For host 192.168.1.10 sending to 192.168.1.20/24, ARP resolves .20. For a remote destination 8.8.8.8, ARP resolves the local gateway, for example .1. Each router removes the old link-layer header and constructs a new one for its next hop; IP addresses normally stay unchanged except for NAT.

| Neighbor state | Meaning |
|---|---|
| REACHABLE | Recently confirmed |
| STALE | Cached, not recently confirmed; not necessarily broken |
| DELAY / PROBE | Reachability verification underway |
| INCOMPLETE | Resolution pending |
| FAILED | Resolution unsuccessful |
| PERMANENT | Manually fixed entry |

ARP has no inherent authentication. Duplicate IPs and forged ARP replies can disrupt local connectivity. Managed switches and cloud virtual networks may provide protections; never assume physical Ethernet behavior is identical in every cloud.
## Visual workflow

```mermaid
sequenceDiagram
    participant A as Host A
    participant B as Next hop
    A->>B: Broadcast ARP request
    B-->>A: ARP reply with MAC
    A->>B: Ethernet frame carrying IP packet
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ip neigh show` | Neighbor cache |
| `ip neigh show dev ens3` | Entries on one interface |
| `arp -n` | Legacy IPv4 ARP display |
| `sudo arping -c 3 -I ens3 192.168.1.1` | Test an authorized local IPv4 neighbor |
| `sudo tcpdump -nn -i ens3 -c 10 arp` | Observe ARP frames |

Use the actual local gateway rather than the example address. A failed neighbor lookup can indicate wrong VLAN, wrong prefix, disconnected link or unavailable neighbor.

## AWS and DevOps application

Virtual cloud networking may abstract Ethernet behavior; neighbor diagnostics still help.

## Hands-on practice and answered interview scenarios

**Scenario:** `ip neigh` shows FAILED for the default gateway. Check interface carrier, subnet and gateway assignment first. DNS changes cannot repair this failure.

**Lab:** Record `ip neigh`, ping your authorized gateway twice, then compare the cache. **Interview:** Why does the remote server MAC not appear in the local ARP cache? Because only the local next hop needs a link-layer address.

## Key takeaway

INCOMPLETE or FAILED neighbors may indicate link, VLAN or address problems. STALE is not necessarily an error.


---

# 04. DNS

[Back to notes index](README.md)

## Overview

DNS maps names to records. A recursive resolver uses cached answers or queries root, TLD and authoritative servers. TTL controls caching. A and AAAA store IPv4 and IPv6 addresses; CNAME aliases names; MX identifies mail servers; TXT stores text; NS identifies nameservers; PTR supports reverse lookup; SRV describes services.

## DNS resolution from start to finish
DNS is a distributed naming system, not a single global server. Applications may use a browser cache, operating-system resolver, local hosts file or their own DNS implementation. A recursive resolver returns cached answers or follows delegations: root servers point to TLD servers, TLD servers point to authoritative nameservers, and authoritative servers provide zone records. The resolver returns the result and caches it according to TTL.

| Record | Example purpose |
|---|---|
| A / AAAA | IPv4 / IPv6 address |
| CNAME | Alias to another DNS name |
| MX | Mail exchanger and priority |
| TXT | Verification and email policy data |
| NS | Authoritative nameservers |
| PTR | Reverse address lookup |
| SRV | Service target and port |
| SOA | Zone authority and timing metadata |

DNS commonly uses UDP 53 and also TCP 53, including for large or truncated responses. DNS over TLS and HTTPS are alternative transports. TTL 300 means a cached answer may remain for five minutes; lowering TTL before a migration can reduce stale-cache duration, but previously cached records retain their earlier TTL. NXDOMAIN means the queried name does not exist; SERVFAIL indicates resolution failure; NOERROR with no answer may mean the requested record type is absent.

`/etc/resolv.conf` lists resolvers or a local stub. `/etc/nsswitch.conf` controls system lookup sources such as files and DNS. `dig` queries DNS directly, whereas `getent hosts` follows system name-service configuration. Route 53 provides public/private hosted zones and routing policies. Kubernetes CoreDNS resolves service names such as `web.default.svc.cluster.local` using the cluster's configured DNS domain.
## Visual workflow

```mermaid
flowchart TD
    Client --> Resolver[Recursive resolver]
    Resolver --> Root[Root DNS]
    Resolver --> TLD[TLD DNS]
    Resolver --> Auth[Authoritative DNS]
    Auth --> Resolver
    Resolver --> Client
```

## Practical command reference

| Command | Purpose |
|---|---|
| `dig example.com A` | IPv4 answer and TTL |
| `dig example.com AAAA` | IPv6 answer |
| `dig example.com MX` | Mail records |
| `dig @1.1.1.1 example.com` | Compare a public resolver |
| `dig +trace example.com` | Follow delegations directly |
| `dig -x 8.8.8.8` | Reverse lookup |
| `getent hosts example.com` | System resolver result |

In `dig` output, inspect status, ANSWER SECTION, TTL, SERVER and query time. Public resolvers may be blocked or unable to resolve private zones; use the configured internal resolver for private names.

## AWS and DevOps application

Route 53 provides managed DNS. CoreDNS resolves Kubernetes service names.

## Hands-on practice and answered interview scenarios

**Scenario:** IP connectivity works but a hostname fails. Inspect `/etc/resolv.conf`, query the configured resolver, compare `getent` and `dig`, and verify authoritative records if public DNS is involved. **Interview:** Does DNS carry the web page? No; it supplies naming information used to establish a separate connection.

**Lab:** Query A, AAAA, NS and MX records for example.com. Record TTL and status; repeat the query and observe caching where applicable.

## Key takeaway

If IP connectivity works but names fail, inspect resolver settings and compare DNS responses. dig bypasses /etc/hosts for the queried name.


---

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


---

# 06. HTTP, HTTPS and TLS

[Back to notes index](README.md)

## Overview

HTTP is a request-response application protocol. HTTPS protects HTTP using TLS, providing confidentiality, integrity and authentication. Certificates bind identities to public keys; private keys must remain secret. Modern TLS negotiates symmetric session keys using authenticated key exchange.

## HTTP requests, responses and TLS
HTTP is an application protocol. A request includes a method, target, headers and optionally a body. GET retrieves a representation, POST submits data, PUT replaces a resource representation, PATCH applies partial changes and DELETE requests removal. A response includes a status, headers and optional body.

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 301 / 302 | Redirect |
| 400 / 401 / 403 | Bad request / authentication required / forbidden |
| 404 | Resource not found |
| 500 | Server error |
| 502 / 503 / 504 | Bad gateway / unavailable / gateway timeout |

HTTPS uses TLS to protect HTTP. TLS provides confidentiality, integrity and server authentication (client authentication is optional). SSL is obsolete terminology. A certificate includes a public key, subject alternative names (SAN), issuer, validity and signature. The browser checks trust chain, hostname and validity. The private key must remain secret. Modern TLS uses authenticated key exchange to derive symmetric session keys; the public key does not encrypt every application message.

A simplified TLS 1.3 flow is ClientHello (supported parameters and key share), ServerHello (selected parameters and key share), server authentication using certificate and signature, Finished messages, then encrypted application data. SNI lets a client specify the desired hostname so a server can select a certificate. TLS termination can occur at Apache, Nginx or a load balancer; the upstream connection may use HTTP or HTTPS depending on requirements.

Example Apache TLS virtual host (lab paths must point to real certificate files):
```apache
<VirtualHost *:443>
    ServerName example.com
    DocumentRoot /var/www/html
    SSLEngine on
    SSLCertificateFile /path/to/fullchain.pem
    SSLCertificateKeyFile /path/to/privkey.pem
</VirtualHost>
```

## Visual workflow

```mermaid
sequenceDiagram
    participant C as Browser
    participant S as HTTPS server
    C->>S: ClientHello
    S-->>C: ServerHello and authentication
    C->>S: Finished
    C->>S: Encrypted HTTP request
    S-->>C: Encrypted HTTP response
```

## Practical command reference

| Command | Purpose |
|---|---|
| `curl -Iv https://example.com` | Inspect TLS and HTTP headers |
| `openssl s_client -connect example.com:443 -servername example.com` | Inspect TLS handshake and chain |
| `openssl x509 -in cert.pem -noout -dates -subject -issuer` | Inspect local certificate |
| `apachectl configtest` | Validate Apache configuration |

Check DNS, TCP listener, certificate chain and hostname before blaming the application. Do not use `curl -k` as a permanent solution to certificate errors.

## AWS and DevOps application

An AWS ALB can terminate TLS using a certificate, then forward requests to targets.

## Hands-on practice and answered interview scenarios

**Scenario:** A certificate is valid but the browser reports a hostname mismatch. Check SAN and SNI; the server may present the wrong virtual-host certificate. **Scenario:** HTTPS returns 502. TLS may be fine; inspect reverse proxy upstream health and logs.

**Lab:** Run `curl -Iv https://example.com` and identify certificate verification, negotiated protocol and response status. Inspect the certificate dates with OpenSSL.

## Key takeaway

Check listener, certificate expiration, SAN hostname, trust chain and reverse proxy configuration.


---

# 07. Firewalls and Security

[Back to notes index](README.md)

## Overview

Firewalls filter traffic. Inbound and outbound are relative to the protected resource. Firewalld uses zones and runtime/persistent settings. AWS security groups are stateful allow-only controls on network interfaces; NACLs are stateless subnet controls with ordered allow/deny rules.

## Firewall layers and state tracking
A firewall permits or rejects traffic according to protocol, addresses, ports, interface and connection state. Inbound means entering the protected resource; outbound means leaving it. A stateful firewall tracks connections and can permit their replies automatically. A stateless firewall evaluates each packet independently.

Rocky Linux commonly uses firewalld, which organizes interfaces or sources into zones such as public, internal, trusted, block and drop. A service definition maps a name such as https to protocol/port settings. An explicit port rule permits a specified protocol and port. Runtime rules are active now; permanent rules are saved for later activation. `--reload` applies permanent configuration and may discard runtime-only changes.

| Feature | AWS Security Group | AWS NACL |
|---|---|---|
| Scope | Network interface/resource | Subnet |
| State | Stateful | Stateless |
| Rules | Allow only | Allow and deny |
| Evaluation | Aggregate applicable allows | Lowest matching rule number first |
| Return traffic | Automatically allowed for tracked connections | Explicit matching rules needed |

For a client connecting to TCP 443, a stateless NACL needs appropriate outbound return rules to the client's ephemeral port. Default NACL permits all traffic; custom NACL initially denies all. Security group defaults depend on whether it is the VPC default group or a newly created group; new custom groups start without inbound rules and with outbound allow rules.

Example firewalld output: `interfaces: ens3 ens4`, `services: http https ssh`, `ports: 220/tcp`, `forward: yes`, `masquerade: no`. Both interfaces use the zone; TCP 220 is permitted but may have no listener. Zone forwarding is not identical to kernel IP forwarding. Masquerade is a source NAT feature, not a general firewall switch.
## Visual workflow

```mermaid
flowchart TD
    Internet --> NACL[Subnet NACL]
    NACL --> SG[Security group]
    SG --> FW[Host firewall]
    FW --> App[Application listener]
```

## Practical command reference

| Command | Purpose |
|---|---|
| `firewall-cmd --get-active-zones` | Active zones and interfaces |
| `firewall-cmd --list-all --zone=public` | Runtime rules |
| `firewall-cmd --permanent --list-all --zone=public` | Saved rules |
| `firewall-cmd --info-service=ssh` | SSH service definition |
| `ss -tlnp` | Actual TCP listeners |

On an isolated lab VM, `firewall-cmd --zone=public --add-port=8080/tcp` adds a runtime rule; remove with `--remove-port=8080/tcp`. Add `--permanent` only if persistence is intended. Never remove SSH access or reload remote firewall rules without a recovery plan.

## AWS and DevOps application

Use narrowly scoped security groups; keep databases private.

## Hands-on practice and answered interview scenarios

**Scenario:** Security group permits HTTPS but the site times out. Verify subnet route, NACL, host firewall, listener and return path. **Interview:** Why should a database security group allow traffic from an application security group rather than the entire internet? It limits the permitted source to the intended application resources.

**Lab:** Compare runtime and permanent zones; match permitted ports against `ss -tulnp`. No changes required.

## Key takeaway

Check routes, NACL, security group, host firewall and listener. Do not disable production firewalls to diagnose blindly.


---

# 08. NAT and Internet Gateway

[Back to notes index](README.md)

## Overview

NAT translates IP addresses; PAT can also translate ports. RFC1918 private ranges are 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16. A public AWS NAT Gateway uses a subnet private IP and an Elastic IP for internet egress through an Internet Gateway.

## NAT, PAT and AWS internet connectivity
Network Address Translation changes IP addresses in packets. Source NAT (SNAT) changes source addresses, often for outbound access. Destination NAT (DNAT) changes destination addresses, often for forwarding traffic to an internal service. PAT (port address translation) also changes transport ports, enabling many private hosts to share one public address. A translation table maps replies back to the original connection.

| Original source | Translated source (illustrative) |
|---|---|
| 10.0.2.10:50001 | 203.0.113.10:61001 |
| 10.0.2.20:50002 | 203.0.113.10:61002 |

A VPC is a logically isolated network. A public subnet has a direct route to an Internet Gateway (IGW); a private subnet does not. Public IPv4 connectivity also requires a public address mapping and suitable security. An IGW is a VPC attachment, not an EC2 router with a customer-assigned subnet IP. A conventional zonal public NAT Gateway lives in a public subnet, uses a private subnet address and an Elastic IP, and permits private instances to initiate internet connections. Unsolicited inbound connections cannot be initiated through it. Private NAT gateways serve private connectivity use cases.

| Route table | Destination | Target |
|---|---|---|
| Public | 10.0.0.0/16 | local |
| Public | 0.0.0.0/0 | IGW |
| Private | 10.0.0.0/16 | local |
| Private | 0.0.0.0/0 | NAT Gateway |

For a private EC2 downloading packages, the VPC router forwards traffic to NAT, NAT translates the source, IGW provides public connectivity, and replies reverse the translation. Inter-subnet communication within the VPC uses the local route, not NAT by default. For resilient zonal designs, use same-AZ NAT paths where appropriate; evaluate cost. NAT is not a substitute for firewall policy.

A desktop VM in NAT mode usually shares its host's external connectivity and is not directly reachable from outside without routing or port forwarding. Bridged mode connects the VM to the external Layer 2 network where supported.
## Visual workflow

```mermaid
flowchart TD
    Private[Private EC2] --> NAT[Public NAT Gateway]
    NAT --> IGW[Internet Gateway]
    IGW --> Internet
    Internet --> IGW
    IGW --> NAT
    NAT --> Private
```

## Practical command reference

| Command | Purpose |
|---|---|
| `ip route get 8.8.8.8` | Check OS next hop |
| `curl -Iv https://example.com` | Test outbound HTTPS |
| `getent hosts example.com` | Verify DNS |
| `sysctl net.ipv4.ip_forward` | Inspect Linux router forwarding |

For AWS egress failure, inspect private subnet route, NAT status and addressing, public subnet route to IGW, NACLs and instance outbound rules. VPC endpoints can provide private access to supported AWS services without public NAT.

## AWS and DevOps application

A public subnet has a direct route to IGW; an instance also needs suitable addressing and security rules for public IPv4 reachability.

## Hands-on practice and answered interview scenarios

**Scenario:** A private EC2 can install packages but cannot receive direct internet SSH. This is expected for outbound NAT; use an authorized private access path such as Systems Manager or VPN. **Interview:** Does an IGW consume a usable subnet IP? No; a zonal NAT gateway does consume private subnet addresses.

**Lab:** Draw a VPC with public and private subnets and both route tables. Trace a request and reply. Use a paper lab first because NAT gateways and public IPv4 addresses may incur charges.

## Key takeaway

Check both subnet route tables, NAT state, DNS and security rules.


---

# 09. Subnetting and VLSM

[Back to notes index](README.md)

## Overview

Total IPv4 addresses = 2^(32-prefix). Ordinary subnets generally reserve network and broadcast addresses. Standard AWS IPv4 subnets reserve the first four and last addresses; supported subnet sizes are /16 through /28. VLSM allocates different prefix sizes according to demand.

## Subnet calculations and capacity planning
Subnetting divides a larger CIDR into smaller non-overlapping CIDRs. Total IPv4 addresses = 2^(32-prefix). For ordinary broadcast subnets usable hosts = total minus two. Standard AWS IPv4 subnets reserve five addresses and support /16 through /28.

| Prefix | Total | Ordinary usable | AWS assignable |
|---|---:|---:|---:|
| /24 | 256 | 254 | 251 |
| /25 | 128 | 126 | 123 |
| /26 | 64 | 62 | 59 |
| /27 | 32 | 30 | 27 |
| /28 | 16 | 14 | 11 |
| /29 | 8 | 6 | Not supported |

For 192.168.10.0/24 split into /26, block size is 64. Networks are .0, .64, .128, .192; broadcasts are .63, .127, .191, .255. Each range begins on a valid CIDR boundary. VLSM allocates different sizes based on demand, largest first. For 100, 50, 20 and 10 ordinary hosts, allocate /25, /26, /27 and /28 respectively. These also meet those exact AWS host counts, but production needs spare capacity.

AWS example 10.0.12.0/28: .0 network, .1 VPC router, .2 reserved for DNS, .3 future use, .15 reserved broadcast address (AWS VPC does not support broadcast). .4–.14 are assignable. The five reservations apply independently to every subnet. The VPC router is AWS-managed virtual infrastructure; no customer-created router per subnet is required. The Amazon-provided DNS resolver is reachable at VPC primary CIDR base plus two and 169.254.169.253; the second address after the network address is reserved in every subnet. ENIs, load balancers and NAT gateways consume usable addresses. AWS subnets cannot contain other AWS subnets; they are non-overlapping ranges inside the VPC.

Plan separate public, application and database subnets across Availability Zones. Allow growth, avoid overlap with connected VPCs and on-premises networks, and remember that a subnet belongs to one AZ.
## Visual workflow

```mermaid
flowchart TD
    VPC[10.0.0.0/16] --> Public[10.0.1.0/24 public]
    VPC --> App[10.0.2.0/24 application]
    VPC --> DB[10.0.3.0/24 database]
```

## Practical command reference

```python
import ipaddress
network = ipaddress.ip_network('192.168.10.0/24')
for subnet in network.subnets(new_prefix=26):
    print(subnet, subnet.broadcast_address, subnet.num_addresses)
```
This uses the standard Python library to verify boundaries. For ordinary /26 networks, first host is network + 1 and last host is broadcast - 1; for standard AWS /26, first assignable is network + 4.

## AWS and DevOps application

Plan non-overlapping VPC subnets and reserve capacity for ENIs, load balancers and NAT gateways.

## Hands-on practice and answered interview scenarios

**Lab:** Allocate 10.0.0.0/24 for 100, 50, 20 and 10 hosts. **Answer:** 10.0.0.0/25, 10.0.0.128/26, 10.0.0.192/27, 10.0.0.224/28. Remaining .240/28 is free. **Scenario:** An EKS subnet has no free IPs. New pod ENIs or nodes may fail depending on CNI configuration; inspect subnet capacity and plan expansion rather than reusing assigned addresses.

## Key takeaway

Overlapping CIDRs and exhausted subnet IPs can prevent connectivity or resource creation.


---

# 10. DHCP and IP Allocation

[Back to notes index](README.md)

## Overview

DHCP automatically supplies IP configuration. DHCPv4 DORA means Discover, Offer, Request, Acknowledge. Server UDP port is 67; client port is 68. Leases are temporary; typical renewal and rebinding times are 50% and 87.5% of the lease.

## DHCP leases and automatic configuration
DHCPv4 supplies IP address, prefix/mask, default gateway, DNS and lease duration. Before a client has an address it can send a broadcast Discover from UDP 68 to UDP 67. The server offers an address, the client requests it, and the server acknowledges the lease. This is DORA: Discover, Offer, Request, Acknowledge. A DHCP relay can forward requests between networks; broadcasts normally do not cross routers.

A lease is temporary permission to use an address. Typical renewal T1 is 50% of the lease; rebinding T2 is 87.5%. For a 24-hour lease these are 12 and 21 hours. At renewal the client normally contacts the original server; at rebinding it may contact any suitable server. If the lease expires without renewal, it must stop using that leased address. DHCP reservations associate a client identifier with a chosen address; static OS configuration is manually set and must avoid conflicts with DHCP pools.

| Setting | Example |
|---|---|
| Address | 192.168.1.50/24 |
| Gateway | 192.168.1.1 |
| DNS | 192.168.1.1 |
| Lease | 24 hours |

AWS assigns private IPs to ENIs and provides DHCP configuration to instances. DHCP option sets can specify DNS servers, domain names and other supported options. Do not manually choose an unassigned IP inside an EC2 OS. DHCP supplies configuration; it does not forward traffic or perform DNS lookups.
## Visual workflow

```mermaid
sequenceDiagram
    participant C as DHCP client UDP 68
    participant S as DHCP server UDP 67
    C->>S: Discover
    S-->>C: Offer
    C->>S: Request
    S-->>C: Acknowledge
```

## Practical command reference

| Command | Purpose |
|---|---|
| `nmcli -f GENERAL,IP4,DHCP4 device show ens3` | Inspect acquired options |
| `nmcli connection show --active` | Active profiles |
| `journalctl -u NetworkManager -n 50` | Recent network logs |
| `sudo tcpdump -nn -i ens3 -c 10 'udp port 67 or udp port 68'` | Observe DHCP if exchanges occur |

Do not force lease release or interface restart over SSH. A capture may show nothing if no renewal is occurring.

## AWS and DevOps application

AWS DHCP infrastructure supplies instance network settings; DHCP option sets configure options such as DNS.

## Hands-on practice and answered interview scenarios

**Scenario:** A new VM receives no IPv4 address. Check carrier, profile method, DHCP server or relay, address pool exhaustion and logs. **Interview:** What is DORA and which ports are used? Discover, Offer, Request, Acknowledge; server UDP 67, client UDP 68.

**Lab:** Inspect DHCP4 options on a lab VM and identify address, gateway, DNS and lease time if available. Calculate T1 and T2 for an eight-hour lease: typically four and seven hours.

## Key takeaway

Check lease information, link status and DHCP logs. Avoid releasing the lease over SSH.


---

# 11. Network Troubleshooting Tools

[Back to notes index](README.md)

## Overview

Diagnose systematically: interface and IP, routes, connectivity, DNS, transport ports, application, then packet capture. Collect evidence before changing configuration.

## A systematic diagnostic workflow
Start with the symptom and scope: one client, one service, one subnet or every host? Record expected behavior and recent changes. Test from the affected client and server. Move from interface and IP to routing, DNS, transport and application. Avoid restarting services or disabling security before collecting evidence.

| Tool | What it proves or helps inspect |
|---|---|
| ip | Interface, address, route and neighbor state |
| ping | ICMP response and round-trip time |
| traceroute | Responding hops using increasing TTL |
| mtr | Repeated path latency and loss observations |
| dig | DNS response, status and resolver |
| ss | Local sockets and processes |
| nc | TCP connection success or failure |
| curl | HTTP, TLS and application response |
| tcpdump | Actual packets visible at capture point |
| ethtool | Link and driver information |
| nmcli | NetworkManager devices and profiles |

Ping output `icmp_seq=1 ttl=117 time=15.2 ms` shows sequence, remaining TTL and RTT. No reply does not prove downtime. Traceroute stars may indicate filtered or rate-limited responses. Intermediate mtr loss that disappears at later hops often reflects control-plane rate limiting, not forwarding loss. `ss` LISTEN proves a local TCP listener exists, not external reachability. `nc` success proves TCP connection establishment, not application health. HTTP 502 may indicate upstream failure even when TLS and TCP work.

TCP capture interpretation: repeated SYN without SYN-ACK suggests no observed response; RST indicates rejection or reset; SYN/SYN-ACK/ACK shows handshake completion. Capture at both ends when possible to distinguish missing requests from missing replies. Captures can contain sensitive data; restrict filters, duration and access.
## Visual workflow

```mermaid
flowchart TD
    Interface --> Route --> Connectivity --> DNS --> Port --> Application --> Capture[Packet capture if needed]
```

## Practical command reference

```bash
ip -br addr
ip route get 8.8.8.8
ping -c 4 -W 2 8.8.8.8
traceroute -T -p 443 example.com
mtr -rw -c 10 example.com
dig example.com
ss -tulnp
nc -zv -w 3 example.com 443
curl -Iv --connect-timeout 5 https://example.com
sudo tcpdump -nn -i ens3 -c 20 'tcp port 443'
ethtool ens3
nmcli device status
```
On Rocky Linux, optional tools are commonly available as packages `bind-utils`, `traceroute`, `mtr`, `nmap-ncat`, `tcpdump`, `ethtool`. Install only with authorization. `tcpdump -w capture.pcap` saves packets; `tcpdump -r capture.pcap` reads them. `curl --resolve example.com:443:192.0.2.10 https://example.com` overrides DNS for a test while preserving hostname and SNI; replace the documentation IP with an authorized endpoint.

## AWS and DevOps application

Check VPC routes, security groups, NACLs, load balancer health and OS configuration.

## Hands-on practice and answered interview scenarios

**Scenario:** Website unavailable externally. Check `dig`, server `ss -tlnp`, local curl, external nc and curl, then firewall, cloud routes and packet captures. If local HTTP succeeds but remote TCP fails, investigate binding and network security. If remote TCP succeeds but TLS fails, inspect certificate and SNI. If TLS succeeds but HTTP returns 502, inspect upstream.

**Lab:** Run the diagnostic sequence and record command, observation, conclusion and next action. **Interview:** Why is ping not enough? It tests ICMP, not DNS, TCP, TLS or application behavior.

## Key takeaway

Ping failure alone does not prove downtime. Intermediate traceroute loss may be ICMP rate limiting. Packet captures can expose sensitive data.


---

# 12. Linux Network Configuration

[Back to notes index](README.md)

## Overview

The Linux kernel processes packets; NetworkManager manages settings. A device is an interface; a connection profile is saved configuration. ip commands generally change runtime state; nmcli connection modify saves persistent profile settings. Rocky Linux 9 commonly stores profiles under /etc/NetworkManager/system-connections/.

## Linux networking configuration and persistence
The kernel processes packets and maintains addresses, routes and neighbor state. NetworkManager manages connection profiles and applies settings to devices. A device is an interface such as ens3; a profile is saved configuration and may have a different name. `nmcli device status` shows the relationship. `nmtui` is a terminal interface for configuration.

Rocky Linux 9 commonly uses `/etc/NetworkManager/system-connections/*.nmconnection`; Rocky 8 may also use legacy `/etc/sysconfig/network-scripts/`. Ubuntu commonly uses Netplan. `/etc/resolv.conf` exposes resolver configuration, often generated by a manager; `/etc/hosts` stores local mappings and `/etc/nsswitch.conf` controls lookup order. `getent hosts` follows NSS; `dig` queries DNS directly.

Runtime `ip addr add` and `ip route add` changes can disappear on reboot or profile reactivation. Persistent `nmcli connection modify` saves settings; activation applies them. On a disposable console-access lab VM with an authorized static address, configure in one operation:
```bash
nmcli connection modify "Lab-Profile" \
  ipv4.method manual ipv4.addresses 192.168.1.100/24 \
  ipv4.gateway 192.168.1.1 ipv4.dns "192.168.1.1" \
  connection.autoconnect yes
nmcli connection up "Lab-Profile"
```
Replace profile and addresses with actual lab values. To switch to DHCP, set `ipv4.method auto`, clear manual addresses/gateway/DNS and set `ipv4.ignore-auto-dns no`, then activate. `+ipv4.addresses` appends a secondary address; without plus it replaces the list. AWS must also assign the address to the ENI.

For a dual-interface server, ens3 may provide internet via a default gateway and ens4 may provide private network access. `ipv4.never-default yes` prevents a profile installing a default IPv4 route. `ipv4.route-metric 100` sets preference among equivalent routes; metrics alone do not detect upstream outages. Policy routing may be needed for asymmetric paths.

IP forwarding enables Linux to route transit IPv4 traffic (`net.ipv4.ip_forward=1`). It also requires appropriate routes, return paths, firewall forwarding rules and cloud permissions. In a dedicated router lab, `sysctl -w net.ipv4.ip_forward=1` enables runtime forwarding; a file under `/etc/sysctl.d/` can persist it. Do not enable forwarding on production hosts without reviewing security. Docker and Kubernetes may manage forwarding and firewall rules themselves.
## Visual workflow

```mermaid
flowchart TD
    Admin[nmcli or nmtui] --> NM[NetworkManager]
    NM --> Profile[Saved connection profile]
    NM --> Kernel[Kernel networking]
    Kernel --> ens3[Public interface]
    Kernel --> ens4[Private interface]
```

## Practical command reference

| Command | Purpose |
|---|---|
| `nmcli device status` | Device and active profile |
| `nmcli connection show` | Saved profiles |
| `nmcli connection show --active` | Active profiles |
| `nmcli device show ens3` | Applied settings |
| `nmcli connection show "Lab-Profile"` | Saved settings |
| `ip -br addr; ip route; ip rule` | Kernel state |
| `grep '^hosts:' /etc/nsswitch.conf` | Resolver source order |
| `sysctl net.ipv4.ip_forward` | Forwarding state |
| `journalctl -u NetworkManager -n 50` | Recent manager logs |

Temporary lab example: `ip addr add 192.168.1.20/24 dev ens3`; undo with `ip addr del 192.168.1.20/24 dev ens3`. Use only an allocated unused address. Do not reactivate remote interfaces without console access and rollback plan.

## AWS and DevOps application

AWS must assign ENI addresses before the OS uses them. Cloud-init and DHCP may manage instance configuration.

## Hands-on practice and answered interview scenarios

**Scenario:** An IP disappears after reboot. It was likely added only to runtime state; compare `ip addr` with saved profile settings. **Scenario:** EC2 console shows a public IP but Linux shows a private IP. AWS maps the public IPv4 at the network boundary; the ENI uses its private address. **Scenario:** Two interfaces exist but transit traffic fails. Check forwarding, routes, return routes and firewall policy.

**Lab:** On your Rocky Linux server, run the read-only commands above and compare saved versus applied configuration. On a disposable VM with console access, practise adding and removing a secondary IP. **Interview:** Does NetworkManager route packets itself? No, the kernel does; NetworkManager configures it.

## Key takeaway

If an IP disappears after reboot, inspect persistent profiles. Never reactivate a remote interface without console access and a rollback plan.
