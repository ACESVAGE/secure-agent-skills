# Worked example: OWASP ASVS 5.0 L2 multi-tenant invoicing app

A compact reference implementation showing how each layer meets OWASP requirements. Stack: TypeScript, Node 22+ LTS, Express 5, PostgreSQL 16+ with RLS, Redis sessions, Zod, Argon2id, React/Next.js or any SPA frontend served same-origin. Labels like `[V8 | A01 | API1]` map each control to ASVS 5.0 chapter, Top 10:2025, and API Top 10 2023.

Adapt the pattern to other stacks (Django, FastAPI, Rails, Laravel, Spring, Go) using `securing-web-apps/references/framework-notes.md`.

## Contents
- Layout
- 1. Configuration and secrets
- 2. App bootstrap: headers, limits, CSRF, errors
- 3. Authentication: signup, login, sessions
- 4. Authorization: central policy and tenant scoping
- 5. Database: roles and RLS
- 6. Feature route: invoices (validation, DTOs, idempotency)
- 7. File upload
- 8. Outbound webhooks and SSRF
- 9. Security logging
- 10. Tests (abuse cases)
- 11. Frontend rules
- 12. Evidence rows produced

## Layout

```
app/
  src/
    config.ts           # env parsing, fail fast        [V13]
    server.ts           # headers, limits, CSRF, errors  [V3 V4 V16]
    db.ts               # pool, per-request tenant ctx   [V8 V14]
    auth/               # password, session, routes      [V6 V7]
    authz/policy.ts     # can(user, action, resource)    [V8]
    invoices/routes.ts  # feature with DTOs              [V1 V2 V8]
    uploads/routes.ts   # file handling                  [V5]
    net/safeFetch.ts    # SSRF guard                     [V1 A01 API7]
    log.ts              # security events                [V16]
  db/migrations/001_init.sql   # roles + RLS (see assets/schema-rls.sql)
  tests/security/*.test.ts     # abuse-case tests         [WSTG]
  Dockerfile                   # assets/Dockerfile.hardened
  .github/workflows/ci.yml     # assets/github-actions-secure-ci.yml
```

## 1. Configuration and secrets  [V13 | A02 | API8]

```ts
// src/config.ts — parse and validate env once; crash on missing/invalid config (fail closed)
import { z } from "zod";
const Env = z.object({
  NODE_ENV: z.enum(["development", "test", "production"]),
  DATABASE_URL: z.string().url(),          // app_user role, sslmode=verify-full in prod
  REDIS_URL: z.string().url(),
  SESSION_SECRET: z.string().min(32),      // from secret manager
  APP_ORIGIN: z.string().url(),            // used for CSRF/Origin checks and links (never Host header)
  WEBHOOK_SIGNING_KEY: z.string().min(32),
});
export const config = Env.parse(process.env);
export const isProd = config.NODE_ENV === "production";
```

## 2. App bootstrap  [V3 V4 V16 | A02 A10 | API4 API8]

