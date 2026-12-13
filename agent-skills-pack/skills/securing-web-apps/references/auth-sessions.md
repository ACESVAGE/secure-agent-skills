# Authentication, sessions, and identity

Baselines: NIST SP 800-63B-4, OWASP ASVS 5.0 (V6 Authentication, V7 Session Management, V9 Self-contained Tokens, V10 OAuth and OIDC), OWASP Authentication, Password Storage, Session Management, and JWT cheat sheets.

## Contents
- Decision: build vs buy
- Passwords
- Passkeys (WebAuthn)
- MFA
- Sessions and cookies
- JWT and access tokens
- OAuth 2.x / OIDC
- Password reset and account recovery
- Brute force, enumeration, and bots
- Step-up and sensitive actions
- Tests

## Decision: build vs buy

Prefer a maintained provider or framework module (Auth.js/NextAuth, Better Auth, Lucia-style patterns, Django auth + allauth, Devise, Laravel Fortify/Sanctum, Spring Security, Keycloak, Auth0, Clerk, Cognito, Firebase Auth, Supabase Auth). Custom auth only when requirements demand it, and then follow every section below.

## Passwords

- Minimum length 8 when MFA is present, 15 when password is the only factor (NIST 800-63B-4); allow at least 64 chars; allow all Unicode and spaces; no composition rules; no periodic forced rotation.
- Check against a breached-password list (Have I Been Pwned k-anonymity range API or offline list).
- Hash with Argon2id: memory 19 MiB (m=19456), iterations 2, parallelism 1 is the OWASP minimum; raise memory if latency budget allows. Fallbacks: scrypt (N=2^17, r=8, p=1) or bcrypt cost ≥10 with 72-byte input limit handled (pre-hash with HMAC-SHA-256 if needed).
- Optional pepper stored in a secret manager, applied as HMAC before hashing.
- Rehash on login when parameters change.
- Allow paste and password managers (`autocomplete="current-password"` / `"new-password"`).

```ts
import { hash, verify } from "@node-rs/argon2";
const h = await hash(pw, { memoryCost: 19456, timeCost: 2, parallelism: 1 }); // argon2id default
const ok = await verify(h, pw);
```
```py
from argon2 import PasswordHasher
ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
h = ph.hash(pw); ph.verify(h, pw)
if ph.check_needs_rehash(h): h = ph.hash(pw)
```

## Passkeys (WebAuthn)

- Phishing-resistant; offer as primary sign-in and as MFA. Use a maintained library (SimpleWebAuthn, py_webauthn, webauthn4j, go-webauthn).
- Generate a fresh random challenge per ceremony server-side, store it in the session, expire in ~5 minutes, single use.
- Verify origin and RP ID exactly; require user verification (`userVerification: "required"`) for passwordless.
- Store credential ID, public key, sign count, transports, backup flags; allow multiple passkeys per account; let users name and revoke them.
- Support conditional UI (`autocomplete="username webauthn"`) for autofill sign-in.
- Keep an account-recovery path that is not weaker than the passkey (second passkey, recovery codes, verified identity).

## MFA

Strength order: passkeys/FIDO2 security keys > TOTP authenticator apps > push with number matching > SMS/voice OTP (restricted: SIM-swap risk; in Kenya, SIM swap fraud is common, so avoid SMS as the only second factor for financial actions).
- TOTP: RFC 6238, 30s step, accept ±1 step, prevent code reuse within window, store secret encrypted.
- Recovery codes: 10 single-use, ≥ 10 chars random, stored hashed, shown once.
- Rate-limit OTP verification (e.g., 5 attempts then lock the challenge).

## Sessions and cookies

