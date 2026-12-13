# OWASP Top 10:2025 — code-level reference

Source list: https://owasp.org/Top10/2025/ . Examples use TypeScript/Node and Python; the patterns transfer to any stack.

## Contents
- A01 Broken Access Control (includes SSRF)
- A02 Security Misconfiguration
- A03 Software Supply Chain Failures
- A04 Cryptographic Failures
- A05 Injection (includes XSS)
- A06 Insecure Design
- A07 Authentication Failures
- A08 Software or Data Integrity Failures
- A09 Security Logging and Alerting Failures
- A10 Mishandling of Exceptional Conditions
- Review checklist

---

## A01 Broken Access Control

Looks like: IDOR/BOLA, missing function-level checks on admin routes, tenant data leaks, path traversal, CORS misconfig, forced browsing, JWT/role tampering, SSRF.

```ts
// Vulnerable: trusts the id alone
app.get("/api/invoices/:id", auth, async (req, res) => {
  res.json(await db.invoice.findUnique({ where: { id: req.params.id } }));
});

// Fixed: scope every query by the authenticated principal
app.get("/api/invoices/:id", auth, async (req, res) => {
  const invoice = await db.invoice.findFirst({
    where: { id: req.params.id, orgId: req.user.orgId },
  });
  if (!invoice) return res.status(404).end(); // 404 avoids confirming existence
  if (!can(req.user, "invoice:read", invoice)) return res.status(403).end();
  res.json(toPublicInvoice(invoice)); // explicit output DTO, no internal fields
});
```

Controls:
- Central policy function (`can(user, action, resource)`) or a policy engine (Cedar, OPA, Casbin, Oso) used by every handler.
- Database row-level security (Postgres RLS) as defense in depth for multi-tenant data.
- Random, non-sequential IDs (UUIDv7/ULID) reduce enumeration but never replace checks.
- Path traversal: resolve the path and confirm it stays within the base directory.

```py
base = Path("/srv/uploads").resolve()
target = (base / user_supplied).resolve()
if not target.is_relative_to(base):
    raise PermissionError
```

SSRF:
```ts
import { lookup } from "node:dns/promises";
import ipaddr from "ipaddr.js";
async function assertSafeUrl(raw: string) {
  const url = new URL(raw);
  if (!["https:"].includes(url.protocol)) throw new Error("scheme");
  if (!ALLOWED_HOSTS.has(url.hostname)) throw new Error("host"); // allowlist when possible
  const addrs = await lookup(url.hostname, { all: true });
  for (const { address } of addrs) {
    const range = ipaddr.parse(address).range();
    if (range !== "unicast") throw new Error("private address"); // blocks loopback, private, linkLocal (169.254.169.254), etc.
  }
}
// Then connect to the resolved IP (or pin it) to defeat DNS rebinding; disable redirects or re-validate each hop.
```
Cloud: enforce IMDSv2 on AWS; block metadata endpoints at the network layer for workloads that fetch URLs.

Tests: user B → user A's resource = 403/404; non-admin → admin routes = 403; `../` paths rejected; metadata URL in webhook rejected.

## A02 Security Misconfiguration

Looks like: debug mode in prod, default credentials, verbose errors, directory listing, open cloud buckets, missing headers, permissive CORS, unnecessary HTTP methods, sample apps deployed, XXE-enabled XML parsers.

Controls:
- Environment-specific config with secure defaults; `NODE_ENV=production`, `DEBUG=False`, framework prod settings.
- Header baseline (see browser-hardening.md).
- Disable XML external entities (`defusedxml` in Python; `FEATURE_SECURE_PROCESSING` and disallow DOCTYPE in Java).
- Infrastructure as code with policy checks (Checkov, tfsec/Trivy, kube-score).
- Remove unused routes, ports, features, and admin panels; protect `/metrics`, `/actuator`, `/debug`, `/graphql` introspection in prod.