```ts
// src/server.ts
import express from "express";
import helmet from "helmet";
import crypto from "node:crypto";
import { rateLimit } from "express-rate-limit";
import { config, isProd } from "./config";
import { log } from "./log";

export const app = express();
app.disable("x-powered-by");
app.set("trust proxy", 1);                                   // exact proxy count  [V13]
app.use(express.json({ limit: "64kb", strict: true }));      // body cap            [V4 API4]
app.use(helmet({                                             // header baseline     [V3]
  contentSecurityPolicy: { directives: {
    defaultSrc: ["'self'"], scriptSrc: ["'self'"], objectSrc: ["'none'"],
    baseUri: ["'none'"], frameAncestors: ["'none'"], formAction: ["'self'"],
  }},
  strictTransportSecurity: { maxAge: 63072000, includeSubDomains: true, preload: true },
}));
app.use((req, res, next) => { res.locals.reqId = crypto.randomUUID(); next(); });
app.use(rateLimit({ windowMs: 60_000, limit: 300 }));        // global per-IP limit  [V2 API4]

// CSRF via Fetch Metadata + Origin for cookie-authenticated state changes  [V3 | A01]
app.use((req, res, next) => {
  if (["GET", "HEAD", "OPTIONS"].includes(req.method)) return next();
  const site = req.get("Sec-Fetch-Site");
  const origin = req.get("Origin");
  if (site && !["same-origin", "none"].includes(site)) return res.status(403).end();
  if (!site && origin !== config.APP_ORIGIN) return res.status(403).end();
  next();
});

// ...mount routers: auth, invoices, uploads...

app.use((_req, res) => res.status(404).json({ error: "Not found" }));
// Generic, fail-closed error handler                        [V16 | A10]
app.use((err: unknown, req: express.Request, res: express.Response, _n: express.NextFunction) => {
  const status = err instanceof HttpError ? err.status : 500;
  log.error({ reqId: res.locals.reqId, path: req.path, err: isProd ? String(err) : err }, "request failed");
  res.status(status).json({ error: status === 500 ? "Something went wrong" : (err as HttpError).publicMessage, requestId: res.locals.reqId });
});
export class HttpError extends Error { constructor(public status: number, public publicMessage: string) { super(publicMessage); } }
```

## 3. Authentication  [V6 V7 | A07 | API2]

```ts
// src/auth/password.ts
import { hash, verify } from "@node-rs/argon2";
const OPTS = { memoryCost: 19456, timeCost: 2, parallelism: 1 }; // Argon2id OWASP minimum  [V6 V11]
export const hashPassword = (pw: string) => hash(pw, OPTS);
export const verifyPassword = (h: string, pw: string) => verify(h, pw);
const DUMMY = await hash("dummy-password-for-timing", OPTS);
export const dummyVerify = (pw: string) => verify(DUMMY, pw);    // equalize timing for unknown users

// src/auth/routes.ts
import { Router } from "express";
import session from "express-session";
import { RedisStore } from "connect-redis";
import { z } from "zod";
import { rateLimit } from "express-rate-limit";

export const auth = Router();
auth.use(session({                                              // [V7]
  name: "__Host-sid",
  secret: config.SESSION_SECRET,
  store: new RedisStore({ client: redis }),
  resave: false, saveUninitialized: false, rolling: true,
  cookie: { httpOnly: true, secure: true, sameSite: "lax", path: "/", maxAge: 30 * 60_000 }, // idle 30 min
}));

const Credentials = z.object({
  email: z.string().email().max(254).transform((e) => e.toLowerCase()),
  password: z.string().min(15).max(128), // 15 when password is the only factor (NIST 800-63B-4); 8 with MFA  [V6]
}).strict();

const loginLimiter = rateLimit({ windowMs: 15 * 60_000, limit: 10, keyGenerator: (r) => `${r.ip}:${r.body?.email ?? ""}` });

auth.post("/signup", loginLimiter, async (req, res) => {
  const { email, password } = Credentials.parse(req.body);
  if (await isBreachedPassword(password)) throw new HttpError(400, "Choose a different password"); // HIBP k-anonymity
  const user = await createUserAndTenant(email, await hashPassword(password));     // email verification follows
  log.security("auth.signup", { userId: user.id });
  res.status(202).json({ message: "Check your email to verify your account" });    // same response if email exists [V6]
});

auth.post("/login", loginLimiter, async (req, res) => {
  const { email, password } = Credentials.extend({ password: z.string().min(1).max(128) }).parse(req.body);
  const user = await findUserByEmail(email); // calls app.auth_lookup($1): RLS-safe pre-tenant lookup (assets/schema-rls.sql)
  const ok = user ? await verifyPassword(user.passwordHash, password) : (await dummyVerify(password), false);
  if (!ok || !user || !user.emailVerified) {
    log.security("auth.login.failure", { email: hashForLog(email), ip: req.ip });
    throw new HttpError(401, "Email or password is incorrect");                     // no enumeration [V6]
  }
  await new Promise<void>((r, j) => req.session.regenerate((e) => (e ? j(e) : r()))); // fixation defense [V7]
  req.session.userId = user.id;
  req.session.tenantId = user.tenantId;                                             // tenant bound server-side [V8]
  req.session.authAt = Date.now();                                                  // for step-up checks
  req.session.mfaRequired = user.mfaEnabled;
  log.security("auth.login.success", { userId: user.id, ip: req.ip });
  res.json({ mfaRequired: user.mfaEnabled });
});

auth.post("/logout", (req, res) => {
  const userId = req.session.userId;
  req.session.destroy(() => {                                                        // server-side invalidation [V7]
    res.clearCookie("__Host-sid", { path: "/", secure: true, httpOnly: true, sameSite: "lax" });
    res.set("Clear-Site-Data", '"cache", "storage"');
    log.security("auth.logout", { userId });
    res.status(204).end();
  });
});

export function requireUser(req, _res, next) {
  if (!req.session?.userId || req.session.mfaRequired && !req.session.mfaDone) return next(new HttpError(401, "Sign in required"));
  next();
}
export function requireRecentAuth(maxAgeMs = 10 * 60_000) {                        // step-up [V6]
  return (req, _res, next) => Date.now() - (req.session.authAt ?? 0) < maxAgeMs ? next() : next(new HttpError(401, "Re-authenticate"));
}
```

