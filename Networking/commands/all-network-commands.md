# Linux Networking Commands -- Complete Categorized Handbook

**Beginner to Advanced \| Linux + AWS DevOps \| Rocky Linux / RHEL /
Ubuntu**

> This handbook is a broad practical reference to standard, commonly
> used, advanced, and legacy Linux networking utilities. No finite list
> can contain every command from every optional package, kernel version,
> and vendor distribution. Availability and syntax can vary by
> distribution and installed package.

## Table of contents

1.  Network interfaces
2.  IP address and subnet commands
3.  Routing and gateway commands
4.  ARP and neighbor discovery
5.  DNS commands
6.  Network connectivity testing
7.  Ports and socket inspection
8.  Packet capture and analysis
9.  NetworkManager
10. Firewall and security
11. Performance and bandwidth monitoring
12. Network hardware
13. Hostname and machine identity
14. Network configuration files
15. Kernel networking and sysctl
16. TCP and UDP testing
17. HTTP, HTTPS, SSL and TLS
18. SSH and remote networking
19. VPN and tunneling
20. VLAN, bridge, bonding and virtualization
21. Docker networking
22. Kubernetes networking
23. Troubleshooting and debugging
24. Network automation
25. Package installation
26. Production troubleshooting workflow
27. Learning priorities
28. Practical exercises

------------------------------------------------------------------------

## 1. Network interface commands

These commands inspect and manage interfaces such as `eth0`, `ens3`,
`ens160`, `enp0s3`, and `lo`.

### 1.1 Modern `ip` commands (`iproute2`)

  Command                          Explanation
  -------------------------------- -------------------------------------------
  `ip addr`                        Display all interfaces and IP addresses
  `ip a`                           Short form of `ip addr`
  `ip address show`                Display IP address information
  `ip addr show dev ens3`          Display information for one interface
  `ip -br addr`                    Brief interface/IP summary
  `ip -c addr`                     Colored address output
  `ip link`                        Display network interfaces and link state
  `ip link show`                   Show link information
  `ip -br link`                    Brief link-state output
  `ip link show dev ens3`          Inspect one interface
  `ip link set ens3 up`            Administratively enable interface
  `ip link set ens3 down`          Administratively disable interface
  `ip link set ens3 mtu 1400`      Set interface MTU
  `ip link set ens3 promisc on`    Enable promiscuous mode
  `ip link set ens3 promisc off`   Disable promiscuous mode
  `ip link set ens3 arp on`        Enable ARP on interface
  `ip link set ens3 arp off`       Disable ARP on interface
  `ip -s link`                     Display interface packet/byte statistics
  `ip -s -s link`                  Display extended interface statistics
  `ip -d link show ens3`           Display detailed link configuration

Example:

``` bash
ip addr show
ip -br addr
```

Typical output may show:

``` text
2: ens3:
    inet 164.52.203.206/21
    state UP
```

-   `ens3`: interface name.
-   `164.52.203.206`: IPv4 address.
-   `/21`: CIDR prefix length.
-   `UP`: administratively enabled state.

An interface can be `UP` without having working end-to-end connectivity.

### 1.2 Legacy `ifconfig` commands

`ifconfig` belongs to the legacy `net-tools` package. Prefer `ip` on
modern systems.

  Command                                 Explanation
  --------------------------------------- -------------------------------------------------
  `ifconfig`                              Display active interfaces
  `ifconfig -a`                           Display all interfaces, including inactive ones
  `ifconfig ens3`                         Display one interface
  `ifconfig ens3 up`                      Enable interface
  `ifconfig ens3 down`                    Disable interface
  `ifconfig ens3 192.168.1.10`            Assign IPv4 address (legacy method)
  `ifconfig ens3 netmask 255.255.255.0`   Set subnet mask
  `ifconfig ens3 mtu 1400`                Set MTU
  `ifconfig ens3 promisc`                 Enable promiscuous mode
  `ifconfig ens3 -promisc`                Disable promiscuous mode

------------------------------------------------------------------------

## 2. IP address and subnet commands

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `ip addr`                           Show assigned IP addresses

  `ip -4 addr`                        Show IPv4 addresses

  `ip -6 addr`                        Show IPv6 addresses

  `ip -4 route`                       Show IPv4 routes

  `ip -6 route`                       Show IPv6 routes

  `hostname -I`                       Display assigned IP addresses

  `hostname -i`                       Resolve hostname to an IP address

  `ipcalc 192.168.1.10/24`            Calculate network, broadcast, mask
                                      and host range

  `sipcalc 192.168.1.10/24`           Perform detailed subnet
                                      calculations

  `whois 8.8.8.8`                     Query IP registration/RDAP-related
                                      information, if supported

  `curl -4 ifconfig.me`               Query an external service for
                                      public IPv4

  `curl -6 ifconfig.me`               Query an external service for
                                      public IPv6
  -----------------------------------------------------------------------

Example:

``` bash
ipcalc 192.168.1.10/24
```

This can show the network address, broadcast address, subnet mask,
usable host range, and host count.

------------------------------------------------------------------------

## 3. Routing and gateway commands

Linux consults its routing policy and routing tables to decide where to
send packets.

  -----------------------------------------------------------------------------------
  Command                                         Explanation
  ----------------------------------------------- -----------------------------------
  `ip route`                                      Display IPv4 routing table

  `ip r`                                          Short form

  `ip route show`                                 Display IPv4 routes

  `ip route show default`                         Display default route

  `ip route get 8.8.8.8`                          Show route and source/interface
                                                  selection for destination

  `ip route get 164.52.205.100`                   Check route to a destination

  `ip route list table main`                      Display main routing table

  `ip -6 route`                                   Display IPv6 routes

  `ip route add 192.168.2.0/24 via 192.168.1.1`   Add a route via a gateway

  `ip route del 192.168.2.0/24`                   Delete a route

  `ip route replace default via 192.168.1.1`      Replace default route

  `ip route add default via 192.168.1.1`          Add default route

  `ip route del default`                          Delete default route

  `ip rule show`                                  Display policy-routing rules

  `ip route show table all`                       Display routes in all tables

  `ip route flush cache`                          Flush route cache where supported

  `route -n`                                      Display numeric routing table
                                                  (legacy)

  `route -e`                                      Display extended routing
                                                  information (legacy)

  `netstat -rn`                                   Display routing table (legacy)
  -----------------------------------------------------------------------------------

Practical command:

``` bash
ip route get 8.8.8.8
```

It reports the selected route, output interface, gateway (if
applicable), and source address.

------------------------------------------------------------------------

## 4. ARP and neighbor discovery commands

