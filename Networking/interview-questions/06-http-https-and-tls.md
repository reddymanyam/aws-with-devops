# 06. HTTP, HTTPS and TLS

### Q1. What is HTTP?

**Answer:** An application-layer request/response protocol for transferring resources. Common methods include GET, POST, PUT and DELETE.

### Q2. What is HTTPS?

**Answer:** HTTP protected by TLS, providing confidentiality, integrity and server authentication when certificates are correctly validated.

### Q3. What is the difference between SSL and TLS?

**Answer:** SSL is obsolete. TLS is its modern successor; SSL certificate is a common informal term for a TLS certificate.

### Q4. What does a certificate contain?

**Answer:** Identity information such as SAN names, public key, issuer, validity period and a digital signature.

### Q5. Does TLS encrypt all traffic using the server public key?

**Answer:** No. Modern TLS authenticates the server and establishes shared session keys; symmetric encryption protects application data.

### Q6. How do you inspect a remote certificate?

**Answer:** Run `openssl s_client -connect example.com:443 -servername example.com </dev/null` and inspect the certificate and verification output.

### Q7. What is SNI?

**Answer:** Server Name Indication communicates the requested hostname during TLS setup so a server can select the appropriate certificate.

### Q8. What causes a certificate hostname mismatch?

**Answer:** The requested hostname is not covered by the certificate SAN. Configure the correct certificate or hostname.

### Q9. What is the difference between HTTP 401, 403, 502 and 503?

**Answer:** 401 indicates authentication is required; 403 means access forbidden; 502 indicates an invalid upstream response; 503 indicates service unavailable.