Passkeys (WebAuthn via SimpleWebAuthn) and TOTP MFA plug into the same session flow; see `securing-web-apps/references/auth-sessions.md`.

## 4. Authorization  [V8 | A01 | API1 API3 API5]

```ts
// src/authz/policy.ts — one place for every rule; deny by default
type Role = "owner" | "admin" | "member" | "viewer";
type Action = "invoice:read" | "invoice:create" | "invoice:update" | "invoice:delete" | "member:invite";
const ROLE_ACTIONS: Record<Role, ReadonlySet<Action>> = {
  owner: new Set(["invoice:read", "invoice:create", "invoice:update", "invoice:delete", "member:invite"]),
  admin: new Set(["invoice:read", "invoice:create", "invoice:update", "invoice:delete", "member:invite"]),
  member: new Set(["invoice:read", "invoice:create", "invoice:update"]),
  viewer: new Set(["invoice:read"]),
};
export function can(user: { id: string; tenantId: string; role: Role }, action: Action, resource?: { tenantId: string; createdBy?: string; status?: string }) {
  if (!ROLE_ACTIONS[user.role]?.has(action)) return false;                 // function level  [API5]
  if (resource && resource.tenantId !== user.tenantId) return false;       // object level    [API1]
  if (action === "invoice:update" && user.role === "member" && resource?.createdBy !== user.id) return false;
  if (action === "invoice:update" && resource?.status === "paid") return false; // business rule [API6]
  return true;
}
export function authorize(action: Action) {
  return (req, _res, next) => (can(req.user, action) ? next() : next(new HttpError(403, "Forbidden")));
}
```

```ts
// src/db.ts — every request runs in a transaction with the tenant set for RLS  [V8 V14]
export async function withTenant<T>(tenantId: string, userId: string, fn: (tx: PoolClient) => Promise<T>) {
  const tx = await pool.connect();
  try {
    await tx.query("BEGIN");
    await tx.query("SELECT set_config('app.tenant_id', $1, true), set_config('app.user_id', $2, true)", [tenantId, userId]);
    const out = await fn(tx);
    await tx.query("COMMIT");
    return out;
  } catch (e) { await tx.query("ROLLBACK"); throw e; }                     // consistent state [A10]
  finally { tx.release(); }
}
```

