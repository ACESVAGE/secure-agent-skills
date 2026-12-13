# Threat model: <system or feature>

- Owner: <name> · Date: <YYYY-MM-DD> · Version: <n> · ASVS level: <L1|L2|L3>
- Scope: <components in scope>; Out of scope: <...>

## 1. What are we building?
Short description, users and roles, and a data flow diagram (Mermaid is fine):

```mermaid
flowchart LR
  U[User browser] -- HTTPS --> CDN[CDN/WAF] --> API[API]
  API -- TLS --> DB[(Postgres)]
  API -- TLS --> R[(Redis)]
  API -- HTTPS --> P[Payment provider]
  P -- signed webhook --> API
```

Trust boundaries: <list each arrow that crosses a boundary>

## 2. Assets and data classification
| Asset | Class (Public/Internal/Confidential/Restricted) | Where stored | Retention |
|---|---|---|---|

## 3. What can go wrong? (STRIDE per boundary)
| # | Boundary | STRIDE | Threat | Likelihood (1-3) | Impact (1-3) | Risk |
|---|---|---|---|---|---|---|
| T1 | Browser → API | E | User B reads user A's invoice by changing ID (BOLA) | 3 | 3 | 9 |
| T2 | Provider → API | S/T | Forged payment webhook marks invoice paid | 2 | 3 | 6 |

Abuse cases for business flows:
- As an attacker, I <action> to <gain>.

AI features (if any): injection sources, tools, data reachable, external effects (LLM/Agentic Top 10 2026).

## 4. What are we doing about it?
| Threat | Control | OWASP mapping (ASVS / Top 10 / API) | Evidence (code/test/config) | Owner | Status |
|---|---|---|---|---|---|
| T1 | Tenant-scoped queries + RLS + BOLA test | V8 / A01 / API1 | tests/security/authz.test.ts | api | Done |

## 5. Did we do a good job?
- Residual risks accepted (with owner and review date):
- Tests that validate controls:
- Next review trigger: <new boundary, new data class, new third party, major release>