## A03 Software Supply Chain Failures

Looks like: vulnerable or abandoned dependencies, typosquatted packages, compromised maintainers, malicious install scripts, unpinned CI actions, unsigned build artifacts, poisoned base images.

Controls:
- Lockfiles committed, reproducible installs (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --locked`, `pip install --require-hashes`).
- Automated updates (Renovate/Dependabot) with CI tests; vulnerability scanning (OSV-Scanner, npm audit, pip-audit, Trivy).
- Vet new packages: age, maintainers, weekly downloads, repository link, install scripts, permissions. Prefer fewer dependencies.
- `npm config set ignore-scripts true` for CI installs where possible; allowlist packages that need scripts.
- Pin GitHub Actions to full commit SHAs; least-privilege `permissions:`; OIDC instead of long-lived cloud keys.
- Generate SBOM (CycloneDX/SPDX), sign artifacts (Sigstore cosign), aim for SLSA Build L2+.
- Subresource Integrity on third-party scripts, or self-host them.

## A04 Cryptographic Failures

Looks like: HTTP for sensitive data, weak hashes (MD5/SHA-1) for passwords, ECB mode, static IVs, hardcoded keys, `Math.random()` tokens, disabled TLS verification.

Controls:
- TLS everywhere; HSTS; never set `rejectUnauthorized: false` / `verify=False` outside tests.
- Passwords: Argon2id. Data at rest: AES-256-GCM with a unique nonce per message, keys in KMS, envelope encryption.
- Tokens: `crypto.randomBytes(32)` / `secrets.token_urlsafe(32)`; store only a hash of long-lived tokens (API keys, reset tokens).
- Constant-time comparison for secrets (`crypto.timingSafeEqual`, `hmac.compare_digest`).
- Classify data; don't store what you don't need (minimization is the best crypto).
- Track post-quantum readiness: prefer libraries and TLS stacks that support hybrid key exchange (X25519MLKEM768).

## A05 Injection (SQL, NoSQL, OS command, LDAP, template, XSS, header)

```ts
// Vulnerable
await db.query(`SELECT * FROM users WHERE email = '${email}'`);
// Fixed
await db.query("SELECT * FROM users WHERE email = $1", [email]);
```
```py
# Vulnerable
subprocess.run(f"convert {filename} out.png", shell=True)
# Fixed
subprocess.run(["convert", "--", filename, "out.png"], check=True)
```
```ts
// NoSQL operator injection: reject objects where strings are expected
const Body = z.object({ email: z.string().email(), password: z.string().min(1).max(256) });
const { email, password } = Body.parse(req.body);
```
XSS:
- Framework escaping by default; avoid raw-HTML sinks; sanitize with DOMPurify when HTML is required; validate URLs (`javascript:` scheme) before putting them into `href`/`src`.
- Strict CSP with nonces and Trusted Types as a second layer.
- Server-side template injection: never render user input as a template string (Jinja `Template(user)`, `render_template_string`).
- Header/log injection: strip CR/LF from values placed in headers or logs.
- LLM prompt injection is covered in the full-stack skill's AI reference; treat model output as untrusted input to every sink above.

## A06 Insecure Design

Looks like: no rate limits on business flows, trust in client-side checks, missing abuse cases, single-step high-risk actions, predictable resource flows (coupon stacking, race conditions on balances).

Controls:
- Threat model at design time; write abuse cases next to user stories ("As an attacker I replay the refund request").
- Business-logic limits: per-user quotas, velocity checks, step-up auth for high-risk actions (payout changes, email change).
- Concurrency: database transactions with proper isolation, `SELECT … FOR UPDATE`, unique constraints, idempotency keys for payments and webhooks.
- Secure-by-default components (paved roads) so teams don't re-solve auth, uploads, and payments.

## A07 Authentication Failures

Looks like: credential stuffing, weak passwords allowed, no MFA, session fixation, tokens in URLs, long-lived sessions, broken password reset, user enumeration.

See `auth-sessions.md` for full patterns. Minimum: Argon2id, breached-password check, rate limiting, MFA/passkeys, session rotation, generic error messages, single-use expiring reset tokens.

## A08 Software or Data Integrity Failures

Looks like: insecure deserialization (`pickle.loads`, Java native serialization, `yaml.load`), unsigned updates, CI pipelines that run untrusted PR code with secrets, webhooks without signature verification, trusting client-side data (prices, roles) in cookies or local storage.

```ts
// Verify webhook signatures over the raw body with constant-time compare and a timestamp window
const sig = req.header("X-Signature") ?? "";
const expected = crypto.createHmac("sha256", WEBHOOK_SECRET).update(rawBody).digest("hex");
const ok = sig.length === expected.length && crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
if (!ok || Math.abs(Date.now() / 1000 - Number(req.header("X-Timestamp"))) > 300) return res.status(401).end();
```
Controls: JSON with schema validation instead of native serialization; `yaml.safe_load`; signed artifacts; `pull_request_target` workflows never check out untrusted code with secrets; prices and permissions recomputed server-side.

## A09 Security Logging and Alerting Failures

Controls:
- Log: authentication events, authorization failures, input validation failures, admin actions, payment events, configuration changes, rate-limit triggers.
- Format: structured JSON, UTC timestamps, request/trace ID, user ID, tenant ID, source IP, user agent, outcome.
- Never log: passwords, tokens, session IDs, full PANs, secrets, full request bodies with PII. Mask or hash.
- Ship logs off-host to tamper-resistant storage; retain per policy; alert on spikes in 401/403/429, new admin accounts, impossible travel, and disabled MFA.
- Have an incident response runbook and test it.

## A10 Mishandling of Exceptional Conditions

New in 2025: failing open, swallowed exceptions, inconsistent state after partial failure, resource exhaustion, unhandled timeouts.

```ts
// Vulnerable: fail-open
let allowed = true;
try { allowed = await policy.check(user, action); } catch { /* ignore */ }
// Fixed: fail-closed with logging
let allowed = false;
try { allowed = await policy.check(user, action); }
catch (err) { logger.error({ err, user: user.id, action }, "policy check failed"); }
if (!allowed) return res.status(403).end();
```
Controls:
- Default-deny on any error path in security decisions.
- Global error handler returns generic messages; uncaught exceptions crash and restart cleanly rather than continuing in a corrupt state.
- Timeouts on every network call; circuit breakers; bounded retries with jitter.
- Transactions for multi-step writes; compensating actions for distributed steps (sagas); idempotency.
- Limits: request body size, JSON depth, array length, regex complexity (avoid ReDoS; use RE2 or linear-time engines for user-supplied patterns), upload size, pagination caps, GraphQL depth/cost limits.

---

## Review checklist

For each changed file, mark every line Pass / Fail / N/A:

- [ ] A01 Every data access scoped to the authenticated principal and tenant; function-level checks present; outbound URL fetches validated
- [ ] A02 No debug/verbose config; headers present; CORS explicit; XML parsers hardened
- [ ] A03 New dependencies vetted and pinned; lockfile updated; no known-vulnerable versions
- [ ] A04 TLS verification on; strong algorithms; CSPRNG tokens; no hardcoded secrets
- [ ] A05 All queries parameterized; no shell strings; no raw-HTML sinks with user data; input schema-validated
- [ ] A06 Abuse cases considered; rate limits and idempotency on sensitive flows; race conditions handled
- [ ] A07 Auth uses vetted library; sessions rotated; MFA/passkeys path; reset flow safe
- [ ] A08 No unsafe deserialization; webhooks verified; CI does not expose secrets to untrusted code
- [ ] A09 Security events logged without secrets; alerts defined
- [ ] A10 Errors fail closed; timeouts and limits set; partial failures leave consistent state