ARP maps IPv4 addresses to link-layer addresses on a local network. IPv6
uses Neighbor Discovery Protocol (NDP).

  --------------------------------------------------------------------------------------------------
  Command                                                        Explanation
  -------------------------------------------------------------- -----------------------------------
  `ip neigh`                                                     Display neighbor table

  `ip neigh show`                                                Display neighbor entries

  `ip neigh show dev ens3`                                       Show neighbors on an interface

  `ip neigh get 192.168.1.1 dev ens3`                            Get a particular neighbor entry

  `ip neigh flush all`                                           Flush neighbor entries

  `ip neigh del 192.168.1.1 dev ens3`                            Delete an entry

  `ip neigh add 192.168.1.1 lladdr aa:bb:cc:dd:ee:ff dev ens3`   Add a static neighbor entry

  `arp -a`                                                       Display ARP table (legacy)

  `arp -n`                                                       Display numeric ARP entries

  `arp -d 192.168.1.1`                                           Delete ARP entry (legacy)

  `arping 192.168.1.1`                                           Send ARP requests to test local
                                                                 Layer 2 reachability
  --------------------------------------------------------------------------------------------------

Example:

``` bash
ip neigh show
```

A neighbor entry may contain states such as `REACHABLE`, `STALE`,
`DELAY`, `PROBE`, `FAILED`, or `INCOMPLETE`.

------------------------------------------------------------------------

## 5. DNS commands

DNS resolves names to addresses and supports other record types.

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `nslookup google.com`               Query DNS for a name

  `nslookup 8.8.8.8`                  Reverse lookup

  `dig google.com`                    Detailed DNS query

  `dig +short google.com`             Print concise answer

  `dig google.com A`                  Query IPv4 record

  `dig google.com AAAA`               Query IPv6 record

  `dig google.com MX`                 Query mail-exchange records

  `dig google.com NS`                 Query name-server records

  `dig google.com TXT`                Query TXT records

  `dig google.com CNAME`              Query canonical-name record

  `dig google.com SOA`                Query Start of Authority

  `dig google.com ANY`                Request ANY information; servers
                                      often limit this

  `dig @8.8.8.8 google.com`           Query a specified DNS server

  `dig +trace google.com`             Trace DNS delegation

  `dig -x 8.8.8.8`                    Reverse DNS query

  `host google.com`                   Resolve hostname

  `host -t MX google.com`             Query MX records

  `getent hosts google.com`           Resolve using system name-service
                                      configuration

  `getent ahosts google.com`          Display address information from
                                      NSS

  `resolvectl status`                 Display systemd-resolved status

  `resolvectl query google.com`       Resolve through systemd-resolved

  `resolvectl flush-caches`           Flush systemd-resolved cache

  `systemd-resolve --status`          Older systemd resolver status
                                      command

  `cat /etc/resolv.conf`              Display resolver configuration

  `cat /etc/hosts`                    Display local hostname mappings

  `cat /etc/nsswitch.conf`            Display name-service lookup order
  -----------------------------------------------------------------------

Useful troubleshooting sequence:

``` bash
dig google.com
nslookup google.com
getent hosts google.com
cat /etc/resolv.conf
```

`dig` can query DNS successfully while an application's normal system
name resolution still fails. `getent` helps test the system's configured
NSS resolution path.

------------------------------------------------------------------------

## 6. Network connectivity testing commands

  ------------------------------------------------------------------------
  Command                              Explanation
  ------------------------------------ -----------------------------------
  `ping google.com`                    Test ICMP reachability

  `ping -c 4 google.com`               Send four requests

  `ping -i 2 google.com`               Set interval between requests

  `ping -s 1000 google.com`            Set ICMP payload size

  `ping -W 2 google.com`               Set response timeout

  `ping -I ens3 google.com`            Select outgoing interface/address

  `ping -4 google.com`                 Force IPv4

  `ping -6 google.com`                 Force IPv6

  `ping -t 10 google.com`              Set IPv4 TTL

  `ping -M do -s 1472 google.com`      Test IPv4 path MTU without
                                       fragmentation; account for headers
                                       and path

  `tracepath google.com`               Discover path and path MTU

  `traceroute google.com`              Trace network path

  `traceroute -n google.com`           Avoid reverse DNS lookups

  `traceroute -I google.com`           Use ICMP probes

  `traceroute -T -p 443 google.com`    Use TCP probes to port 443

  `mtr google.com`                     Continuously observe route and
                                       loss/latency

  `mtr -rw google.com`                 Run report mode

  `mtr -4 google.com`                  Force IPv4

  `mtr -6 google.com`                  Force IPv6

  `arping 192.168.1.1`                 Test local ARP reachability

  `nc -vz google.com 443`              Test TCP connection to port 443

  `curl -I https://google.com`         Check HTTP response headers

  `curl -v https://google.com`         Show connection and HTTP details

  `wget --spider https://google.com`   Check URL availability without
                                       downloading content
  ------------------------------------------------------------------------

### What each tool tests

  Tool           Main purpose
  -------------- ----------------------------------------------
  `ping`         ICMP reachability
  `traceroute`   Network path
  `mtr`          Repeated path, latency and loss observations
  `nc`           TCP/UDP connection testing
  `curl`         Application-layer HTTP/HTTPS
  `dig`          DNS queries

A failed ping does not prove that a server is down. Firewalls may block
ICMP while allowing SSH or HTTPS.

------------------------------------------------------------------------

## 7. Port and socket inspection commands

### 7.1 Modern `ss`

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `ss`                                Display socket information

  `ss -a`                             Show all sockets

  `ss -t`                             Show TCP sockets

  `ss -u`                             Show UDP sockets

  `ss -l`                             Show listening sockets

  `ss -n`                             Show numeric addresses and ports

  `ss -tuln`                          Show listening TCP and UDP sockets

  `ss -tulpn`                         Show listening sockets and process
                                      details (permissions may affect
                                      process visibility)

  `ss -tan`                           Show TCP sockets numerically

  `ss -uan`                           Show UDP sockets numerically

  `ss -s`                             Display socket statistics

  `ss -tp`                            Show TCP sockets and processes

  `ss -tn state established`          Show established TCP connections

  `ss -tn state time-wait`            Show TIME-WAIT sockets

  `ss -tn state close-wait`           Show CLOSE-WAIT sockets

  `ss -ltn sport = :22`               Check TCP listener on port 22

  `ss -ltn sport = :8080`             Check TCP listener on port 8080

  `ss -tn dst 192.168.1.10`           Filter TCP sockets by destination
  -----------------------------------------------------------------------

### 7.2 Legacy `netstat`

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `netstat -a`                        Display all connections and
                                      listening sockets

  `netstat -t`                        Display TCP sockets

  `netstat -u`                        Display UDP sockets

  `netstat -l`                        Display listening sockets

  `netstat -n`                        Display numeric addresses

  `netstat -p`                        Display process information

  `netstat -tulnp`                    Display listening TCP/UDP ports and
                                      processes

  `netstat -an`                       Display all sockets numerically

  `netstat -r`                        Display routing table

  `netstat -i`                        Display interface statistics

  `netstat -s`                        Display protocol statistics

  `netstat -plant`                    Display TCP sockets, listening and
                                      active, with process information
  -----------------------------------------------------------------------

