# Cloud and infrastructure hardening

## Contents
- Accounts and identity
- Network
- Compute: containers, Kubernetes, serverless, VMs
- Edge: CDN, WAF, DDoS
- IaC guardrails
- Platform-as-a-service notes
- Monitoring and incident response

## Accounts and identity
- Separate accounts/projects per environment (dev, staging, prod) and a separate one for logs and backups.
- Root/owner accounts: hardware-key MFA, no access keys, used only for break-glass.
- Humans use SSO with MFA and short-lived role sessions; no long-lived personal access keys.
- Workloads use attached roles / workload identity (IRSA, GKE Workload Identity, Azure Managed Identity); permissions scoped to specific resources and actions; review with IAM Access Analyzer or equivalents.
- Org-level guardrails: deny disabling logging, deny public buckets, restrict regions (data residency), require encryption.

## Network
- Private subnets for DB, cache, internal services; only load balancer/CDN public.
- Security groups / firewall rules: least privilege, no `0.0.0.0/0` to admin ports; SSH replaced by SSM Session Manager / IAP / Tailscale with audit.
- Egress control for workloads that fetch URLs (SSRF): NAT with allowlist or proxy.
- Instance metadata: IMDSv2 required with hop limit 1 (AWS); block metadata from containers that don't need it.
- Internal TLS/mTLS (service mesh or app-level).
- DNS: DNSSEC where supported; CAA records; monitor for dangling CNAMEs (subdomain takeover).

## Compute

Containers / Kubernetes:
- Pod Security Standards `restricted`; `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, drop ALL capabilities, seccomp `RuntimeDefault`.
- NetworkPolicies default-deny; namespaces per app/environment.
- RBAC least privilege; no cluster-admin for workloads; disable automounting service account tokens where unused.
- Secrets via external secrets operator / CSI driver from the secret manager; etcd encryption at rest.
- Admission policies (Kyverno/Gatekeeper) to enforce the above and verify image signatures.
- Keep the control plane and nodes patched (managed node groups, auto-upgrades).

Serverless:
- One function, one role, minimal permissions; timeouts and concurrency limits; validate event input; secrets from the secret manager, cached in memory.
- Function URLs and API Gateway routes require auth unless intentionally public.

VMs:
- Hardened images (CIS benchmarks), automatic security updates, no password SSH, host firewall, EDR/agent for logs.

## Edge: CDN, WAF, DDoS
- CDN/WAF in front of origins (Cloudflare, CloudFront + AWS WAF, Cloud Armor, Azure Front Door); origin accepts traffic only from the CDN (authenticated origin pulls or IP allowlist).
- WAF managed rules (OWASP CRS) in detection first, then block; custom rate-limit rules on login, OTP, search, and expensive endpoints.
- TLS 1.2+ with modern ciphers; HSTS; automatic certificate renewal.
- Bot management on business-sensitive flows (API6).

## IaC guardrails
- Terraform/OpenTofu/Pulumi in git; remote state encrypted with locking; state contains secrets → restrict access.
- Scan with Checkov, Trivy config, or tfsec in CI; policy as code (OPA/Conftest, Sentinel) for org rules.
- Plan output reviewed in PRs; apply only from CI with OIDC.
- Tag resources with owner, environment, data classification.

## Platform-as-a-service notes
- Vercel/Netlify/Cloudflare Pages: protect preview deployments (auth), separate env vars per environment, never expose server env to client prefixes, configure headers in platform config.
- Supabase/Firebase: RLS/Security Rules are the perimeter; App Check; restrict API keys; review advisors.
- Render/Fly/Railway: private networking for DB, secrets in platform store, health checks, autoscaling limits to cap cost.
- Kenya/Africa hosting: consider latency (Johannesburg, Cape Town, Lagos regions; edge CDNs with Nairobi PoPs) and data-transfer conditions under the Kenya Data Protection Act for cross-border transfers.

## Monitoring and incident response
- Centralized logs (cloud audit logs, app security events, WAF, DB audit) in a separate account with retention and restricted deletion.
- Threat detection: GuardDuty / Security Command Center / Defender for Cloud; alerts routed to on-call.
- Budget alerts and anomaly detection (cost spikes often signal abuse or compromised keys).
- Incident runbook: detect → triage severity → contain (revoke keys, block IPs, disable features) → eradicate → recover → notify (users, ODPC within 72 hours for personal data breaches, regulators, partners) → postmortem with action items.
- Practice with a tabletop exercise at least yearly.
