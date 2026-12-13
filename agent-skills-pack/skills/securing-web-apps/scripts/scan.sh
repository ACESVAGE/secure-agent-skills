#!/usr/bin/env bash
# Run whichever security scanners are installed. Read-only; never modifies the repo.
# Usage: scripts/scan.sh [path]   (default: current directory)
# Exit code: 1 if any scanner reports findings, else 0. Missing tools are skipped with install hints.
set -u
TARGET="${1:-.}"
cd "$TARGET" || { echo "Path not found: $TARGET"; exit 2; }
FAIL=0
have() { command -v "$1" >/dev/null 2>&1; }
run() { echo; echo "== $1 =="; shift; "$@" || FAIL=1; }
skip() { echo; echo "== $1 == skipped (install: $2)"; }

if have gitleaks; then run "gitleaks (secrets)" gitleaks detect --no-banner --redact -s .;
else skip "gitleaks (secrets)" "https://github.com/gitleaks/gitleaks"; fi

if have semgrep; then run "semgrep (SAST)" semgrep scan --config p/owasp-top-ten --config p/secrets --error --quiet .;
else skip "semgrep (SAST)" "pipx install semgrep"; fi

if have osv-scanner; then run "osv-scanner (dependencies)" osv-scanner scan -r .;
else skip "osv-scanner (dependencies)" "https://google.github.io/osv-scanner/"; fi

if [ -f package-lock.json ] && have npm; then run "npm audit" npm audit --audit-level=high --omit=dev; fi
if [ -f pnpm-lock.yaml ] && have pnpm; then run "pnpm audit" pnpm audit --audit-level high --prod; fi
if { [ -f requirements.txt ] || [ -f pyproject.toml ]; } && have pip-audit; then run "pip-audit" pip-audit; fi
if [ -f go.mod ] && have govulncheck; then run "govulncheck" govulncheck ./...; fi
if [ -f Gemfile.lock ] && have bundle-audit; then run "bundler-audit" bundle-audit check --update; fi

if have trivy; then run "trivy (fs: vulns, misconfig, secrets)" trivy fs --scanners vuln,misconfig,secret --severity HIGH,CRITICAL --exit-code 1 --quiet .;
else skip "trivy (fs)" "https://trivy.dev"; fi

echo
if [ "$FAIL" -eq 0 ]; then echo "Result: no findings from installed scanners"; else echo "Result: findings reported above; triage each one"; fi
exit "$FAIL"