### 7.3 Identify which process uses a port

  Command                          Explanation
  -------------------------------- ------------------------------------
  `lsof -i`                        List network-related open files
  `lsof -i :8080`                  Find process using port 8080
  `lsof -i :22`                    Find process using SSH port
  `lsof -iTCP:8080 -sTCP:LISTEN`   Find TCP listener on 8080
  `fuser -n tcp 8080`              Find processes using TCP port 8080
  `fuser -v -n tcp 8080`           Show detailed process information
  `ps aux \| grep nginx`           Search process list for Nginx
  `systemctl status nginx`         Check Nginx service

Example:

``` bash
sudo ss -tulpn | grep ':8080'
sudo lsof -iTCP:8080 -sTCP:LISTEN
```

------------------------------------------------------------------------

## 8. Packet capture and analysis commands

### 8.1 `tcpdump`

Packet capture is useful for DNS, TCP handshakes, application
connectivity, and Kubernetes networking investigations.

  Command                                   Explanation
  ----------------------------------------- ----------------------------------------------
  `tcpdump`                                 Capture packets using default settings
  `tcpdump -i any`                          Capture on all supported interfaces
  `tcpdump -i ens3`                         Capture on ens3
  `tcpdump -i ens3 -n`                      Disable hostname and service-name resolution
  `tcpdump -i ens3 -nn`                     Disable hostname and port-name resolution
  `tcpdump -i ens3 -c 10`                   Capture ten packets
  `tcpdump -i ens3 -w capture.pcap`         Write capture to a file
  `tcpdump -r capture.pcap`                 Read a saved capture
  `tcpdump -i ens3 port 80`                 Capture traffic involving port 80
  `tcpdump -i ens3 port 443`                Capture traffic involving port 443
  `tcpdump -i ens3 host 8.8.8.8`            Capture traffic to/from an IP
  `tcpdump -i ens3 src host 192.168.1.10`   Match source IP
  `tcpdump -i ens3 dst host 192.168.1.10`   Match destination IP
  `tcpdump -i ens3 tcp`                     Capture TCP
  `tcpdump -i ens3 udp`                     Capture UDP
  `tcpdump -i ens3 icmp`                    Capture ICMP
  `tcpdump -i ens3 arp`                     Capture ARP
  `tcpdump -i ens3 net 192.168.1.0/24`      Capture traffic for a network
  `tcpdump -i ens3 'tcp port 443'`          Capture TCP port 443
  `tcpdump -i ens3 'udp port 53'`           Capture UDP DNS
  `tcpdump -i ens3 -A`                      Print payload as ASCII where possible
  `tcpdump -i ens3 -X`                      Print payload in hex and ASCII
  `tcpdump -i ens3 -vvv`                    Increase packet detail

Examples:

``` bash
sudo tcpdump -i any -nn port 53
sudo tcpdump -i any -nn port 80
sudo tcpdump -i any -nn port 22
sudo tcpdump -i any -nn -w /tmp/network-capture.pcap
```

### 8.2 Other packet-analysis tools

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `tshark -D`                         List capture interfaces

  `tshark -i ens3`                    Capture on an interface

  `tshark -r capture.pcap`            Read a capture file

  `tshark -Y dns`                     Display DNS packets using a display
                                      filter

  `tshark -Y tcp`                     Display TCP packets

  `wireshark`                         Launch graphical Wireshark, if
                                      installed

  `ngrep`                             Search matching patterns in network
                                      traffic

  `ngrep -d any 'GET' tcp port 80`    Look for matching HTTP GET traffic

  `termshark`                         Terminal interface for packet
                                      analysis
  -----------------------------------------------------------------------

Use packet capture only on systems and networks you are authorized to
inspect. HTTPS payloads are encrypted unless separately decrypted with
appropriate keys and authorization.

------------------------------------------------------------------------

## 9. NetworkManager commands

NetworkManager is commonly used on Rocky Linux, RHEL, Fedora, and
desktop Linux distributions.

### 9.1 `nmcli`

  ---------------------------------------------------------------------------------------------------------------
  Command                                                                     Explanation
  --------------------------------------------------------------------------- -----------------------------------
  `nmcli`                                                                     Display NetworkManager status

  `nmcli general status`                                                      Display general status

  `nmcli general hostname`                                                    Display hostname

  `nmcli device status`                                                       Display device status

  `nmcli device show`                                                         Display device configuration

  `nmcli device show ens3`                                                    Inspect a device

  `nmcli connection show`                                                     List saved connections

  `nmcli connection show --active`                                            List active connections

  `nmcli connection up "Wired connection 1"`                                  Activate a connection profile

  `nmcli connection down "Wired connection 1"`                                Deactivate a connection profile

  `nmcli device connect ens3`                                                 Connect a device

  `nmcli device disconnect ens3`                                              Disconnect a device

  `nmcli networking on`                                                       Enable NetworkManager networking

  `nmcli networking off`                                                      Disable NetworkManager networking

  `nmcli radio all`                                                           Display radio status

  `nmcli monitor`                                                             Monitor NetworkManager changes

  `nmcli connection reload`                                                   Reload connection profiles

  `nmcli connection delete "Wired connection 1"`                              Delete a saved profile

  `nmcli connection modify "Wired connection 1" connection.autoconnect yes`   Enable autoconnect
  ---------------------------------------------------------------------------------------------------------------

Configure a static IPv4 address (replace the profile name and values
with the correct ones):

``` bash
nmcli connection modify "Wired connection 1" \
  ipv4.method manual \
  ipv4.addresses 192.168.1.100/24 \
  ipv4.gateway 192.168.1.1 \
  ipv4.dns "8.8.8.8 1.1.1.1"

nmcli connection up "Wired connection 1"
```

Configure DHCP:

``` bash
nmcli connection modify "Wired connection 1" ipv4.method auto
nmcli connection up "Wired connection 1"
```

### 9.2 `nmtui`

  Command            Explanation
  ------------------ ---------------------------------------
  `nmtui`            Open text-based network configuration
  `nmtui edit`       Edit a connection
  `nmtui connect`    Activate/deactivate connections
  `nmtui hostname`   Change hostname

------------------------------------------------------------------------

## 10. Firewall and network security commands

### 10.1 Firewalld

