# CI/CD and software supply chain

Maps to OWASP Top 10:2025 A03 and A08, ASVS V15/V13, SLSA (https://slsa.dev), OpenSSF Scorecard.

## Contents
- Source control
- Dependencies
- GitHub Actions hardening
- Scanning stages
- Build integrity: SBOM, signing, provenance
- Containers
- Deployment
- AI coding agents in the pipeline

## Source control
- Branch protection / rulesets on `main`: PR required, ≥1 review (2 for security-sensitive paths via CODEOWNERS), status checks required, no force pushes, linear history, signed commits encouraged.
- MFA required for all org members; least-privilege repo roles; remove inactive collaborators.
- Secret scanning and push protection on; Dependabot alerts on; private vulnerability reporting enabled; `SECURITY.md` with contact.

## Dependencies
- Lockfiles committed; reproducible installs (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --locked`, `poetry install --sync`, `go mod verify`, Gradle dependency locking).
- Renovate or Dependabot with grouped updates, automerge only for patch updates with passing tests, minimum release age (e.g. 3 days) to dodge freshly compromised versions.
- Vet new dependencies: maintenance, maintainers, downloads, install scripts, license, OpenSSF Scorecard; watch for typosquats and slopsquatting (package names hallucinated by AI tools — verify every AI-suggested package exists and is the intended one).
- Disable install scripts by default (`npm config set ignore-scripts true`, pnpm `onlyBuiltDependencies` allowlist).
- Private registries: scope names to prevent dependency confusion (`@yourorg/*`, registry config per scope).

## GitHub Actions hardening
- Pin third-party actions to full commit SHAs with a version comment; Renovate keeps them updated.
- Top-level `permissions: {}` (or `contents: read`) and grant per job only what is needed.
- OIDC federation to cloud (`id-token: write`) instead of long-lived cloud keys.
- `pull_request_target` and `workflow_run`: never check out and run PR code with secrets.
- Never interpolate untrusted input (`${{ github.event.issue.title }}`, branch names, PR bodies) directly into `run:`; pass via `env:` and quote.
- `persist-credentials: false` on checkout.
- Environments with required reviewers for production deploys; secrets scoped to environments.
- Self-hosted runners: ephemeral, never for public repos.
- Lint workflows with `zizmor` and `actionlint`; consider `step-security/harden-runner` for egress monitoring.

## Scanning stages
| Stage | Tooling (examples) | Gate |
|---|---|---|
| Pre-commit | gitleaks, formatters, linters | Block secrets |
| PR | Semgrep/CodeQL (SAST), OSV-Scanner/npm audit/pip-audit (SCA), Trivy/Checkov (IaC), license check, unit + security tests | Block on High/Critical new findings |
| Build | Trivy/Grype image scan, SBOM (Syft/CycloneDX), cosign sign, SLSA provenance | Block Critical with fix available |
| Staging | OWASP ZAP baseline/API scan, Nuclei, smoke tests | Block High |
| Production | Runtime monitoring, WAF, continuous SCA on deployed SBOMs | Alert and patch per SLA |

Triage: each finding is fixed, marked false positive with a reason, or risk-accepted with an owner and expiry.

## Build integrity: SBOM, signing, provenance
- SBOM per release (CycloneDX or SPDX), stored with the artifact and scanned continuously.
- Sign images and artifacts with Sigstore cosign keyless (OIDC identity) and verify signatures at deploy time (admission controller such as Kyverno or Sigstore policy-controller).
- SLSA Build L2+: hosted build platform generating signed provenance (`actions/attest-build-provenance`); L3 with isolated, non-falsifiable builds via reusable workflows.
- Reproducible builds where feasible.

## Containers
See `assets/Dockerfile.hardened`:
- Multi-stage; minimal or distroless runtime base pinned by digest; non-root user; read-only root filesystem; no shell or package manager in runtime image where possible.
- No secrets in layers or build args (use BuildKit `--secret`).
- `HEALTHCHECK`; drop all Linux capabilities; `no-new-privileges`; resource limits at runtime.
- Rebuild weekly to pick up base image patches.

## Deployment
- Infrastructure and config as code, reviewed in PRs; drift detection.
- Progressive delivery: canary or blue-green with automated rollback on error-rate or latency regressions.
- Database migrations as a separate gated step.
- Feature flags for risky features; kill switches for AI and payment features.
- Production access is just-in-time and logged; break-glass accounts monitored.

## AI coding agents in the pipeline
- Agents (Claude Code, Codex, Antigravity, Grok Build, Copilot) run with least privilege: no production credentials, scoped tokens, sandboxed execution, network egress limits.
- Agent-authored PRs get the same review and checks as human PRs; require human approval to merge.
- Audit third-party skills, MCP servers, and plugins before installing: read every script, check network calls and file access, pin versions. Research found about a quarter of public agent skills contain vulnerabilities, and skills that bundle scripts are notably riskier (https://arxiv.org/abs/2601.10338).
- Keep `AGENTS.md`/`CLAUDE.md` free of secrets; they are read into model context.