```
Set-Cookie: __Host-session=<opaque 256-bit random>; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=28800
```
- Opaque random IDs stored server-side (Redis/DB) are simplest to revoke. Store only a hash of the ID if the store could leak.
- `__Host-` prefix: requires Secure, Path=/, no Domain → prevents subdomain overrides.
- Regenerate ID on login, logout, privilege change, and MFA completion (prevents fixation).
- Idle timeout (15–30 min for high-risk apps, longer for low risk) plus absolute timeout (8–24 h, or up to 30 days with "remember me" and re-auth for sensitive actions).
- Logout destroys the server session and clears the cookie; offer "sign out of all devices"; list active sessions.
- Never put session IDs or tokens in URLs, logs, or analytics.
- Bind lightly: alert on drastic IP/ASN/User-Agent changes instead of hard-binding (mobile IPs change).

## JWT and access tokens

Use JWTs for short-lived service-to-service or API access tokens; prefer server sessions for browser apps.
- Pin the algorithm on verify (`algorithms: ["EdDSA"]` or `["RS256"]`/`["ES256"]`); reject `none`; never let the token header choose the key (`jku`, `x5u`, `kid` path injection).
- Validate `iss`, `aud`, `exp`, `nbf`, `iat`; small clock skew (≤60s).
- Access token lifetime 5–15 min; refresh tokens rotated on every use with reuse detection (revoke the family on reuse).
- Don't store tokens in `localStorage` (XSS-readable). In browsers use HttpOnly cookies or a backend-for-frontend (BFF) that holds tokens server-side.
- JWT payloads are readable: no secrets or PII beyond IDs.
- HS256 secrets ≥ 256 random bits and never shared with clients; prefer asymmetric keys with JWKS rotation.
- Revocation: keep a deny-list by `jti` for high-risk cases, or keep tokens short.

## OAuth 2.x / OIDC

Follow OAuth 2.0 Security BCP (RFC 9700) and OAuth 2.1 direction:
- Authorization Code + PKCE (S256) for every client, including confidential ones. No implicit flow, no password grant.
- Exact redirect URI matching; `state` for CSRF; `nonce` for ID tokens; validate ID token signature, `iss`, `aud`, `exp`, `nonce`.
- Store tokens server-side (BFF pattern) for SPAs.
- Request minimal scopes; show the user what is granted.
- Sender-constrained tokens (DPoP or mTLS) for high-value APIs.
- Account linking by verified email only when the IdP asserts `email_verified=true`, and prefer explicit linking while signed in.
- Social login: still apply your own authorization; an IdP identity is not a role.

## Password reset and account recovery

- Same response whether or not the account exists ("If an account exists, we sent a link").
- Token: ≥128-bit random, stored hashed, single use, expires in 15–60 min, invalidated when the password changes or a new token is issued.
- Link points to a fixed, configured host (never build it from the `Host` header — host header injection).
- After reset: invalidate all sessions and refresh tokens; notify the user by email; require MFA if enrolled.
- Email/phone change: confirm on both old and new channel; step-up auth first; delay high-risk changes for payouts.

## Brute force, enumeration, and bots

- Rate limits per account and per IP/subnet on login, signup, reset, OTP, and invite endpoints (e.g., 5/min/account, 100/hour/IP), with exponential backoff.
- Soft lockout (temporary, with CAPTCHA/challenge) rather than permanent lockout (which enables denial of service).
- Uniform responses and timing for "user not found" vs "wrong password" (run a dummy hash).
- Credential stuffing signals: many accounts per IP, high failure ratio, headless UAs; use bot protection (Turnstile, reCAPTCHA Enterprise, hCaptcha) on risky flows.
- Signup: verify email before granting meaningful access; block disposable domains if abuse warrants.

## Step-up and sensitive actions

Re-authenticate (password/passkey/MFA within the last 5–15 min) before: changing email, password, MFA, payout details (M-Pesa number, bank account), deleting the account, exporting data, creating API keys, or granting admin roles. Send notifications for each.

## Tests

- Login with wrong password and unknown user returns identical status, body, and similar timing.
- Session ID changes after login; old ID is rejected.
- Logout invalidates the session server-side (replaying the old cookie fails).
- JWT with `alg: none`, wrong `aud`, expired `exp`, or tampered payload is rejected.
- Reset token works once, expires, and is invalid after password change.
- 6th rapid login attempt is throttled.
- Refresh-token reuse revokes the token family.