Common on Rocky Linux and RHEL.

  ---------------------------------------------------------------------------------------
  Command                                             Explanation
  --------------------------------------------------- -----------------------------------
  `firewall-cmd --state`                              Check firewalld state

  `systemctl status firewalld`                        Check service

  `systemctl start firewalld`                         Start service

  `systemctl stop firewalld`                          Stop service

  `systemctl enable firewalld`                        Enable at boot

  `firewall-cmd --reload`                             Reload firewall configuration

  `firewall-cmd --list-all`                           Display active-zone configuration

  `firewall-cmd --get-active-zones`                   Show active zones

  `firewall-cmd --get-default-zone`                   Show default zone

  `firewall-cmd --get-zones`                          List zones

  `firewall-cmd --list-services`                      List allowed services

  `firewall-cmd --list-ports`                         List allowed ports

  `firewall-cmd --add-port=8080/tcp`                  Temporarily allow TCP 8080

  `firewall-cmd --permanent --add-port=8080/tcp`      Add persistent allow rule

  `firewall-cmd --remove-port=8080/tcp`               Remove runtime port rule

  `firewall-cmd --permanent --remove-port=8080/tcp`   Remove persistent port rule

  `firewall-cmd --add-service=http`                   Allow HTTP service at runtime

  `firewall-cmd --add-service=https`                  Allow HTTPS service at runtime

  `firewall-cmd --add-service=ssh`                    Allow SSH service at runtime

  `firewall-cmd --query-port=8080/tcp`                Check whether port is allowed

  `firewall-cmd --permanent --list-all`               Display persistent configuration
  ---------------------------------------------------------------------------------------

Example:

``` bash
sudo firewall-cmd --permanent --add-port=8080/tcp
sudo firewall-cmd --reload
```

### 10.2 `iptables`

`iptables` is a legacy interface still encountered on many systems. The
underlying backend may be legacy xtables or an nftables compatibility
layer.

  ---------------------------------------------------------------------------------------
  Command                                             Explanation
  --------------------------------------------------- -----------------------------------
  `iptables -L`                                       List filter-table rules

  `iptables -L -n`                                    Show numeric addresses/ports

  `iptables -L -v`                                    Show verbose counters

  `iptables -L -n -v`                                 Numeric verbose listing

  `iptables -S`                                       Display rules in command format

  `iptables -t nat -L -n -v`                          Display NAT rules

  `iptables -t filter -L`                             Display filter table

  `iptables -A INPUT -p tcp --dport 8080 -j ACCEPT`   Append inbound TCP allow rule

  `iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT`   Append outbound TCP allow rule

  `iptables -D INPUT -p tcp --dport 8080 -j ACCEPT`   Delete matching rule

  `iptables -F`                                       Flush rules in selected table

  `iptables -Z`                                       Zero rule counters

  `iptables -P INPUT DROP`                            Set default INPUT policy to DROP

  `iptables-save`                                     Print rules in restorable format

  `iptables-restore`                                  Restore rules from standard input
  ---------------------------------------------------------------------------------------

**Warning:** Do not flush firewall rules or change a remote server's
default policy without a tested recovery plan and out-of-band access.
You can lock yourself out.

### 10.3 `nftables`

`nftables` is the modern Linux packet-filtering framework.

  Command                          Explanation
  -------------------------------- ----------------------------
  `nft list ruleset`               Display complete ruleset
  `nft list tables`                List tables
  `nft list table inet filter`     Display a particular table
  `nft list chains`                List chains
  `nft list rules`                 Display rules
  `nft add table inet filter`      Create table
  `nft delete table inet filter`   Delete table
  `nft flush ruleset`              Remove the entire ruleset
  `nft monitor`                    Monitor ruleset events
  `nft -f rules.nft`               Load rules from a file

### 10.4 Connection tracking

  Command                 Explanation
  ----------------------- -----------------------------------
  `conntrack -L`          List tracked connections
  `conntrack -L -p tcp`   List tracked TCP connections
  `conntrack -L -p udp`   List tracked UDP connections
  `conntrack -E`          Monitor connection events
  `conntrack -C`          Count tracked connections
  `conntrack -F`          Flush connection-tracking entries

------------------------------------------------------------------------

## 11. Network performance and bandwidth monitoring

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `ip -s link`                        Show interface traffic counters

  `sar -n DEV 1 5`                    Sample interface activity every
                                      second, five times

  `sar -n TCP,ETCP 1 5`               Sample TCP statistics

  `sar -n SOCK 1 5`                   Sample socket statistics

  `iftop`                             Display bandwidth by connection

  `nload`                             Monitor inbound/outbound bandwidth

  `nethogs`                           Display network usage by process

  `vnstat`                            Show traffic history

  `vnstat -i ens3`                    Show statistics for ens3

  `vnstat -d`                         Daily traffic statistics

  `vnstat -m`                         Monthly traffic statistics

  `iptraf-ng`                         Interactive traffic monitor

  `bmon`                              Bandwidth monitor

  `speedtest-cli`                     Test internet speed using a
                                      third-party service

  `iperf3 -s`                         Start iperf3 server

  `iperf3 -c 192.168.1.20`            Test throughput to a server

  `iperf3 -c 192.168.1.20 -t 30`      Run test for 30 seconds

  `iperf3 -c 192.168.1.20 -R`         Test reverse direction

  `ethtool ens3`                      Display Ethernet properties

  `ethtool -S ens3`                   Display driver statistics

  `ethtool -i ens3`                   Display driver information

  `ethtool -k ens3`                   Display offload settings

  `ethtool -g ens3`                   Display ring buffer settings

  `ethtool -l ens3`                   Display channel settings
  -----------------------------------------------------------------------

`iperf3` requires a reachable server at the other end. Allow its chosen
port (default TCP 5201) in relevant firewalls and security controls.

------------------------------------------------------------------------

## 12. Network hardware commands

  -----------------------------------------------------------------------------------------
  Command                                               Explanation
  ----------------------------------------------------- -----------------------------------
  `lspci`                                               List PCI devices

  `lspci \| grep -i ethernet`                           Find Ethernet controllers

  `lspci -nn`                                           Display PCI IDs

  `lsusb`                                               List USB devices

  `ethtool ens3`                                        Inspect link speed, duplex and link
                                                        status

  `ethtool -i ens3`                                     Inspect driver and firmware

  `ethtool -S ens3`                                     Inspect NIC statistics

  `ethtool -p ens3`                                     Blink NIC LED if supported

  `ethtool -s ens3 speed 1000 duplex full autoneg on`   Configure link parameters if
                                                        driver/device supports it

  `udevadm info /sys/class/net/ens3`                    Inspect device information

  `cat /sys/class/net/ens3/address`                     Display MAC address

  `cat /sys/class/net/ens3/mtu`                         Display MTU

  `cat /sys/class/net/ens3/operstate`                   Display operational state

  `cat /sys/class/net/ens3/speed`                       Display speed if available
  -----------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 13. Hostname and machine identity commands

  -------------------------------------------------------------------------
  Command                               Explanation
  ------------------------------------- -----------------------------------
  `hostname`                            Display hostname

  `hostname -f`                         Display fully qualified domain name
                                        if configured/resolvable

  `hostname -I`                         Display assigned IP addresses

  `hostnamectl`                         Display hostname configuration

  `hostnamectl set-hostname server01`   Set system hostname

  `hostnamectl status`                  Display hostname status

  `uname -n`                            Display node hostname

  `cat /etc/hostname`                   Display hostname file

  `cat /etc/hosts`                      Display local hostname mappings

  `getent hosts server01`               Resolve hostname using NSS

  `getent passwd`                       Display account database entries;
                                        useful when investigating NSS, but
                                        not a network configuration command
  -------------------------------------------------------------------------

