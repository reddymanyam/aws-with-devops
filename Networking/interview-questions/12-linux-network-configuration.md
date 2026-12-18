# 12. Linux network configuration

### Q1. What is NetworkManager?

**Answer:** A service that manages network configuration profiles and devices. The Linux kernel performs actual packet processing.

### Q2. What is the difference between a device and a profile?

**Answer:** A device is an interface; a profile stores settings that can be applied to it. Inspect with `nmcli device status` and `nmcli con show`.

### Q3. Where are Rocky Linux 9 NetworkManager profiles stored?

**Answer:** Commonly /etc/NetworkManager/system-connections/ as keyfiles. Other profile locations or management mechanisms can exist.

### Q4. What is temporary versus persistent configuration?

**Answer:** `ip addr add` modifies runtime state; `nmcli con modify` saves profile settings for activation and future boots.

### Q5. How do you prevent a private interface from installing a default route?

**Answer:** In a lab use `nmcli con modify PROFILE ipv4.never-default yes`, then safely apply the profile. Confirm with `ip route`.

### Q6. Can one interface have multiple IP addresses?

**Answer:** Yes. Linux supports multiple addresses; cloud providers must also authorize or assign them to the interface.

### Q7. What is /etc/hosts?

**Answer:** A local hostname mapping file. The OS lookup order is controlled by /etc/nsswitch.conf; dig does not consult hosts for target lookups.

### Q8. What is IP forwarding?

**Answer:** The kernel capability to route packets between interfaces. Check `sysctl net.ipv4.ip_forward`; forwarding also requires routes and firewall permission.

### Q9. Why might static IP configuration disappear after reboot?

**Answer:** It may have been applied only at runtime, or overwritten by a connection manager or cloud-init. Inspect persistent profiles and logs.
