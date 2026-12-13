---
name: building-secure-fullstack-apps
description: Plans, builds, and reviews full-stack applications (frontend, API, database, infrastructure, CI/CD, AI features) to verifiable OWASP compliance — ASVS 5.0 levels, Top 10:2025, API Security Top 10, Proactive Controls, WSTG tests, SAMM, LLM and Agentic Top 10 2026 — with threat modeling, multi-tenant authorization, row-level security, secrets management, supply-chain security (SLSA, SBOM, signing), container and cloud hardening, privacy (GDPR, Kenya Data Protection Act), and release gates. Use when starting a new app or major feature, designing architecture or APIs, setting up CI/CD or infrastructure, adding LLM or agent features, preparing for an audit or launch, or when the user asks for OWASP-compliant, production-ready, or secure-by-design work.
license: MIT
metadata:
  author: brooklyn-bruce
  version: "1.0.0"
  standards: "OWASP ASVS 5.0.0, OWASP Top 10:2025, OWASP API Security Top 10 2023, OWASP Proactive Controls 2024, OWASP WSTG, OWASP SAMM, OWASP Top 10 for LLM Applications 2026, OWASP Top 10 for Agentic Applications 2026"
---

# Building secure full-stack apps

Compliance means evidence: every OWASP requirement in scope maps to code, a test, or a documented decision. Security is designed in at step 1, not reviewed in at the end.

## Pick the ASVS level first

| Level | Use for | Examples |
|---|---|---|
| L1 | Low-risk apps, MVPs (minimum for anything public) | Portfolio, internal tools with no sensitive data |
| L2 | Default for real products: personal data, accounts, payments via a provider | SaaS, e-commerce, school or SACCO portals, most apps |
| L3 | High-value or high-assurance | Banking, health records, critical infrastructure, large-scale payments |

State the chosen level in the README and the threat model. When unsure, choose L2.

## Workflow

```
Secure full-stack progress (ASVS level: __)
- [ ] 1. Architecture sketched; trust boundaries and data flows drawn
- [ ] 2. Threat model written (assets/threat-model-template.md)
- [ ] 3. Data classified; retention and privacy basis decided
- [ ] 4. Identity and authorization model designed (roles, tenants, object rules)
- [ ] 5. API designed against OWASP API Top 10
- [ ] 6. Data layer secured (RLS, encryption, backups, migrations)
- [ ] 7. Secrets and configuration handled outside code
- [ ] 8. Infrastructure least-privilege, hardened containers, network isolation
- [ ] 9. CI/CD supply chain secured (assets/github-actions-secure-ci.yml)
- [ ] 10. Logging, monitoring, incident response ready
- [ ] 11. AI/LLM features checked against LLM and Agentic Top 10 (if any)
- [ ] 12. OWASP compliance map filled (references/owasp-compliance-map.md)
- [ ] 13. Release gates passed (references/release-gates.md)
```