Example:

``` bash
sudo hostnamectl set-hostname devops-server
hostnamectl
```

------------------------------------------------------------------------

## 14. Network configuration files

  -------------------------------------------------------------------------------
  File or directory                           Purpose
  ------------------------------------------- -----------------------------------
  `/etc/hosts`                                Static hostname-to-IP mappings

  `/etc/hostname`                             System hostname

  `/etc/resolv.conf`                          DNS resolver configuration or
                                              symlink managed by resolver
                                              software

  `/etc/nsswitch.conf`                        Name-service lookup order

  `/etc/services`                             Well-known service-to-port mappings

  `/etc/protocols`                            IP protocol number mappings

  `/etc/networks`                             Network name mappings

  `/etc/sysconfig/network-scripts/`           Legacy RHEL network scripts

  `/etc/NetworkManager/`                      NetworkManager configuration

  `/etc/NetworkManager/system-connections/`   Saved NetworkManager connection
                                              profiles

  `/etc/NetworkManager/NetworkManager.conf`   Main NetworkManager configuration

  `/etc/hosts.allow`                          Legacy TCP Wrappers allow
                                              configuration, where supported

  `/etc/hosts.deny`                           Legacy TCP Wrappers deny
                                              configuration, where supported

  `/etc/ssh/sshd_config`                      SSH server configuration

  `/proc/net/`                                Kernel network state and statistics

  `/sys/class/net/`                           Network interface information
  -------------------------------------------------------------------------------

Inspect files:

``` bash
cat /etc/hosts
cat /etc/resolv.conf
cat /etc/hostname
cat /etc/nsswitch.conf
cat /etc/services
cat /etc/protocols
```

Search examples:

``` bash
grep -w 443 /etc/services
grep server01 /etc/hosts
```

------------------------------------------------------------------------

## 15. Kernel networking and `sysctl`

Kernel parameters influence forwarding, TCP behavior, queue sizes, and
other network functions.

### 15.1 `sysctl`

  --------------------------------------------------------------------------------
  Command                                      Explanation
  -------------------------------------------- -----------------------------------
  `sysctl -a`                                  Display kernel parameters

  `sysctl net.ipv4.ip_forward`                 Check IPv4 forwarding

  `sysctl net.ipv4.conf.all.forwarding`        Check forwarding setting

  `sysctl -w net.ipv4.ip_forward=1`            Enable IPv4 forwarding at runtime

  `sysctl -w net.ipv4.ip_forward=0`            Disable IPv4 forwarding at runtime

  `sysctl net.ipv6.conf.all.forwarding`        Check IPv6 forwarding

  `sysctl -w net.ipv6.conf.all.forwarding=1`   Enable IPv6 forwarding at runtime

  `sysctl net.ipv4.tcp_syncookies`             Check SYN-cookie setting

  `sysctl net.ipv4.tcp_fin_timeout`            Check FIN-WAIT-2 timeout setting

  `sysctl net.core.somaxconn`                  Check maximum listen backlog

  `sysctl net.ipv4.ip_local_port_range`        Check ephemeral port range

  `sysctl -p`                                  Load default sysctl configuration
                                               file

  `sysctl --system`                            Load system-wide sysctl
                                               configuration files
  --------------------------------------------------------------------------------

### 15.2 Important kernel parameters

  Parameter                        Purpose
  -------------------------------- ---------------------------------
  `net.ipv4.ip_forward`            IPv4 packet forwarding
  `net.ipv6.conf.all.forwarding`   IPv6 packet forwarding
  `net.ipv4.tcp_syncookies`        SYN flood mitigation mechanism
  `net.ipv4.tcp_fin_timeout`       FIN-WAIT-2 timeout
  `net.core.somaxconn`             Maximum listen backlog limit
  `net.core.netdev_max_backlog`    Maximum queued incoming packets
  `net.ipv4.ip_local_port_range`   Ephemeral port range
  `net.ipv4.conf.all.rp_filter`    Reverse path filtering
  `net.ipv4.tcp_max_syn_backlog`   Maximum pending SYN requests
  `net.ipv4.tcp_keepalive_time`    TCP keepalive starting time

### 15.3 Kernel networking information

``` bash
cat /proc/net/dev
cat /proc/net/route
cat /proc/net/arp
cat /proc/net/tcp
cat /proc/net/udp
cat /proc/net/snmp
cat /proc/net/sockstat
```

  Command                          Explanation
  -------------------------------- ------------------------------------------------------
  `nstat`                          Display kernel network statistics
  `nstat -az`                      Display all counters, including zero-valued counters
  `ip netns list`                  List network namespaces
  `ip netns add testns`            Create a network namespace
  `ip netns exec testns ip addr`   Run command in namespace
  `ip netns delete testns`         Delete namespace
  `bridge link`                    Display bridge interfaces
  `bridge fdb show`                Display bridge forwarding database
  `bridge vlan show`               Display bridge VLAN configuration
  `tc qdisc show`                  Display traffic-control queue disciplines
  `tc class show dev ens3`         Display traffic-control classes
  `tc filter show dev ens3`        Display traffic-control filters

------------------------------------------------------------------------

## 16. TCP and UDP testing commands

### 16.1 Netcat (`nc`)

  -----------------------------------------------------------------------
  Command                             Explanation
  ----------------------------------- -----------------------------------
  `nc -vz 192.168.1.10 22`            Test TCP port 22

  `nc -vz 192.168.1.10 8080`          Test TCP port 8080

  `nc -zv host 1-1000`                Test a TCP port range; use only on
                                      authorized hosts

  `nc -l 8080`                        Listen on port 8080 (syntax varies
                                      by implementation)

  `nc -l -p 8080`                     Listen using traditional syntax on
                                      implementations that support it

  `nc -u host 53`                     Use UDP

  `nc -v host 443`                    Verbose connection attempt

  `nc -w 3 host 443`                  Set timeout

  `nc -4 host 443`                    Force IPv4

  `nc -6 host 443`                    Force IPv6

  `nc -h`                             Display help
  -----------------------------------------------------------------------

### 16.2 `socat`

`socat` connects two data streams and can be used for relays, testing,
and port forwarding.

  --------------------------------------------------------------------------------------
  Command                                            Explanation
  -------------------------------------------------- -----------------------------------
  `socat -h`                                         Display help

  `socat -V`                                         Display version

  `socat - TCP:google.com:443`                       Connect standard input/output to
                                                     TCP service

  `socat TCP-LISTEN:8080,fork STDOUT`                Listen on TCP port 8080

  `socat - UDP:192.168.1.10:53`                      Connect standard input/output to
                                                     UDP endpoint

  `socat TCP-LISTEN:8080,fork TCP:192.168.1.20:80`   Basic TCP forwarding relay
  --------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 17. HTTP, HTTPS, SSL and TLS troubleshooting

