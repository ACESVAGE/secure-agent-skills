-- Multi-tenant Postgres schema with least-privilege roles and Row Level Security.
-- OWASP: ASVS V8 (authorization), V13 (configuration), V14 (data protection); Top 10 A01.
-- Run as an admin once to create roles, then as `migrator` for objects.

-- Roles ---------------------------------------------------------------
CREATE ROLE migrator LOGIN BYPASSRLS PASSWORD :'migrator_password';  -- owns objects, runs migrations; never used by the app at runtime
CREATE ROLE app_user LOGIN PASSWORD :'app_password' NOBYPASSRLS NOSUPERUSER NOCREATEDB NOCREATEROLE;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA trusted_extensions;
REVOKE ALL ON SCHEMA trusted_extensions FROM PUBLIC;
GRANT USAGE ON SCHEMA trusted_extensions TO migrator, app_user;
CREATE EXTENSION IF NOT EXISTS citext WITH SCHEMA trusted_extensions;
-- Stop if an existing extension lives elsewhere. Review its placement before migrating.
DO $$ BEGIN
  IF to_regtype('trusted_extensions.citext') IS NULL THEN
    RAISE EXCEPTION 'citext must be installed in trusted_extensions';
  END IF;
END $$;
CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- gen_random_uuid() on PG < 13
CREATE SCHEMA app AUTHORIZATION migrator;
GRANT USAGE ON SCHEMA app TO app_user;
ALTER ROLE app_user SET search_path = app, trusted_extensions;
ALTER ROLE app_user SET statement_timeout = '5s';
ALTER ROLE app_user SET idle_in_transaction_session_timeout = '10s';

SET ROLE migrator;
SET search_path = app, trusted_extensions;

-- Helpers: tenant/user from transaction-local settings set by the app (set_config(..., true))
CREATE FUNCTION current_tenant() RETURNS uuid LANGUAGE sql STABLE AS
  $$ SELECT nullif(current_setting('app.tenant_id', true), '')::uuid $$;
CREATE FUNCTION current_app_user() RETURNS uuid LANGUAGE sql STABLE AS
  $$ SELECT nullif(current_setting('app.user_id', true), '')::uuid $$;

-- Tables --------------------------------------------------------------
CREATE TABLE tenants (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  UNIQUE (tenant_id, id),
  email trusted_extensions.citext NOT NULL UNIQUE,                    -- requires: CREATE EXTENSION citext;
  password_hash text,                              -- Argon2id; null for passkey-only accounts
  role text NOT NULL CHECK (role IN ('owner','admin','member','viewer')),
  email_verified boolean NOT NULL DEFAULT false,
  mfa_enabled boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON users (tenant_id);

CREATE TABLE invoices (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  created_by uuid NOT NULL,
  UNIQUE (tenant_id, id),
  FOREIGN KEY (tenant_id, created_by) REFERENCES users(tenant_id, id),
  customer_name text NOT NULL CHECK (length(customer_name) BETWEEN 1 AND 200),
  currency char(3) NOT NULL CHECK (currency IN ('KES','USD','EUR')),
  total_minor bigint NOT NULL CHECK (total_minor >= 0),
  status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','sent','paid','void')),
  internal_notes text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON invoices (tenant_id, id DESC);

CREATE TABLE idempotency_keys (
  key uuid NOT NULL,
  tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
  invoice_id uuid NOT NULL,
  FOREIGN KEY (tenant_id, invoice_id) REFERENCES invoices(tenant_id, id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (tenant_id, key)
);

CREATE TABLE audit_log (                            -- append-only security/audit events
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id uuid NOT NULL,
  actor_id uuid,
  action text NOT NULL,
  target text,
  at timestamptz NOT NULL DEFAULT now(),
  meta jsonb NOT NULL DEFAULT '{}'::jsonb
);

-- Row Level Security ---------------------------------------------------
ALTER TABLE users            ENABLE ROW LEVEL SECURITY; ALTER TABLE users            FORCE ROW LEVEL SECURITY;
ALTER TABLE invoices         ENABLE ROW LEVEL SECURITY; ALTER TABLE invoices         FORCE ROW LEVEL SECURITY;
ALTER TABLE idempotency_keys ENABLE ROW LEVEL SECURITY; ALTER TABLE idempotency_keys FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_log        ENABLE ROW LEVEL SECURITY; ALTER TABLE audit_log        FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON users
  USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());
CREATE POLICY tenant_isolation ON invoices
  USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());
CREATE POLICY tenant_isolation ON idempotency_keys
  USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());
CREATE POLICY audit_insert ON audit_log FOR INSERT WITH CHECK (tenant_id = current_tenant());
CREATE POLICY audit_read   ON audit_log FOR SELECT USING (tenant_id = current_tenant());

-- Grants: DML only, no DDL; audit log is append-only for the app ---------
GRANT SELECT, INSERT, UPDATE, DELETE ON users, invoices, idempotency_keys TO app_user;
GRANT SELECT, INSERT ON audit_log TO app_user;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA app TO app_user;
GRANT EXECUTE ON FUNCTION current_tenant(), current_app_user() TO app_user;
-- tenants table: read own tenant only
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY; ALTER TABLE tenants FORCE ROW LEVEL SECURITY;
CREATE POLICY own_tenant ON tenants USING (id = current_tenant());
GRANT SELECT ON tenants TO app_user;
-- Login happens before a tenant is known, so RLS would hide the user row. Expose a narrow
-- SECURITY DEFINER lookup that returns only what authentication needs.
CREATE FUNCTION auth_lookup(p_email trusted_extensions.citext)
RETURNS TABLE (id uuid, tenant_id uuid, password_hash text, role text, email_verified boolean, mfa_enabled boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = app, trusted_extensions, pg_temp AS
  $$ SELECT id, tenant_id, password_hash, role, email_verified, mfa_enabled FROM users WHERE email = p_email $$;
REVOKE ALL ON FUNCTION auth_lookup(trusted_extensions.citext) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION auth_lookup(trusted_extensions.citext) TO app_user;
-- Works because migrator (the function owner) has BYPASSRLS. Keep migrator credentials out of the app runtime.
-- Signup (creating tenant + first user) runs through a SECURITY DEFINER function owned by migrator
-- with strict input validation, or through a separate provisioning service role.

RESET ROLE;

-- CI check: fail if any table in schema app lacks RLS
-- SELECT relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
--  WHERE n.nspname = 'app' AND c.relkind = 'r' AND NOT c.relrowsecurity;
