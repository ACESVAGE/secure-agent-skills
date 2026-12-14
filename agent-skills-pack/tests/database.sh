#!/usr/bin/env bash
# Disposable PostgreSQL cluster. Single-user mode needs no server or socket.
set -euo pipefail
cd "$(dirname "$0")/.."
bin=$(pg_config --bindir)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
"$bin/initdb" -D "$tmp/db" --no-locale >/dev/null
{
  sed -E "s/:'(migrator|app)_password'/NULL/g" skills/building-secure-fullstack-apps/assets/schema-rls.sql
  echo
  cat tests/tenant.sql
  echo
  echo "SELECT 'tenant_tests_complete';"
  echo
} | LC_ALL=C "$bin/postgres" --single -j -D "$tmp/db" postgres >"$tmp/log" 2>&1
if grep -E 'ERROR:|FATAL:|PANIC:' "$tmp/log" || ! grep -q tenant_tests_complete "$tmp/log"; then
  cat "$tmp/log" >&2
  exit 1
fi
echo "Tenant tests passed."
