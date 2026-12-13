# Release gates

Run before every production release. A gate is passed when each item is checked or explicitly marked N/A with a reason and an owner. Copy the block into the PR or release ticket.

## Gate 1: Design (new features)
```
- [ ] Threat model updated for new boundaries/data (assets/threat-model-template.md)
- [ ] Data classification and retention set for new fields
- [ ] Authorization rules defined (who can do what to which objects)
- [ ] Abuse cases listed for new business flows
- [ ] ADR written for security-relevant decisions
- [ ] Privacy review: lawful basis, notice update, DPIA if high risk
```

## Gate 2: Code
```
- [ ] Every new endpoint/server action/resolver: authn + object-level authz + schema validation + explicit DTO
- [ ] Abuse tests: cross-user/tenant (BOLA), role (BFLA), mass assignment, invalid input, limits
- [ ] No raw SQL concatenation, shell strings, or raw-HTML sinks with user data
- [ ] Errors fail closed; timeouts and size limits on new I/O
- [ ] Security events logged without sensitive data
- [ ] No secrets in code, config, client bundle, or logs
- [ ] New dependencies vetted (exists, maintained, no install scripts surprise, license OK)
- [ ] UI: secure UX for auth/consent/errors; WCAG 2.2 AA (designing-ui-ux skill)
```

## Gate 3: Pipeline
```
- [ ] CI green: unit, integration, security tests
- [ ] SAST: no new High/Critical
- [ ] SCA: no Critical/High with available fix (or risk accepted with expiry)
- [ ] Secret scan clean
- [ ] IaC and container scans: no High/Critical misconfigurations
- [ ] SBOM generated; image signed; provenance attested
- [ ] DAST (ZAP baseline) on staging: no High
```

## Gate 4: Environment
```
- [ ] Production config: debug off, verbose errors off, introspection off, admin routes protected
- [ ] Security headers verified on staging URL (securing-web-apps/scripts/check_headers.py)
- [ ] TLS valid; HSTS on; cookies Secure/HttpOnly/SameSite
- [ ] Database migrations reviewed; RLS enabled on new tables; backups verified recent
- [ ] Secrets present in secret manager for target environment; least-privilege roles
- [ ] Rate limits and WAF rules active for new endpoints
- [ ] Monitoring dashboards and alerts cover the new feature
- [ ] Rollback plan and feature flag / kill switch ready
```

## Gate 5: AI features (if any)
```
- [ ] LLM and Agentic Top 10 2026 controls reviewed (ai-llm-features.md)
- [ ] Tools least-privilege; consequential actions require human approval
- [ ] Retrieval enforces per-user/tenant access
- [ ] Output handled as untrusted (encoding, schema validation)
- [ ] Token/cost budgets and kill switch configured
- [ ] Adversarial eval set passes
```

## Gate 6: Mobile (if any)
```
- [ ] securing-android-apps release checklist passed
```

## Gate 7: Compliance evidence
```
- [ ] OWASP compliance map / ASVS evidence CSV updated for changed areas
- [ ] Open findings tracked with severity SLA (Critical 7d, High 30d, Medium 90d, Low best effort)
- [ ] Privacy notice and app store disclosures updated if data use changed
- [ ] Release notes mention security fixes without exploit details
```

## Periodic (not per release)
- Quarterly: restore test, access review (humans and service accounts), dependency major upgrades, secret rotation check.
- Yearly: penetration test (or before major launches), incident tabletop, SAMM self-assessment, ASVS re-verification, policy review.