### 17.1 `curl`

  -------------------------------------------------------------------------------------------------------
  Command                                                             Explanation
  ------------------------------------------------------------------- -----------------------------------
  `curl https://google.com`                                           Fetch a URL

  `curl -I https://google.com`                                        Display response headers

  `curl -v https://google.com`                                        Display verbose connection details

  `curl -k https://example.com`                                       Skip certificate verification
                                                                      (testing only; insecure)

  `curl -L https://example.com`                                       Follow redirects

  `curl -o output.html https://example.com`                           Save response to a named file

  `curl -O https://example.com/file.zip`                              Save using remote filename

  `curl -X GET https://example.com`                                   Explicitly send GET

  `curl -X POST https://example.com/api`                              Explicitly send POST

  `curl -H "Content-Type: application/json" URL`                      Set HTTP header

  `curl -d '{"name":"test"}' URL`                                     Send request data

  `curl --connect-timeout 5 URL`                                      Set connection timeout

  `curl --max-time 10 URL`                                            Set total operation timeout

  `curl -w "%{http_code}\\n" -o /dev/null -s URL`                     Print HTTP status code

  `curl --resolve example.com:443:192.168.1.10 https://example.com`   Test domain against a specified IP
                                                                      while preserving hostname/SNI
  -------------------------------------------------------------------------------------------------------

### 17.2 `openssl`

  ---------------------------------------------------------------------------------------------------------
  Command                                                               Explanation
  --------------------------------------------------------------------- -----------------------------------
  `openssl version`                                                     Display OpenSSL version

  `openssl s_client -connect example.com:443`                           Inspect TLS connection

  `openssl s_client -connect example.com:443 -servername example.com`   Test TLS with SNI

  `openssl s_client -connect example.com:443 -showcerts`                Display certificate chain

  `openssl s_client -connect example.com:443 -tls1_2`                   Test TLS 1.2

  `openssl s_client -connect example.com:443 -tls1_3`                   Test TLS 1.3

  `openssl x509 -in cert.pem -noout -text`                              Display certificate details

  `openssl x509 -in cert.pem -noout -dates`                             Display validity dates

  `openssl x509 -in cert.pem -noout -subject -issuer`                   Display subject and issuer

  `openssl x509 -in cert.pem -noout -fingerprint`                       Display certificate fingerprint

  `openssl verify cert.pem`                                             Verify certificate against
                                                                        configured trust store

  `openssl s_client -connect example.com:443 < /dev/null`               Test TLS handshake and exit
  ---------------------------------------------------------------------------------------------------------

Example certificate check:

