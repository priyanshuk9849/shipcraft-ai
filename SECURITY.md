# Security scope (ShipCraft V2.2)
The hosted browser compiler is static. It does not accept credentials, customer records, remote prompts, or executable uploaded code. The requirements interview stays in memory in the browser. User-provided text is escaped in inert, Shadow DOM-isolated design previews; the archive is assembled from known source assets and a bounded, validated declarative schema. Unsupported live integrations are flagged, not faked.

Generated Python apps enforce:
- per-account records and reference authorization with parameterized SQL;
- PBKDF2 salted password hashes and hashed, expiring opaque sessions;
- HttpOnly/SameSite cookies, Secure and HSTS for HTTPS origins;
- authenticated resource routes; same-origin mutation and host checks;
- bounded JSON body lengths, content-type and method checks, process-local rate limits;
- CSP, framing restrictions, Permissions-Policy, nosniff, no-referrer and no-store.

The conversation export test runs the exact produced source and verifies independent signup, an account-specific relational record, rejected cross-origin and cross-account requests, invalid schemas, oversized body and non-JSON rejection, inert SQL-shaped user input, and data persistence after a restart. It is not a comprehensive penetration test.

Do not expose the single-operator local builder to the internet. Public production deployments of generated apps need HTTPS, independent penetration testing, secret handling, backups, monitoring, password recovery/verification, shared rate limits and appropriate compliance review. No software is immune to all attacks.

### V3 Agent Studio
The local API accepts only loopback host, strict session cookie, same-origin mutations and bounded request bodies. Model-produced HTML fragment, CSS and JavaScript are validated, with optional Node syntax check (no server code execution). Preview is a sandboxed browser document without same-origin privileges, forms, popups or top-level navigation, with a deny-by-default resource CSP and restricted browser permissions. Validation is defense-in-depth, not a general JavaScript malware detector; generated source must be reviewed, and the sandbox is not a guarantee against browser bugs or all in-frame navigation. Never put customer secrets or production credentials in the agent. Data apps use the separately vetted CRUD compiler; no arbitrary model-generated backend code is executed. The local session is a single-user desktop guard, **not production tenant authentication**. Do not expose the local port to the internet.
