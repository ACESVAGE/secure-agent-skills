# Browser hardening: headers, CSP, CORS, CSRF, cookies

## Contents
- Header baseline
- Content Security Policy (nonce-based)
- Trusted Types
- CORS
- CSRF
- Cookies
- Cross-origin isolation
- Third-party scripts and SRI
- Clickjacking
- Service workers, postMessage, and storage
- Verify

## Header baseline

| Header | Value | Purpose |
|---|---|---|
| Strict-Transport-Security | `max-age=63072000; includeSubDomains; preload` | Force HTTPS (submit to hstspreload.org once all subdomains are HTTPS) |
| Content-Security-Policy | see below | XSS and injection containment |
| X-Content-Type-Options | `nosniff` | Block MIME sniffing |
| Referrer-Policy | `strict-origin-when-cross-origin` (or `no-referrer`) | Limit URL leakage |
| Permissions-Policy | `camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()` | Disable unused powerful features |
| Cross-Origin-Opener-Policy | `same-origin` (or `same-origin-allow-popups` for OAuth popups) | Isolate the browsing context |
| Cross-Origin-Resource-Policy | `same-origin` (APIs/static assets not meant for embedding) | Stop cross-site reads |
| X-Frame-Options | `DENY` (legacy; CSP `frame-ancestors` is the modern control) | Clickjacking |
| Cache-Control | `no-store` on authenticated and sensitive responses | Prevent shared/disk caching |

Remove: `X-Powered-By`, `Server` version strings. Do not send `X-XSS-Protection: 1` (deprecated; set `0` or omit).

## Content Security Policy (nonce-based)

Strict policy (works with modern frameworks):
```
Content-Security-Policy:
  default-src 'self';
  script-src 'nonce-{RANDOM}' 'strict-dynamic' https: 'unsafe-inline';
  style-src 'self' 'nonce-{RANDOM}';
  img-src 'self' data: blob: https://images.example-cdn.com;
  font-src 'self';
  connect-src 'self' https://api.example.com;
  frame-ancestors 'none';
  base-uri 'none';
  form-action 'self';
  object-src 'none';
  upgrade-insecure-requests;
  report-to csp-endpoint
```
- `{RANDOM}`: ≥128-bit, base64, new per response; add `nonce` attribute to every script tag the server renders.
- `'strict-dynamic'` lets nonced scripts load their dependencies; `https:` and `'unsafe-inline'` are ignored by modern browsers when a nonce is present and only serve as fallbacks for very old ones.
- For static sites without per-request rendering, use hashes (`'sha256-…'`) instead of nonces.
- Roll out with `Content-Security-Policy-Report-Only` and a `Reporting-Endpoints` header, fix violations, then enforce.
- Avoid `'unsafe-eval'`; if a library needs it, find an alternative or isolate it.

## Trusted Types

Locks DOM XSS sinks (`innerHTML`, `eval`, script `src`) to typed values:
```
Content-Security-Policy: require-trusted-types-for 'script'; trusted-types default dompurify
```
```js
const policy = trustedTypes.createPolicy("dompurify", {
  createHTML: (s) => DOMPurify.sanitize(s, { RETURN_TRUSTED_TYPE: false }),
});
el.innerHTML = policy.createHTML(userHtml);
```
Start in report-only mode. Supported in Chromium browsers; Firefox and Safari support is landing, so keep it as defense in depth.

## CORS

- Same-origin is the default and safest. Add CORS only for named cross-origin clients.
- Allowlist exact origins: `if (ALLOWED.has(origin)) res.setHeader("Access-Control-Allow-Origin", origin); res.setHeader("Vary", "Origin")`.
- Never: reflect any `Origin` with `Access-Control-Allow-Credentials: true`; allow `null` origin; use regexes like `/example\.com$/` (matches `evilexample.com`).
- Limit methods and headers; set `Access-Control-Max-Age` modestly (e.g., 600).
- CORS does not protect against CSRF and is not authorization.

## CSRF

Needed whenever the browser sends credentials automatically (cookies, HTTP auth, client certs).
1. `SameSite=Lax` or `Strict` session cookies (baseline, not sufficient alone: same-site subdomains and top-level GETs bypass it).
2. Plus one of:
   - Synchronizer token (per session) or signed double-submit token in a header/hidden field, validated server-side.
   - Fetch Metadata check: reject state-changing requests where `Sec-Fetch-Site` is `cross-site` (allow `same-origin`, `same-site` if trusted, `none`).
   - Strict `Origin` header check against an allowlist for non-GET requests.
3. GET, HEAD, OPTIONS never change state.
4. Login and logout forms need CSRF protection too.

Frameworks: Django `CsrfViewMiddleware`, Rails `protect_from_forgery`, Laravel `VerifyCsrfToken`, Spring Security CSRF, Next.js Server Actions compare `Origin` to `Host` (configure `serverActions.allowedOrigins` behind proxies). Express: use a maintained token library (csrf-csrf) or Fetch Metadata middleware; `csurf` is deprecated.

## Cookies

| Attribute | Use |
|---|---|
| `Secure` | Always |
| `HttpOnly` | Always for session/auth cookies |
| `SameSite=Lax` | Default; `Strict` for admin apps; `None; Secure` only for intended cross-site embeds |
| `__Host-` prefix | Session cookies (requires Secure, Path=/, no Domain) |
| `Domain` | Omit unless subdomains truly need it |
| `Max-Age` | Explicit; short for sessions |
| `Partitioned` | Third-party embeds (CHIPS) |

## Cross-origin isolation

For apps needing `SharedArrayBuffer` or high-resolution timers, or for strong Spectre mitigation:
```
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Embedder-Policy: require-corp   (or credentialless)
```
All embedded resources then need CORS or CORP headers.

## Third-party scripts and SRI

- Every third-party script can read the page and its data. Minimize; prefer self-hosting.
- Pinned CDN files: `<script src="…" integrity="sha384-…" crossorigin="anonymous">`.
- Load analytics/tag managers in a sandboxed iframe or server-side when possible; restrict with CSP `connect-src`.
- Payment pages: PCI DSS 4.0.1 requirements 6.4.3 and 11.6.1 require an inventory, authorization, and integrity monitoring of scripts on payment pages.

## Clickjacking

`Content-Security-Policy: frame-ancestors 'none'` (or a list of allowed embedders). Sensitive confirm buttons can also require a fresh user gesture.

## Service workers, postMessage, and storage

- `postMessage`: always pass an exact `targetOrigin`; on receive, check `event.origin` against an allowlist and validate `event.data` with a schema.
- Service workers: serve only from your origin, scope narrowly, never cache authenticated API responses without a per-user key and logout purge.
- `localStorage`/`sessionStorage`/IndexedDB: no tokens or secrets; clear on logout.
- `target="_blank"` links: modern browsers imply `rel="noopener"`; add `noreferrer` where referrer leakage matters.
- Logout: send `Clear-Site-Data: "cache", "cookies", "storage"`.

## Verify

- `python3 scripts/check_headers.py https://your.site`
- Mozilla HTTP Observatory, securityheaders.com, Google CSP Evaluator.
- Browser DevTools → Issues tab for CSP/COOP/cookie warnings.