1. **Architecture.** List components (client, BFF/API, workers, DB, cache, object storage, third parties, LLM providers) and every boundary between them. Record decisions as ADRs (`assets/adr-template.md`). Done when a reader can see where data enters, rests, and leaves.
2. **Threat model.** STRIDE per boundary plus abuse cases for core business flows. Rank by likelihood × impact. Each top risk gets a control and an owner.
3. **Data classification.** Public / Internal / Confidential / Restricted (credentials, payment, health, national ID, children's data). Collect the minimum, set retention, define the lawful basis (`references/privacy-compliance.md`).
4. **Identity and authorization.** Use a vetted auth provider or framework. Choose RBAC (roles), ABAC (attributes), or ReBAC (relationships, e.g. OpenFGA/SpiceDB) and centralize policy in one module. Tenant ID comes from the session, never the request. Every query is scoped.
5. **API.** Follow `references/api-security.md`: object- and property-level authz, schema validation, explicit response DTOs, rate limits, pagination caps, idempotency keys, webhook signatures, inventory of all endpoints and versions.
6. **Data.** Postgres RLS as defense in depth for multi-tenant tables; least-privilege DB roles (app role cannot `DROP` or bypass RLS); TLS to the DB; encryption at rest; field-level encryption for Restricted data; tested backups with point-in-time recovery; reversible, reviewed migrations. See `references/data-and-secrets.md`.
7. **Secrets.** Secret manager (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault, Vault, Doppler, Infisical) or platform env vars; never committed; rotated; scoped per environment; scanned with gitleaks in pre-commit and CI.
8. **Infrastructure.** IaC (Terraform/OpenTofu, Pulumi) with policy scanning; private networks for DB/cache; WAF/CDN in front; hardened non-root containers (`assets/Dockerfile.hardened`); workload identity instead of static keys. See `references/cloud-infra.md`.
9. **CI/CD.** SHA-pinned actions, least-privilege tokens, OIDC to cloud, branch protection with required reviews and checks, SAST/SCA/secret/IaC/container scanning, SBOM, signed artifacts and provenance (SLSA L2+). See `references/cicd-supply-chain.md`.
10. **Operate.** Structured security logs, alerts, error budgets, on-call runbook, incident response plan with breach-notification timelines (72 h to the Kenya ODPC and under GDPR).
11. **AI features.** Treat model input and output as untrusted; least-privilege tools; human approval for consequential actions; per-user data isolation in retrieval; cost limits. See `references/ai-llm-features.md`.
12. **Compliance map.** For each ASVS chapter in scope, record where it is met (file, test, config) or why it is N/A. This is the audit artifact.
13. **Gates.** Run `references/release-gates.md` before every production release.

## Non-negotiables

- Server-side, deny-by-default authorization on every request, at object and property level, with tests where user B tries user A's data.
- Parameterized queries; schema-validated input; context-encoded output.
- Vetted auth; Argon2id passwords; passkeys/MFA available; secure session cookies; short-lived tokens.
- HTTPS everywhere with HSTS; strict CSP; secure headers.
- No secrets in code, client bundles, logs, or images.
- Fail closed on errors; timeouts and resource limits everywhere.
- Dependencies pinned, scanned, and updated; CI actions pinned to SHAs.
- Security events logged without sensitive data; alerts defined.
- Backups encrypted, tested by restore.
- Consequential actions (payments, deletes, deploys, sending messages) require explicit user intent, and for AI agents, human approval.

## Related skills

- `securing-web-apps` — line-level web code rules, auth/session details, headers, framework notes.
- `securing-android-apps` — mobile client rules (MASVS) when the stack includes Android.
- `designing-ui-ux` — screens and flows, including secure UX for auth, consent, and errors.

## References

- `references/owasp-compliance-map.md` — read at steps 2 and 12: ASVS 5.0 chapters, Proactive Controls, Top 10 and API Top 10 cross-map, WSTG test IDs, SAMM practices, and the evidence table format.
- `references/example-app.md` — read when scaffolding a new app: a worked OWASP ASVS L2 reference implementation (TypeScript/Node + Postgres) with each control labeled.
- `references/api-security.md` — read when designing or reviewing REST, GraphQL, gRPC, or webhooks.
- `references/data-and-secrets.md` — read when touching schemas, RLS, encryption, backups, or secrets.
- `references/cicd-supply-chain.md` — read when editing pipelines, Dockerfiles, dependency files, or release automation.
- `references/cloud-infra.md` — read when writing IaC, Kubernetes, serverless, or network config.
- `references/ai-llm-features.md` — read when adding LLM calls, RAG, tool use, or agents.
- `references/privacy-compliance.md` — read when collecting personal data, adding analytics, or handling payments (M-Pesa, cards).
- `references/release-gates.md` — read before every production release.

## Assets

- `assets/threat-model-template.md`, `assets/adr-template.md`
- `assets/github-actions-secure-ci.yml` — hardened CI with scanning, SBOM, signing, provenance
- `assets/Dockerfile.hardened` — multi-stage, non-root, minimal image
- `assets/schema-rls.sql` — multi-tenant Postgres schema with RLS and least-privilege roles
- `assets/asvs-l2-evidence.csv` — fillable compliance evidence table

## Output format

When designing: architecture summary, threat model top risks, ASVS level, decisions (ADRs), then code. When reviewing: findings in the `securing-web-apps` format, then the compliance map delta (requirements newly met, still open).