``` bash
echo | openssl s_client \
  -connect example.com:443 \
  -servername example.com 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

------------------------------------------------------------------------

## 18. SSH and remote networking commands

  -------------------------------------------------------------------------------
  Command                                     Explanation
  ------------------------------------------- -----------------------------------
  `ssh user@192.168.1.10`                     Connect to remote server

  `ssh -p 2222 user@server`                   Connect using custom port

  `ssh -i key.pem user@server`                Connect using private key

  `ssh -v user@server`                        Verbose connection troubleshooting

  `ssh -vvv user@server`                      Maximum verbose debugging

  `ssh -N -L 8080:localhost:80 user@server`   Create local port forward

  `ssh -N -R 8080:localhost:80 user@server`   Create remote port forward

  `ssh -J user@bastion user@private-server`   Connect through jump host

  `scp file.txt user@server:/tmp/`            Copy local file to server

  `scp user@server:/tmp/file.txt .`           Copy remote file locally

  `scp -P 2222 file.txt user@server:/tmp/`    SCP using custom SSH port

  `sftp user@server`                          Open interactive file transfer

  `ssh-keygen`                                Generate SSH keys

  `ssh-add ~/.ssh/id_ed25519`                 Add key to SSH agent

  `ssh-add -l`                                List loaded SSH keys

  `ssh-keyscan server`                        Retrieve SSH host public keys

  `ssh -G server`                             Display evaluated SSH configuration

  `sshd -t`                                   Validate SSH daemon configuration

  `systemctl status sshd`                     Check SSH service
  -------------------------------------------------------------------------------

------------------------------------------------------------------------

## 19. VPN and tunneling commands

  Command                             Explanation
  ----------------------------------- -----------------------------------------------------
  `ip tunnel show`                    Display configured IP tunnels
  `ip tunnel add`                     Create an IP tunnel; requires parameters
  `ip tunnel del`                     Delete an IP tunnel
  `ip tuntap show`                    Display TUN/TAP interfaces
  `ip tuntap add dev tun0 mode tun`   Create a TUN interface
  `ip tuntap add dev tap0 mode tap`   Create a TAP interface
  `wg show`                           Display WireGuard status
  `wg showconf wg0`                   Display WireGuard interface configuration
  `wg-quick up wg0`                   Start WireGuard interface
  `wg-quick down wg0`                 Stop WireGuard interface
  `openvpn --config client.ovpn`      Start OpenVPN using configuration
  `ip xfrm state`                     Display IPsec transformation states
  `ip xfrm policy`                    Display IPsec policies
  `ipsec status`                      Display IPsec status if supported by implementation
  `ipsec statusall`                   Display detailed IPsec status

------------------------------------------------------------------------

## 20. VLAN, bridge, bonding and network virtualization

### VLAN

  --------------------------------------------------------------------------------------------
  Command                                                  Explanation
  -------------------------------------------------------- -----------------------------------
  `ip -d link show`                                        Display detailed interface
                                                           information

  `ip link add link ens3 name ens3.100 type vlan id 100`   Create VLAN 100 on ens3

  `ip link show ens3.100`                                  Inspect VLAN interface

  `ip link set ens3.100 up`                                Enable VLAN interface

  `ip link del ens3.100`                                   Delete VLAN interface
  --------------------------------------------------------------------------------------------

### Linux bridge

  Command                         Explanation
  ------------------------------- ------------------------------
  `ip link add br0 type bridge`   Create bridge
  `ip link set br0 up`            Enable bridge
  `ip link set ens3 master br0`   Attach interface to bridge
  `ip link set ens3 nomaster`     Detach interface from master
  `bridge link show`              Display bridge ports
  `bridge fdb show`               Display forwarding database
  `ip link del br0`               Delete bridge

### Bonding

  Command                         Explanation
  ------------------------------- ----------------------------------------
  `cat /proc/net/bonding/bond0`   Inspect bonding status
  `modinfo bonding`               Display bonding module information
  `lsmod \| grep bonding`         Check whether bonding module is loaded
  `ip -d link show bond0`         Inspect bonding interface

### Network namespaces

  Command                            Explanation
  ---------------------------------- ------------------------------------------
  `ip netns list`                    List namespaces
  `ip netns add ns1`                 Create namespace
  `ip netns exec ns1 ip addr`        Run address command inside namespace
  `ip netns exec ns1 ip route`       Display namespace routes
  `ip netns exec ns1 ping 8.8.8.8`   Test connectivity from namespace
  `ip netns pids ns1`                List processes associated with namespace
  `ip netns delete ns1`              Delete namespace

Network namespaces are fundamental to understanding container network
isolation.

------------------------------------------------------------------------

## 21. Docker networking commands

  ---------------------------------------------------------------------------------------
  Command                                             Explanation
  --------------------------------------------------- -----------------------------------
  `docker network ls`                                 List Docker networks

  `docker network inspect bridge`                     Inspect a Docker network

  `docker network create mynet`                       Create a network

  `docker network rm mynet`                           Delete a network

  `docker network connect mynet container1`           Connect container to network

  `docker network disconnect mynet container1`        Disconnect container from network

  `docker network prune`                              Remove unused networks

  `docker inspect container1`                         Inspect container configuration

  `docker port container1`                            Display published container ports

  `docker ps`                                         Display running containers

  `docker exec -it container1 ip addr`                Inspect container addresses if `ip`
                                                      exists in image

  `docker exec -it container1 ip route`               Inspect container routes if `ip`
                                                      exists

  `docker exec -it container1 cat /etc/resolv.conf`   Inspect container DNS configuration

  `docker exec -it container1 ss -tulpn`              Inspect listening ports if `ss`
                                                      exists
  ---------------------------------------------------------------------------------------

Minimal container images may not include diagnostic utilities. Use an
approved debug image or inspect from the host when needed.

------------------------------------------------------------------------

## 22. Kubernetes networking commands

  -------------------------------------------------------------------------------------------------------------
  Command                                                                   Explanation
  ------------------------------------------------------------------------- -----------------------------------
  `kubectl get nodes -o wide`                                               Display node IP addresses

  `kubectl get pods -A -o wide`                                             Display pod IPs and node placement

  `kubectl get services -A`                                                 Display services

  `kubectl get svc -A -o wide`                                              Display services with additional
                                                                            information

  `kubectl get endpoints -A`                                                Display service endpoints

  `kubectl get endpointslices -A`                                           Display EndpointSlices

  `kubectl get ingress -A`                                                  Display ingress resources

  `kubectl get networkpolicies -A`                                          Display network policies

  `kubectl describe pod POD_NAME -n NAMESPACE`                              Inspect pod details and events

  `kubectl describe svc SERVICE_NAME -n NAMESPACE`                          Inspect service configuration

  `kubectl exec -it POD_NAME -n NAMESPACE -- ip addr`                       Inspect pod addresses if tool
                                                                            exists

  `kubectl exec -it POD_NAME -n NAMESPACE -- ip route`                      Inspect pod routes if tool exists

  `kubectl exec -it POD_NAME -n NAMESPACE -- cat /etc/resolv.conf`          Inspect pod DNS configuration

  `kubectl exec -it POD_NAME -n NAMESPACE -- nslookup kubernetes.default`   Test cluster DNS if nslookup exists

  `kubectl logs POD_NAME -n NAMESPACE`                                      Inspect application logs

  `kubectl get pods -n kube-system -o wide`                                 Inspect system pods

  `kubectl get daemonsets -n kube-system`                                   Inspect CNI-related DaemonSets

  `kubectl get configmap coredns -n kube-system -o yaml`                    Inspect CoreDNS configuration

  `kubectl get networkpolicy -A -o yaml`                                    Inspect network policy definitions

  `kubectl get svc kubernetes -o yaml`                                      Inspect Kubernetes API service

  `kubectl get events -A --sort-by=.lastTimestamp`                          Inspect cluster events
  -------------------------------------------------------------------------------------------------------------

Important Kubernetes networking components:

-   **CNI (Container Network Interface):** Provides pod network
    connectivity.
-   **CoreDNS:** Provides DNS resolution inside the cluster.
-   **kube-proxy:** Implements Service networking in supported proxy
    modes; some clusters use alternatives.
-   **Ingress controller:** Routes external HTTP/HTTPS traffic to
    services.
-   **NetworkPolicy:** Controls allowed pod traffic when supported by
    the CNI.

------------------------------------------------------------------------

## 23. Network troubleshooting and debugging utilities

  -------------------------------------------------------------------------
  Command                               Explanation
  ------------------------------------- -----------------------------------
  `dmesg`                               Display kernel messages

  `dmesg \| grep -i network`            Search kernel messages for
                                        network-related entries

  `journalctl -u NetworkManager`        Inspect NetworkManager logs

  `journalctl -u NetworkManager -f`     Follow NetworkManager logs

  `journalctl -u firewalld`             Inspect firewalld logs

  `journalctl -u systemd-resolved`      Inspect resolver logs

  `systemctl status NetworkManager`     Check NetworkManager service

  `systemctl restart NetworkManager`    Restart NetworkManager; may
                                        interrupt connectivity

  `systemctl status systemd-resolved`   Check systemd-resolved

  `ip monitor`                          Monitor network state changes

  `ip monitor link`                     Monitor interface changes

  `ip monitor address`                  Monitor address changes

  `ip monitor route`                    Monitor route changes

  `nstat`                               Inspect network counters

  `ss -s`                               Inspect socket summary

  `lsof -i`                             Inspect network-related open files

  `fuser -v 53/udp`                     Find processes using UDP port 53

  `strace -e trace=network -p PID`      Trace network-related system calls
                                        for a process

  `perf trace`                          Trace system calls and kernel
                                        activity

  `bpftool net`                         Inspect networking-related eBPF
                                        attachments

  `bpftool prog show`                   Display loaded BPF programs
  -------------------------------------------------------------------------

------------------------------------------------------------------------

## 24. Network automation and configuration commands

  Command                                   Explanation
  ----------------------------------------- -------------------------------------------
  `ip -j addr`                              Output address information as JSON
  `ip -j route`                             Output routes as JSON
  `nmcli -t device status`                  Output device status in terse format
  `nmcli -g IP4.ADDRESS device show ens3`   Extract IPv4 addresses
  `jq`                                      Parse JSON output
  `awk`                                     Extract/process networking information
  `grep`                                    Search networking configuration
  `sed`                                     Transform configuration text
  `watch -n 2 ip addr`                      Refresh address display every two seconds
  `watch -n 2 ip route`                     Refresh route display
  `watch -n 2 ss -s`                        Refresh socket statistics
  `timeout 5 ping -c 3 8.8.8.8`             Run a bounded ping test
  `timeout 5 nc -vz server 443`             Run a bounded port test
  `logger "Network test completed"`         Write a message to system log

------------------------------------------------------------------------

## 25. Package installation

Not all utilities are installed by default.

### Rocky Linux / RHEL

``` bash
sudo dnf install -y iproute
sudo dnf install -y net-tools
sudo dnf install -y bind-utils
sudo dnf install -y iputils
sudo dnf install -y traceroute
sudo dnf install -y mtr
sudo dnf install -y tcpdump
sudo dnf install -y nmap-ncat
sudo dnf install -y lsof
sudo dnf install -y ethtool
sudo dnf install -y NetworkManager
sudo dnf install -y firewalld
sudo dnf install -y iptables
sudo dnf install -y nftables
sudo dnf install -y conntrack-tools
sudo dnf install -y iperf3
sudo dnf install -y nmap
sudo dnf install -y wireshark-cli
```

Optional utilities such as `iftop`, `nethogs`, `vnstat`, and `termshark`
may require EPEL or another enabled repository, depending on the OS
version.

### Ubuntu / Debian

``` bash
sudo apt update

