---
name: securing-web-apps
description: Writes, reviews, and hardens web application code against the OWASP Top 10:2025 and ASVS 5.0 — access control, injection, XSS, CSRF, SSRF, authentication, sessions, passkeys, OAuth/OIDC, JWT, file uploads, security headers, CSP, CORS, secrets, error handling, and logging. Use when building or changing any web endpoint, form, login, API route, middleware, or frontend that handles user data; when asked for a security review, audit, pentest prep, or vulnerability fix; or when working in React, Next.js, Node/Express, Django, FastAPI, Rails, Laravel, Spring, or Go web code.
license: MIT
metadata:
  author: brooklyn-bruce
  version: "1.0.0"
  standards: "OWASP Top 10:2025, OWASP ASVS 5.0.0, OWASP Cheat Sheet Series, NIST SP 800-63B"
---

# Securing web apps

Every request is hostile until proven otherwise. Security lives on the server; the browser is a convenience layer an attacker fully controls.

## Workflow

```
Web security progress
- [ ] 1. Trust boundaries mapped (who calls what, with which identity)
- [ ] 2. Mini threat model done (STRIDE per boundary)
- [ ] 3. Secure defaults applied (rules below)
- [ ] 4. Code checked against references/owasp-top10-2025.md
- [ ] 5. Abuse-case tests written and passing
- [ ] 6. Scanners run (scripts/scan.sh) and findings triaged
- [ ] 7. Findings reported in the format below
```

1. **Map boundaries.** List entry points (routes, server actions, webhooks, queues, cron, file parsers) and the identity each runs as. Done when every entry point is listed.
2. **Threat model.** For each boundary ask STRIDE: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege. Record the top risks in 3–10 lines.
3. **Apply the rules below** while writing code, not after.
4. **Check** each changed file against `references/owasp-top10-2025.md`. Done when every category is marked addressed or N/A with a reason.
5. **Abuse tests.** For every authorization rule write a test where user B tries user A's object and gets 403/404. Add tests for invalid input, oversized payloads, and replayed requests.
6. **Scan.** Run `scripts/scan.sh` (secrets, SAST, dependency audit, require complete coverage). For deployed URLs run `python3 scripts/check_headers.py https://example.com`.
7. **Report** using the findings format.

## Rules that apply to every change

**Access control (A01)**
- Deny by default. Authorize on the server for every request, at the object level: `WHERE id = $1 AND tenant_id = $2`, never `WHERE id = $1` alone.
- Derive the user and tenant from the verified session/token, never from the request body, query, or a header the client sets.
- Middleware is a first line, not the only line: re-check authorization inside the handler or data layer (Next.js CVE-2025-29927 bypassed middleware-only auth).
- Outbound fetches of user-supplied URLs go through an allowlist and block private, loopback, link-local, and metadata ranges after DNS resolution (SSRF).

**Injection (A05) and XSS**
- Parameterized queries or an ORM's bound parameters; never string-concatenate SQL, NoSQL filters, shell commands, LDAP, or XPath.
- No shell: call executables with an argument array (`execFile`, `subprocess.run([...], shell=False)`).
- Context-aware output encoding; rely on framework auto-escaping and never feed user data into `dangerouslySetInnerHTML`, `v-html`, `|safe`, `innerHTML`, `eval`, `new Function`, or template compilation. When HTML is required, sanitize with DOMPurify (client) or a vetted server sanitizer with an allowlist.
- Validate input at the boundary with a schema (Zod, Pydantic, Joi, Bean Validation): type, length, range, format, and an allowlist of fields (blocks mass assignment).

**Authentication and sessions (A07)** — details in `references/auth-sessions.md`
- Use a proven identity provider or framework auth; build custom auth only when required.
- Passwords hashed with Argon2id (or scrypt/bcrypt where unavailable). Passkeys (WebAuthn) offered; MFA for privileged accounts.
- Session cookies: `HttpOnly; Secure; SameSite=Lax` (or `Strict`), `__Host-` prefix, rotate session ID on login and privilege change, server-side invalidation on logout.
- Rate-limit and add progressive delays on login, signup, password reset, OTP, and any enumeration-prone endpoint.

**Browser hardening (A02)** — details in `references/browser-hardening.md`
- Ship the header baseline from `assets/security-headers/`: strict CSP with nonces, HSTS, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `frame-ancestors`, `Permissions-Policy`, COOP.
- CORS: explicit origin allowlist; never reflect `Origin` with credentials; never `*` with credentials.
- CSRF: SameSite cookies plus a CSRF token or Origin/`Sec-Fetch-Site` check on every state-changing request using cookie auth.

**Crypto and secrets (A04)**
- TLS 1.2+ everywhere (prefer 1.3); no custom crypto. Use libsodium/Web Crypto/platform libraries: AES-256-GCM or ChaCha20-Poly1305, Ed25519/ECDSA P-256, SHA-256+, CSPRNG for tokens (≥128 bits).
- Secrets come from a secret manager or environment at runtime; nothing secret is committed, logged, or bundled into client code (`NEXT_PUBLIC_*`, `VITE_*`, `REACT_APP_*` are public by definition).

**Errors and logging (A09, A10)**
- Fail closed: on exception, timeout, or missing data, the request is denied, not allowed.
- Users see a generic message and a request ID; logs get the detail. No stack traces, SQL, or internal paths in responses.
- Log security events (auth success/failure, access denied, admin actions, input validation failures) as structured JSON with user, IP, request ID; never log passwords, tokens, full card numbers, or session IDs.

**Files and uploads**
- Allowlist extensions and verify magic bytes; cap size; rename to a random ID; store outside the web root or in object storage with private ACLs; serve with `Content-Disposition: attachment` and correct `Content-Type`; scan for malware when files are shared between users; strip image metadata.

**Supply chain (A03)**
- Lockfile committed; install with `npm ci` / `pip install --require-hashes` / equivalent; pin versions; review new dependencies (maintainers, downloads, install scripts, typosquats); Dependabot/Renovate on.

## References

- `references/owasp-top10-2025.md` — read for every review: each of the ten categories with vulnerable vs fixed code and tests.
- `references/auth-sessions.md` — read when touching login, signup, passwords, passkeys, MFA, OAuth/OIDC, JWT, sessions, password reset, or account recovery.
- `references/browser-hardening.md` — read when configuring headers, CSP, CORS, cookies, CSRF, iframes, third-party scripts, or service workers.
- `references/framework-notes.md` — read when the code is in a specific framework (React, Next.js, Node/Express, Django, FastAPI, Rails, Laravel, Spring, Go).

## Scripts and assets

- `scripts/scan.sh [path]` — requires gitleaks, semgrep, osv-scanner, trivy and applicable manifest scanners. Use a trusted checkout. Tools may contact external services. Exit 0 means all passed, 1 requires triage, 2 means incomplete or failed execution.
- `scripts/check_headers.py URL` — fetches a URL and grades its security headers and cookies.
- `assets/security-headers/` — header configs for Nginx, Next.js, Express (helmet), and Caddy.

## Findings format

```
### [SEVERITY] Title  (Critical | High | Medium | Low | Info)
- Location: path/file.ts:42 (function or route)
- Category: A01:2025 Broken Access Control · CWE-639 · ASVS v5 section
- Impact: what an attacker gains, in one sentence
- Evidence: minimal snippet or request/response
- Fix: concrete patch or code
- Test: the test that proves the fix
```

Order findings by severity, then by ease of exploitation. State clearly when something could not be verified.