## 5. Database roles and RLS  [V8 V13 V14 | A01 A02]

See `assets/schema-rls.sql` for the full migration. Key points:
- `migrator` role owns tables and runs migrations; `app_user` has only `SELECT/INSERT/UPDATE/DELETE` on app tables, no `BYPASSRLS`, no DDL.
- `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` on every tenant table.
- Policies: `tenant_id = current_setting('app.tenant_id')::uuid`.
- Even if a handler forgets the `tenant_id` filter, RLS returns nothing from other tenants (defense in depth, not a replacement for handler checks).

## 6. Feature route: invoices  [V1 V2 V8 V14 | A01 A04 A05 A06 | API1 API3 API4 API6]

```ts
// src/invoices/routes.ts
const InvoiceCreate = z.object({
  customerName: z.string().trim().min(1).max(200),
  currency: z.enum(["KES", "USD", "EUR"]),
  lines: z.array(z.object({
    description: z.string().trim().min(1).max(500),
    quantity: z.number().int().positive().max(10_000),
    unitPriceMinor: z.number().int().nonnegative().max(1_000_000_000), // money as integer minor units
  })).min(1).max(100),
}).strict();                                                            // rejects unknown fields (mass assignment) [API3]

const Page = z.object({ limit: z.coerce.number().int().min(1).max(100).default(20), cursor: z.string().uuid().optional() });

type InvoiceRow = { id: string; tenant_id: string; created_by: string; customer_name: string; currency: string; total_minor: number; status: string; internal_notes: string | null; created_at: Date };
const toDto = (r: InvoiceRow) => ({                                     // explicit output: no internal_notes, no tenant_id [API3 V14]
  id: r.id, customerName: r.customer_name, currency: r.currency, totalMinor: r.total_minor, status: r.status, createdAt: r.created_at,
});

export const invoices = Router();
invoices.use(requireUser, loadUser);

invoices.get("/", authorize("invoice:read"), async (req, res) => {
  const { limit, cursor } = Page.parse(req.query);                      // pagination cap [API4]
  const rows = await withTenant(req.user.tenantId, req.user.id, (tx) => tx.query<InvoiceRow>(
    `SELECT * FROM invoices WHERE tenant_id = $1 AND ($2::uuid IS NULL OR id < $2) ORDER BY id DESC LIMIT $3`,
    [req.user.tenantId, cursor ?? null, limit]));                        // parameterized + scoped [V1 V8]
  res.set("Cache-Control", "no-store").json({ items: rows.rows.map(toDto) });
});

invoices.get("/:id", authorize("invoice:read"), async (req, res) => {
  const id = z.string().uuid().parse(req.params.id);
  const { rows } = await withTenant(req.user.tenantId, req.user.id, (tx) =>
    tx.query<InvoiceRow>("SELECT * FROM invoices WHERE id = $1 AND tenant_id = $2", [id, req.user.tenantId]));
  if (!rows[0] || !can(req.user, "invoice:read", { tenantId: rows[0].tenant_id })) throw new HttpError(404, "Not found"); // [API1]
  res.set("Cache-Control", "no-store").json(toDto(rows[0]));
});

invoices.post("/", authorize("invoice:create"), async (req, res) => {
  const key = z.string().uuid().parse(req.get("Idempotency-Key"));      // safe retries [A06]
  const body = InvoiceCreate.parse(req.body);
  const total = body.lines.reduce((s, l) => s + l.quantity * l.unitPriceMinor, 0); // computed server-side, never trusted from client [A08]
  const row = await withTenant(req.user.tenantId, req.user.id, async (tx) => {
    const existing = await tx.query("SELECT invoice_id FROM idempotency_keys WHERE key = $1 AND tenant_id = $2", [key, req.user.tenantId]);
    if (existing.rows[0]) return (await tx.query<InvoiceRow>("SELECT * FROM invoices WHERE id = $1", [existing.rows[0].invoice_id])).rows[0];
    const inv = (await tx.query<InvoiceRow>(
      `INSERT INTO invoices (tenant_id, created_by, customer_name, currency, total_minor, status)
       VALUES ($1, $2, $3, $4, $5, 'draft') RETURNING *`,
      [req.user.tenantId, req.user.id, body.customerName, body.currency, total])).rows[0];
    await tx.query("INSERT INTO idempotency_keys (key, tenant_id, invoice_id) VALUES ($1, $2, $3)", [key, req.user.tenantId, inv.id]);
    return inv;
  });
  log.security("invoice.create", { userId: req.user.id, tenantId: req.user.tenantId, invoiceId: row.id });
  res.status(201).json(toDto(row));
});

invoices.delete("/:id", authorize("invoice:delete"), requireRecentAuth(), async (req, res) => { /* same scoped pattern + audit log */ });
```