sudo apt install -y iproute2
sudo apt install -y net-tools
sudo apt install -y dnsutils
sudo apt install -y iputils-ping
sudo apt install -y traceroute
sudo apt install -y mtr-tiny
sudo apt install -y tcpdump
sudo apt install -y netcat-openbsd
sudo apt install -y lsof
sudo apt install -y ethtool
sudo apt install -y network-manager
sudo apt install -y firewalld
sudo apt install -y iptables
sudo apt install -y nftables
sudo apt install -y conntrack
sudo apt install -y iperf3
sudo apt install -y nmap
sudo apt install -y tshark
```

Package names and availability can differ by release and repository
configuration.

------------------------------------------------------------------------

## 26. Production troubleshooting workflow

Scenario: An application on a Rocky Linux EC2 instance is not
accessible.

### Step 1 -- Check the network interface

``` bash
ip -br addr
ip link
```

Check whether the interface is up and has the expected IP address.

### Step 2 -- Check routes and gateway

``` bash
ip route
ip route get 8.8.8.8
```

Check the default route and route selection.

### Step 3 -- Check IP connectivity

``` bash
ping -c 4 8.8.8.8
```

Test basic IP reachability. Remember that ICMP may be blocked.

### Step 4 -- Check DNS

``` bash
dig google.com
getent hosts google.com
```

Check DNS server responses and system name resolution.

### Step 5 -- Check application listening port

``` bash
sudo ss -tulpn
```

Confirm whether the application is listening on the expected address and
port.

### Step 6 -- Check host firewall

``` bash
sudo firewall-cmd --list-all
sudo nft list ruleset
```

Also inspect AWS Security Groups, Network ACLs, route tables, subnet
configuration, and relevant load balancer rules.

### Step 7 -- Check application response

``` bash
curl -v http://localhost:8080
curl -v http://SERVER_IP:8080
```

Compare local and server-IP access. Check whether the application binds
to `127.0.0.1` or an externally reachable interface.

### Step 8 -- Capture packets

``` bash
sudo tcpdump -i any -nn port 8080
```

Check whether requests arrive and whether responses leave.

------------------------------------------------------------------------

## 27. Networking command learning priorities

  -----------------------------------------------------------------------
  Priority                Category                Commands to master
  ----------------------- ----------------------- -----------------------
  1                       Interfaces              `ip addr`, `ip link`,
                                                  `ifconfig`

  2                       IP and subnet           `ipcalc`, `hostname -I`

  3                       Routing                 `ip route`,
                                                  `ip route get`

  4                       ARP                     `ip neigh`, `arping`

  5                       DNS                     `dig`, `nslookup`,
                                                  `getent`, `host`

  6                       Connectivity            `ping`, `traceroute`,
                                                  `mtr`, `tracepath`

  7                       Ports                   `ss`, `nc`, `lsof`,
                                                  `fuser`

  8                       Packet analysis         `tcpdump`, `tshark`

  9                       NetworkManager          `nmcli`, `nmtui`

  10                      Firewall                `firewall-cmd`,
                                                  `iptables`, `nft`

  11                      Performance             `sar`, `iftop`,
                                                  `iperf3`, `ethtool`

  12                      Advanced                `sysctl`, `tc`,
                                                  `bridge`, `ip netns`

  13                      Application networking  `curl`, `openssl`,
                                                  `ssh`

  14                      Container networking    Docker and Kubernetes
                                                  networking commands
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 28. Practical networking exercises

Run these on a Linux practice machine. Some require packages, `sudo`, or
access to the internet.

  ---------------------------------------------------------------------------------------------------------------------------------
                           No. Exercise              Command
  ---------------------------- --------------------- ------------------------------------------------------------------------------
                             1 Display all network   `ip -br addr`
                               interfaces            

                             2 Find default gateway  `ip route`

                             3 Find route to Google  `ip route get 8.8.8.8`
                               DNS                   

                             4 Display neighbor      `ip neigh`
                               table                 

                             5 Resolve Google's      `dig google.com`
                               domain                

                             6 Check listening ports `ss -tulpn`

                             7 Test HTTPS TCP        `nc -vz google.com 443`
                               connectivity          

                             8 Trace network path    `traceroute -n google.com`

                             9 Check interface       `ip -s link`
                               statistics            

                            10 Inspect firewall      `firewall-cmd --list-all`
                               configuration         

                            11 Inspect TLS           `openssl s_client -connect google.com:443 -servername google.com </dev/null`
                               certificate           

                            12 Capture DNS traffic   `sudo tcpdump -i any -nn port 53`
  ---------------------------------------------------------------------------------------------------------------------------------

### Safety notes

-   Some commands require installation, elevated privileges, or a
    compatible Linux distribution.
-   Do not run interface-down, route-delete, firewall-flush, or other
    disruptive commands on a remote production server just for practice.
-   Avoid `iptables -F`, `nft flush ruleset`, and firewall policy
    changes unless you understand the impact and have a recovery route.
-   Use port scanning and packet capture only on systems and networks
    you own or are authorized to test.
-   Treat `curl -k` as a temporary diagnostic option, not a production
    security fix.
-   Changes made with `ip` commands are often runtime-only; use the
    distribution's network configuration manager for persistent
    settings.

## Final learning roadmap for AWS DevOps

Build strength in these five areas:

1.  **Linux networking:** IP addressing, subnetting, routing, DNS,
    TCP/UDP, ports, and firewalls.
2.  **AWS networking:** VPC, CIDR, public/private subnets, route tables,
    Internet Gateway, NAT Gateway, Security Groups, Network ACLs, VPC
    endpoints, and VPC peering.
3.  **Container networking:** Docker bridge, port mapping, network
    namespaces, and veth pairs.
4.  **Kubernetes networking:** CNI, Pod networking, ClusterIP, NodePort,
    LoadBalancer, Ingress, CoreDNS, and NetworkPolicy.
5.  **Production troubleshooting:** `tcpdump`, `ss`, `ip route`, `dig`,
    `curl`, `traceroute`, and firewall tools.

**Remember:** Knowing many commands is not the same as understanding
networking. The real skill is diagnosing why a packet cannot travel from
one host, subnet, or pod to another---and proving where the traffic is
being blocked.
