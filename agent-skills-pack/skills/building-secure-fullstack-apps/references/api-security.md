# API security (OWASP API Security Top 10 2023)

Source: https://owasp.org/API-Security/editions/2023/en/0x11-t10/ . The 2023 edition is the current release.

## Contents
- API1–API10 with controls
- REST conventions
- GraphQL
- gRPC and WebSockets
- Webhooks
- API keys and service-to-service auth
- API inventory and versioning

## API1 Broken Object Level Authorization (BOLA)
Every endpoint that takes an object ID checks the caller may access that object. Scope queries by tenant/owner; use a central policy; write cross-user tests for every route. Random IDs help, but do not replace checks.

## API2 Broken Authentication
Vetted auth; short-lived tokens; rate-limit credential and token endpoints; no API keys in URLs; validate JWTs strictly (alg pinned, iss, aud, exp); rotate and revoke credentials.

## API3 Broken Object Property Level Authorization (BOPLA)
Combines excessive data exposure and mass assignment. Use explicit input schemas (`.strict()`, `extra="forbid"`, strong params) and explicit output DTOs. Field-level rules for sensitive properties (role, status, price, tenant, verified flags) are enforced server-side.

## API4 Unrestricted Resource Consumption
Limits on body size, page size, array lengths, file sizes, query complexity, request rate (per user, per IP, per API key), execution time, and paid third-party usage (SMS, email, LLM tokens, maps). Return `429` with `Retry-After`.

## API5 Broken Function Level Authorization (BFLA)
Admin and privileged functions sit behind role checks enforced in middleware and handlers; separate admin APIs from user APIs; deny by default; test every privileged route as a normal user.

## API6 Unrestricted Access to Sensitive Business Flows
Identify flows that hurt the business if automated (signup bonuses, ticket purchase, OTP sending, referral, checkout, comment posting). Protect with per-account velocity limits, device fingerprinting or bot challenges, step-up auth, and delayed fulfilment for risky actions.

## API7 Server-Side Request Forgery
Allowlist destinations; resolve DNS and block private/link-local/metadata ranges; disable redirects or re-validate; separate egress network for URL fetchers; IMDSv2.

## API8 Security Misconfiguration
TLS everywhere; CORS allowlists; security headers on API responses (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, CSP `default-src 'none'; frame-ancestors 'none'` for JSON APIs); consistent error format without stack traces; unused methods disabled.

## API9 Improper Inventory Management
Maintain an OpenAPI/GraphQL schema as the source of truth; inventory all hosts, versions, and environments; retire old versions on a schedule; staging and preview environments require auth and use non-production data; document data flows to third parties.

## API10 Unsafe Consumption of APIs
Treat third-party API responses as untrusted: TLS validation, timeouts, schema validation, size limits, no blind redirect following, circuit breakers. Verify webhook signatures. Re-query the provider for authoritative status before granting value (payments).

## REST conventions
- Correct verbs: GET/HEAD safe; POST/PUT/PATCH/DELETE for changes; state changes never via GET.
- `Content-Type: application/json` required on JSON bodies (reject others with 415).
- Consistent error body: `{ "error": { "code": "...", "message": "...", "requestId": "..." } }` (RFC 9457 Problem Details is a good standard).
- 404 rather than 403 when existence itself is sensitive.
- Idempotency keys on POSTs that create value (payments, orders).
- Cursor pagination with max page size.
- Contract tests generated from OpenAPI; validate requests against the schema at the edge (gateway or middleware).

## GraphQL
- Disable introspection and field suggestions in production (or restrict to authenticated developers).
- Depth limit (e.g. 8), complexity/cost limit, max aliases, batching limits, timeouts.
- Persisted queries (allowlist) for first-party clients.
- Authorization in resolvers or a shared data layer per object and field; DataLoader caches must be per request.
- Error masking in production.

## gRPC and WebSockets
- gRPC: TLS/mTLS; per-method authz interceptors; message size limits; deadlines; disable reflection in prod.
- WebSockets: authenticate on handshake (cookie + Origin check, or short-lived ticket); authorize each message type and channel subscription; rate-limit messages; cap message size; heartbeat and idle timeouts.

## Webhooks
- Incoming: verify HMAC/asymmetric signature over the raw body, constant-time compare, timestamp tolerance (≤5 min), replay cache by event ID, respond quickly and process async, idempotent handlers.
- Outgoing: sign payloads, send only to validated URLs (SSRF rules), retry with backoff, allow customers to rotate secrets, never include secrets in payloads.

## API keys and service-to-service auth
- API keys: high-entropy, prefixed for secret scanning (e.g. `sk_live_...`), shown once, stored hashed (SHA-256 is fine for high-entropy keys), scoped, expiring, revocable, last-used tracked.
- Service-to-service: workload identity (cloud IAM, SPIFFE/SPIRE), mTLS, or OAuth client credentials with short-lived tokens; never shared static passwords.

## API inventory and versioning
- Keep `openapi.yaml` in the repo; CI fails if routes and spec diverge.
- Version via URL or header; publish deprecation dates; monitor traffic to old versions; remove them.
- Tag endpoints with data classification and auth requirements for review.
