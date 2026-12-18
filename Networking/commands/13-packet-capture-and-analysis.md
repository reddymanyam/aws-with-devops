# 13. Packet capture and analysis

[Back to command index](README.md)

Capture limited traffic on authorized systems to verify packet flow.

## Command reference

### List capture interfaces

```bash
tcpdump -D
```

### Capture 20 packets without name resolution

```bash
tcpdump -ni ens3 -c 20
```

### HTTPS TCP traffic

```bash
tcpdump -ni ens3 -c 20 'tcp port 443'
```

### Filter by host

```bash
tcpdump -ni ens3 -c 20 'host 192.0.2.10'
```

### ARP frames

```bash
tcpdump -ni ens3 -c 20 arp
```

### DNS traffic

```bash
tcpdump -ni ens3 -c 20 'udp port 53 or tcp port 53'
```

### TCP SYN packets (IPv4 filter)

```bash
tcpdump -ni ens3 -c 20 'tcp[tcpflags] & tcp-syn != 0'
```

### Save bounded packet capture

```bash
tcpdump -ni ens3 -c 100 -w capture.pcap
```

### Read saved capture

```bash
tcpdump -nn -r capture.pcap
```

### Inspect possible TCP retransmissions if tshark installed

```bash
tshark -r capture.pcap -Y 'tcp.analysis.retransmission'
```

## Troubleshooting notes

SYN followed by SYN-ACK and ACK indicates TCP establishment. Repeated SYN without response suggests a path or filtering issue but is not definitive. Captures can contain sensitive data; restrict access and avoid capturing unnecessary payloads.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
