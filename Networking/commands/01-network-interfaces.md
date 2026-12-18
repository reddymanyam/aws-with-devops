# 01. Network interfaces

[Back to command index](README.md)

Inspect physical and virtual interfaces, link state, counters and drivers.

## Command reference

### Compact link status

```bash
ip -br link
```

### Compact addresses and state

```bash
ip -br addr
```

### Detailed interface flags and MTU

```bash
ip link show dev ens3
```

### RX/TX counters, errors and drops

```bash
ip -s link show dev ens3
```

### Link detection, speed and duplex where supported

```bash
ethtool ens3
```

### Driver and firmware information

```bash
ethtool -i ens3
```

### Driver-specific counters

```bash
ethtool -S ens3
```

### List kernel network interfaces

```bash
ls /sys/class/net
```

### Show detailed virtual interface types

```bash
ip -d link show
```

### LAB: enable interface

```bash
ip link set dev ens4 up
```

### LAB: disable interface; may disconnect traffic

```bash
ip link set dev ens4 down
```

## Troubleshooting notes

UP means administratively enabled; LOWER_UP indicates lower-layer carrier. Virtual NICs may not expose physical speed. Compare error counters over time.

## Practice

Run the read-only inspection commands first. Record the output, identify the relevant interface or connection, and explain what the result tells you. Commands marked LAB change configuration and should only be used in an isolated lab with recovery access. Replace example addresses and interface/profile names with valid lab values.
