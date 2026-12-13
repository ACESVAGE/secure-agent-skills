# Data protection and secrets

## Contents
- Data classification
- Database hardening
- Row-level security for multi-tenancy
- Encryption
- Backups and recovery
- Migrations
- Caches, queues, and object storage
- Secrets management
- Retention and deletion

## Data classification

| Class | Examples | Required controls |
|---|---|---|
| Public | Marketing pages, public profiles | Integrity only |
| Internal | Non-sensitive business data | Authn, basic authz |
| Confidential | Names, emails, phone numbers, invoices, messages | Authz per object, TLS, encryption at rest, access logging |
| Restricted | Passwords, tokens, national ID / KRA PIN, payment data, health data, children's data, precise location | All of the above + field-level encryption or tokenization, strict access, masking in UI and logs, shortest retention |

Card data: do not store PAN/CVV; use a PCI DSS-compliant processor's hosted fields or redirect so your scope stays SAQ A.

## Database hardening
- Separate roles: `migrator` (DDL), `app_user` (DML only, no superuser, no `BYPASSRLS`), `readonly_analytics` (views with masked columns).
- Network: private subnet, no public IP, security group allows only app tier; TLS required (`sslmode=verify-full`).
- Connection limits and statement timeouts (`statement_timeout`, `idle_in_transaction_session_timeout`).
- Audit logging for DDL and privileged access (pgAudit or managed equivalent).
- Patch minor versions regularly; managed services (RDS, Cloud SQL, Neon, Supabase) with automated patching.

## Row-level security for multi-tenancy
Pattern in `assets/schema-rls.sql`:
- Every tenant-owned table has `tenant_id uuid NOT NULL` with an index.
- `ENABLE` and `FORCE ROW LEVEL SECURITY`; policies compare to `current_setting('app.tenant_id', true)::uuid`.
- The app sets `app.tenant_id` per transaction with `set_config(..., true)` (transaction-local, safe with pooling) from the server session.
- Connection poolers in transaction mode (PgBouncer) are compatible with transaction-local settings; session-level `SET` is not.
- Tests verify isolation with RLS active and handler filters removed.
- Supabase: same idea with `auth.uid()` / JWT claims; never use the service role key in clients.
Alternatives: schema-per-tenant or database-per-tenant for strong isolation or data residency needs.

## Encryption
- In transit: TLS 1.2+ everywhere including internal hops (DB, cache, queues, service-to-service).
- At rest: provider-managed disk/storage encryption (baseline) with customer-managed KMS keys for Confidential/Restricted data.
- Field-level: envelope encryption (KMS data keys, AES-256-GCM) for Restricted fields; store key ID with ciphertext for rotation; deterministic encryption or HMAC blind indexes only where equality search is needed.
- Hashing for lookup of secrets (API keys, reset tokens): SHA-256 of high-entropy values; Argon2id for passwords.
- Key rotation schedule documented; crypto inventory maintained (ASVS V11) for post-quantum migration planning.

## Backups and recovery
- Automated daily backups plus point-in-time recovery; encrypted; stored in a separate account/project with immutable retention (object lock) to survive ransomware or account compromise.
- Restore tested at least quarterly; RPO/RTO documented.
- Backups follow retention and deletion rules (document how deletions propagate).

## Migrations
- Reviewed like code; run by CI with the `migrator` role; forward-only with tested rollback plan.
- Expand/contract for zero-downtime changes; never drop columns in the same release that stops writing them.
- New tables in multi-tenant schemas must include `tenant_id`, RLS, and policies (add a CI check that queries `pg_class.relrowsecurity`).

## Caches, queues, and object storage
- Redis/Valkey: AUTH/ACL users, TLS, private network, no `FLUSHALL`/`CONFIG` for app user, keys namespaced by tenant, TTLs on sessions.
- Queues: messages authenticated and schema-validated by consumers; poison-message handling; no secrets in payloads.
- Object storage: block public access at account level; private buckets; short-lived signed URLs after authz; object keys prefixed by tenant; versioning and lifecycle rules; server-side encryption.

## Secrets management
- Source of truth: a secret manager (AWS Secrets Manager/SSM, GCP Secret Manager, Azure Key Vault, HashiCorp Vault/OpenBao, Doppler, Infisical, 1Password Secrets Automation) or platform-encrypted env vars (Vercel, Fly, Render, Railway).
- Never in: git, Docker images or build args, client bundles, logs, error messages, URLs, CI logs, AI prompts.
- `.env` files: local dev only, git-ignored, with `.env.example` containing placeholders.
- Scanning: gitleaks pre-commit hook and CI; GitHub secret scanning + push protection on.
- Rotation: documented per secret, automated where supported; immediate rotation when exposed (history rewrite is not enough — the secret is burned).
- Scope: separate secrets per environment; least privilege per service; prefer short-lived credentials (OIDC federation, IAM roles, Vault dynamic secrets) over static keys.

## Retention and deletion
- Each data class has a retention period and a deletion job.
- User deletion: remove or anonymize personal data across DB, object storage, search indexes, vector stores, caches, analytics, and third-party processors; backups expire naturally per policy.
- Logs: retain security logs per policy (e.g. 90 days hot, 1 year cold), with personal data minimized.
