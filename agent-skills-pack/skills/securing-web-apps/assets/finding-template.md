# Security review: <project / PR>

- Reviewer: <agent or person> · Date: <YYYY-MM-DD> · Commit: <sha>
- Scope: <files, routes, services>
- Standard: OWASP Top 10:2025, ASVS 5.0 Level <1|2|3>

## Summary
| Severity | Count |
|---|---|
| Critical | 0 |
| High | 0 |
| Medium | 0 |
| Low | 0 |
| Info | 0 |

## Findings

### [HIGH] <Title>
- Location: `path/file.ts:42` (`functionName` / `POST /api/route`)
- Category: A01:2025 Broken Access Control · CWE-639 · ASVS V8.2.2
- Impact: <one sentence on what an attacker gains>
- Evidence:
  ```
  <minimal snippet or request/response>
  ```
- Fix:
  ```
  <patch>
  ```
- Test: <test name and what it asserts>
- Status: Open | Fixed in <sha> | Accepted risk (owner, expiry)

## Not verified
<anything out of scope or that needs runtime testing>
