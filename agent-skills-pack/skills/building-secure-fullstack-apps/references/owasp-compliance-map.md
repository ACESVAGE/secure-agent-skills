# OWASP compliance map

How to make a full-stack app demonstrably OWASP-compliant. Sources: ASVS 5.0.0 (https://asvs.owasp.org/ , https://github.com/OWASP/ASVS/tree/master/5.0/en), Top 10:2025 (https://owasp.org/Top10/2025/), API Security Top 10 2023 (https://owasp.org/API-Security/), Proactive Controls 2024 (https://top10proactive.owasp.org/), WSTG (https://owasp.org/www-project-web-security-testing-guide/), SAMM (https://owaspsamm.org/), Cheat Sheet Series (https://cheatsheetseries.owasp.org/).

## Contents
- What "OWASP-compliant" means
- ASVS 5.0 chapters and where each lives in a full stack
- Cross-map: Top 10:2025, API Top 10, Proactive Controls, ASVS
- WSTG test categories to run
- SAMM practices for the team
- Evidence table format
- Wording rules for claims

## What "OWASP-compliant" means

OWASP does not certify apps. The Top 10 lists are awareness documents; ASVS is the verifiable standard. A defensible claim is:

> "Verified against OWASP ASVS 5.0.0 Level 2 for <scope>, <date>, <commit>. Exceptions: <list with risk acceptance>."

So the practical recipe is:
1. Choose ASVS level (L1/L2/L3) and scope.
2. Build with the controls below.
3. Record evidence per requirement (`assets/asvs-l2-evidence.csv`).
4. Test with WSTG methods (automated + manual).
5. Track gaps with owners and dates; never claim compliance with open L-level gaps.

## ASVS 5.0 chapters and where each lives

| ASVS 5.0 chapter | Frontend | API/backend | Data | Infra/CI | Key controls |
|---|---|---|---|---|---|
| V1 Encoding and Sanitization | Framework escaping, DOMPurify | Parameterized queries, output encoding, no shell | ORM bound params | — | Context-aware encoding; sanitizer allowlists; no eval |
| V2 Validation and Business Logic | UX validation only | Schema validation (Zod/Pydantic), business limits, anti-automation | Constraints, unique keys | — | Server-side validation; rate limits; transaction integrity |
| V3 Web Frontend Security | CSP, Trusted Types, SRI, cookie flags | Headers middleware | — | CDN header rules | Nonce CSP; HSTS; frame-ancestors; CORS allowlist |
| V4 API and Web Service | — | HTTP methods, content types, GraphQL limits, WebSocket auth | — | API gateway | Schema enforcement; no verb tampering; query depth/cost limits |
| V5 File Handling | Accept attribute (UX only) | Type/size checks, rename, AV scan | Private object storage | Bucket policies | Magic-byte checks; no execution; signed URLs |
| V6 Authentication | Passkey UI, autocomplete attrs | Vetted auth library, Argon2id, MFA, rate limits | Credential tables | IdP config | NIST 800-63B aligned passwords; breached-password check |
| V7 Session Management | No tokens in storage | Server sessions, rotation, timeouts, revocation | Session store | Redis TLS | `__Host-` HttpOnly Secure SameSite cookies |
| V8 Authorization | UI hides only | Central policy, object + property checks, tenant scoping | RLS policies | IAM least privilege | Deny by default; BOLA/BFLA tests |
| V9 Self-contained Tokens | — | JWT validation (alg pin, iss, aud, exp) | — | Key rotation (JWKS) | Short lifetimes; no sensitive claims |
| V10 OAuth and OIDC | BFF holds tokens | Code + PKCE, exact redirect URIs, state, nonce | — | IdP hardening | RFC 9700 BCP |
| V11 Cryptography | Web Crypto only if needed | Vetted libs, AEAD, CSPRNG | Field-level encryption | KMS, key rotation | Crypto inventory; PQC readiness |
| V12 Secure Communication | HTTPS only | TLS 1.2+ (1.3 preferred) to all services, cert validation | TLS to DB | mTLS/service mesh internally | HSTS preload; no TLS bypass |
| V13 Configuration | No secrets in bundle | Prod config, no debug, dependency hygiene | Least-privilege DB roles | Secret manager, hardened images, IaC scanning | Secure defaults; remove unused features |
| V14 Data Protection | No sensitive data cached | Minimization, masking, `Cache-Control: no-store` | Retention, deletion, backups | Encrypted storage | Data classification; privacy rights |
| V15 Secure Coding and Architecture | Dependency review | Safe concurrency, no unsafe deserialization, SBOM | Migration safety | Supply-chain controls | Threat model; documented architecture; component inventory |
| V16 Security Logging and Error Handling | Generic errors | Structured security events, fail closed | Audit tables | Central log store, alerting | No secrets in logs; tamper resistance |
| V17 WebRTC | Media permissions UX | TURN/STUN auth, DTLS-SRTP | — | TURN server hardening | Only if the app uses WebRTC; else N/A |

Level guidance: L1 covers the most critical, externally testable requirements; L2 adds the bulk of defense-in-depth controls (most products); L3 adds requirements such as stronger crypto agility, more extensive logging integrity, and hardware-backed keys. Read the exact requirement text for your level in the ASVS document or the CSV/JSON exports in the ASVS GitHub repo before marking items.

## Cross-map

| Top 10:2025 | API Top 10 2023 | Proactive Controls 2024 | ASVS 5.0 |
|---|---|---|---|
| A01 Broken Access Control | API1 BOLA, API3 BOPLA, API5 BFLA, API7 SSRF | C1 Implement Access Control, C10 Stop SSRF | V8, V4, V1 (SSRF in V1/V15) |
| A02 Security Misconfiguration | API8 Security Misconfiguration | C5 Secure by Default Configurations | V13, V3, V4 |
| A03 Software Supply Chain Failures | API10 Unsafe Consumption of APIs (third-party trust) | C6 Keep Your Components Secure | V15, V13 |
| A04 Cryptographic Failures | — | C2 Use Cryptography to Protect Data | V11, V12, V14 |
| A05 Injection | (input handling across API1–10) | C3 Validate All Input and Handle Exceptions | V1, V2 |
| A06 Insecure Design | API6 Unrestricted Access to Sensitive Business Flows, API9 Improper Inventory Management | C4 Address Security from the Start | V2, V15 |
| A07 Authentication Failures | API2 Broken Authentication | C7 Secure Digital Identities | V6, V7, V9, V10 |
| A08 Software or Data Integrity Failures | API10 Unsafe Consumption of APIs | C6 Keep Your Components Secure | V15, V2, V9 |
| A09 Security Logging and Alerting Failures | — | C9 Implement Security Logging and Monitoring | V16 |
| A10 Mishandling of Exceptional Conditions | API4 Unrestricted Resource Consumption | C3 Validate All Input and Handle Exceptions | V16, V2, V4 |
| (browser) | — | C8 Leverage Browser Security Features | V3 |

## WSTG test categories to run

Map tests to the WSTG v4.2+ categories and record the IDs in evidence:
- WSTG-INFO: fingerprinting, endpoint enumeration, exposed files (`.git`, `.env`, source maps).
- WSTG-CONF: TLS, headers, HTTP methods, admin interfaces, cloud storage, subdomain takeover.
- WSTG-IDNT / WSTG-ATHN: registration, account enumeration, lockout, password policy, MFA bypass, reset flow.
- WSTG-ATHZ: path traversal, privilege escalation, IDOR (horizontal and vertical).
- WSTG-SESS: cookie attributes, fixation, CSRF, logout, timeout, JWT tests.
- WSTG-INPV: SQLi, NoSQLi, XSS (reflected/stored/DOM), SSTI, SSRF, command injection, HTTP smuggling, mass assignment.
- WSTG-ERRH: error handling and stack traces.
- WSTG-CRYP: weak TLS, padding oracles, sensitive data over unencrypted channels.
- WSTG-BUSL: business logic, workflow bypass, race conditions, upload of malicious files, payment manipulation.
- WSTG-CLNT: DOM XSS, clickjacking, CORS, postMessage, local storage, CSS/HTML injection.
- WSTG-APIT: API-specific tests including GraphQL.

Tooling: OWASP ZAP (baseline scan in CI on staging, full scan before release), Burp Suite for manual tests, Nuclei templates, sqlmap only with authorization on non-production.

## SAMM practices for the team

OWASP SAMM v2 business functions and what a small team should do first:
- Governance: written secure coding policy (this skill pack), security training for every developer, dependency and data policies.
- Design: threat modeling per feature (template in assets), security requirements per ASVS level, secure architecture patterns (paved roads).
- Implementation: secure build (CI in assets), secure deployment (signed artifacts, IaC), defect management (security bugs tracked with SLAs: Critical 7 days, High 30, Medium 90).
- Verification: architecture review, requirements-driven testing (ASVS/WSTG), security testing (SAST/DAST/SCA in CI).
- Operations: incident management runbook, environment hardening, operational data protection (backups, retention).
Score maturity 0–3 per practice yearly and pick two to improve.

## Evidence table format

`assets/asvs-l2-evidence.csv` columns:

```
asvs_id,chapter,level,requirement_summary,status,evidence_type,evidence_location,test_id,owner,notes
V8.2.1,Authorization,1,Function-level access restricted to permitted consumers,Met,test,tests/authz.test.ts:12,WSTG-ATHZ-02,api-team,
V6.2.1,Authentication,1,Passwords at least 8 chars (15 if single factor),Met,code,src/auth/password.ts:8,WSTG-ATHN-07,api-team,
V17.*,WebRTC,*,WebRTC requirements,N/A,decision,ADR-004,,,"App does not use WebRTC"
```

Status values: Met, Partial, Not met, N/A. Evidence types: code, test, config, document, scan, pentest. Requirement IDs in the CSV are illustrative; copy exact IDs and text from the official ASVS 5.0.0 release before an audit.

## Wording rules for claims

- Say "designed to meet ASVS 5.0 L2" until verification is done; say "verified against ASVS 5.0 L2 on <date>" only with a completed evidence table and test results.
- Never claim "OWASP certified" (no such certification exists).
- Name versions explicitly (Top 10:2025, ASVS 5.0.0, API Top 10 2023, LLM Top 10 2026).
