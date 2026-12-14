-- Run after tenant.sql on a disposable multi-user PostgreSQL server.
SET ROLE app_user;
SET search_path = app, trusted_extensions;
DO $$ BEGIN
 IF EXISTS (SELECT FROM invoices) THEN RAISE EXCEPTION 'missing context'; END IF;
 PERFORM set_config('app.tenant_id','00000000-0000-0000-0000-000000000001',true);
 IF (SELECT count(*) FROM invoices) <> 2 THEN RAISE EXCEPTION 'visibility'; END IF;
END $$;
DO $$ BEGIN
 IF EXISTS (SELECT FROM invoices) THEN RAISE EXCEPTION 'stale context'; END IF;
END $$;
RESET ROLE;