## 7. File upload  [V5 | A01 A05]

```ts
import multer from "multer";
import { fileTypeFromBuffer } from "file-type";
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 5 * 1024 * 1024, files: 1 } });
const ALLOWED = new Map([["application/pdf", "pdf"], ["image/png", "png"], ["image/jpeg", "jpg"]]);

uploadsRouter.post("/invoices/:id/attachment", requireUser, loadUser, authorize("invoice:update"), upload.single("file"), async (req, res) => {
  const type = await fileTypeFromBuffer(req.file!.buffer);               // magic bytes, not the filename or client MIME
  if (!type || !ALLOWED.has(type.mime)) throw new HttpError(400, "Unsupported file type");
  const objectKey = `${req.user.tenantId}/${crypto.randomUUID()}.${ALLOWED.get(type.mime)}`; // random name, tenant prefix
  await s3.putObject({ Bucket: PRIVATE_BUCKET, Key: objectKey, Body: req.file!.buffer, ContentType: type.mime,
    ContentDisposition: "attachment", ServerSideEncryption: "aws:kms" });
  // queue malware scan; images re-encoded to strip metadata; downloads via short-lived signed URLs after authz
  res.status(201).json({ ok: true });
});
```

## 8. Outbound webhooks and SSRF  [V1 V15 | A01 A08 | API7 API10]

- Customer-provided webhook URLs pass `safeFetch` (https only, DNS-resolved IP must be public unicast, no redirects, 5 s timeout, 1 MB response cap). Pattern in `securing-web-apps/references/owasp-top10-2025.md` A01.
- Outgoing webhooks are signed: `X-Signature: HMAC-SHA256(timestamp + "." + body)` with `X-Timestamp`, so receivers can verify integrity and freshness.
- Incoming third-party data (payment callbacks such as M-Pesa Daraja STK results, card processor webhooks) is verified (signature or callback secret plus source checks), schema-validated, and reconciled with a server-to-server status query before marking anything paid [API10].

## 9. Security logging  [V16 | A09]

```ts
// src/log.ts — pino with redaction
import pino from "pino";
export const log = Object.assign(pino({
  redact: { paths: ["req.headers.cookie", "req.headers.authorization", "*.password", "*.token", "*.secret", "*.mpesaPhone"], censor: "[REDACTED]" },
  base: { service: "invoices-api" },
  timestamp: pino.stdTimeFunctions.isoTime,
}), {
  security(event: string, data: Record<string, unknown>) { this.info({ type: "security", event, ...data }); },
});
```
Events: `auth.*`, `authz.denied`, `invoice.*`, `member.role_changed`, `apikey.created`, `export.requested`, `ratelimit.hit`. Shipped to a central store (Loki, CloudWatch, Datadog, Sentry for errors) with alerts on spikes of `auth.login.failure`, `authz.denied`, and 5xx.

## 10. Tests (abuse cases)  [WSTG-ATHZ, WSTG-ATHN, WSTG-SESS, WSTG-INPV, WSTG-BUSL]

