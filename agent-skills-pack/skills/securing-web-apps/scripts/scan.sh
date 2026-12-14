#!/usr/bin/env bash
# Run in a trusted checkout. Scanners may use network services.
# 0 all passed, 1 scanner reported a problem, 2 incomplete or execution error.
set -u
cd -- "${1:-.}" || exit 2
passed=0
issues=0
errors=0
run() {
  local tool="$1" status
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "MISSING required scanner: $tool" >&2
    ((errors+=1))
    return
  fi
  echo "== $tool =="
  "$@"
  status=$?
  case "$tool:$status" in
    *:0) ((passed+=1)) ;;
    gitleaks:10|trivy:10|semgrep:1|osv-scanner:1|npm:1|pnpm:1|pip-audit:1|govulncheck:3|bundle-audit:1)
      echo "$tool reported a problem ($status). Review output for findings or tool errors." >&2
      ((issues+=1)) ;;
    *) echo "$tool failed ($status)" >&2; ((errors+=1)) ;;
  esac
}

run gitleaks detect --no-banner --redact --exit-code 10 -s .
run semgrep scan --config p/owasp-top-ten --config p/secrets --error --strict --quiet .
run osv-scanner scan -r .
run trivy fs --scanners vuln,misconfig,secret --severity HIGH,CRITICAL --exit-code 10 --quiet .
if [[ -f package-lock.json ]]; then run npm audit --audit-level=high --omit=dev; fi
if [[ -f pnpm-lock.yaml ]]; then run pnpm audit --audit-level high --prod; fi
if [[ -f requirements.txt ]]; then
  run pip-audit -r requirements.txt
elif [[ -f pyproject.toml ]]; then
  run pip-audit .
fi
if [[ -f go.mod ]]; then run govulncheck ./...; fi
if [[ -f Gemfile.lock ]]; then run bundle-audit check --update; fi

echo "Passed=$passed Problems=$issues Incomplete=$errors"
if ((errors)); then exit 2; fi
if ((issues)); then exit 1; fi
if ((!passed)); then exit 2; fi
exit 0
