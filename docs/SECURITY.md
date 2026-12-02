# Security notes

- Protected routes require authentication and use owner-scoped record lookups. Job bookmark payloads are signed and time-limited; stored listing URLs are restricted to supported Adzuna HTTPS domains.
- Resume uploads are size/type/signature checked and stored under random names. They are parsed as data, never executed. Resume deletion removes the stored file and extracted profile while preserving historical assessments as documented in the privacy page.
- GitHub portfolio review uses fixed GitHub API hosts and public metadata only; it does not clone repositories or execute code.
- Adzuna requests use HTTPS, a bounded timeout and bounded response size. API credentials must remain in server-side environment configuration, not browser code.
- LAN startup binds to the selected Wi-Fi address and configures Flask's trusted-host allowlist for that address plus loopback; its inbound firewall rule is limited to Private networks and the local subnet.
- Resume preview uses text nodes in the browser. Export text is escaped when rendered into PDF paragraphs.
- Coding execution is disabled; do not execute user code in the Flask process.

Production operators should set a strong secret, enable HTTPS and secure cookies, restrict database and upload access, protect backups, monitor dependency updates, and provide an incident and retention policy. These notes are implementation observations, not a deployment security certification.