```ts
// tests/security/authz.test.ts (Vitest + supertest; two tenants seeded)
it("blocks cross-tenant read (BOLA)", async () => {
  const res = await asUser(tenantB.member).get(`/api/invoices/${tenantA.invoice.id}`);
  expect(res.status).toBe(404);
});
it("blocks viewer from creating invoices (BFLA)", async () => {
  const res = await asUser(tenantA.viewer).post("/api/invoices").set("Idempotency-Key", uuid()).send(validInvoice);
  expect(res.status).toBe(403);
});
it("rejects mass assignment of tenant_id/status", async () => {
  const res = await asUser(tenantA.member).post("/api/invoices").set("Idempotency-Key", uuid())
    .send({ ...validInvoice, tenantId: tenantB.id, status: "paid" });
  expect(res.status).toBe(400);
});
it("ignores client-supplied totals", async () => { /* server recomputes total_minor */ });
it("RLS hides other tenants even without WHERE tenant_id", async () => {
  const rows = await withTenant(tenantB.id, tenantB.member.id, (tx) => tx.query("SELECT id FROM invoices"));
  expect(rows.rows.map((r) => r.id)).not.toContain(tenantA.invoice.id);
});
it("same error for unknown email and wrong password", async () => { /* status + body equal */ });
it("rotates session id on login", async () => { /* cookie before != after */ });
it("rejects cross-site POST (CSRF)", async () => {
  const res = await asUser(tenantA.owner).post("/api/invoices").set("Sec-Fetch-Site", "cross-site").send(validInvoice);
  expect(res.status).toBe(403);
});
it("caps pagination", async () => { expect((await asUser(tenantA.member).get("/api/invoices?limit=100000")).status).toBe(400); });
it("rejects SQL metacharacters harmlessly", async () => { /* id="1' OR '1'='1" → 400 by uuid schema */ });
it("rejects spoofed file type", async () => { /* .png name with HTML content → 400 */ });
```
CI also runs ZAP baseline against the staging deploy (WSTG-CONF, WSTG-CLNT).

## 11. Frontend rules  [V3 V14 | A02 A05]

- Same-origin SPA/Next.js app; session cookie only (no tokens in localStorage).
- All requests `credentials: "same-origin"`; state changes via POST/PUT/PATCH/DELETE.
- Render user text with framework escaping only; no raw-HTML sinks.
- Show generic errors with the `requestId`; never render server error details.
- Hide actions the user cannot perform (UX), knowing the API enforces it.
- Forms: `autocomplete` attributes, password managers allowed, passkey conditional UI.

## 12. Evidence rows produced

| ASVS 5.0 chapter | Evidence in this example |
|---|---|
| V1 | Parameterized queries in all routes; safeFetch; no raw HTML |
| V2 | Zod `.strict()` schemas, business rules in `can()`, idempotency keys, rate limits |
| V3 | helmet CSP/HSTS, `__Host-` cookie, Fetch Metadata CSRF |
| V4 | Body limits, method semantics, JSON-only API |
| V5 | Magic-byte check, size cap, random names, private bucket, attachment disposition |
| V6 | Argon2id, length rules, breached check, no enumeration, rate limits, step-up |
| V7 | Redis sessions, regenerate on login, idle timeout, destroy on logout |
| V8 | Central policy, object checks, tenant scoping, RLS, BOLA/BFLA tests |
| V11 | Argon2id, KMS encryption, CSPRNG IDs |
| V12 | HSTS, TLS to DB (`sslmode=verify-full`) and Redis (`rediss://`) |
| V13 | Env schema, secrets from manager, least-privilege DB roles, hardened image |
| V14 | DTOs, `no-store`, minimal data, retention jobs |
| V15 | Threat model, ADRs, SBOM, pinned deps, transactions |
| V16 | pino redaction, security events, generic errors with request IDs |
| V17 | N/A (no WebRTC) |
