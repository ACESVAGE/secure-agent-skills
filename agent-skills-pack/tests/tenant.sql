INSERT INTO app.tenants(id,name) VALUES
 ('00000000-0000-0000-0000-000000000001','A'),
 ('00000000-0000-0000-0000-000000000002','B');
INSERT INTO app.users(id,tenant_id,email,role)
 SELECT id,id,name || '@example.invalid','member' FROM app.tenants;
INSERT INTO app.invoices(id,tenant_id,created_by,customer_name,currency,total_minor)
 SELECT id,id,id,name,'USD',1 FROM app.tenants;

SET ROLE app_user;
SET search_path = app, trusted_extensions;
DO $$
DECLARE
 a uuid := '00000000-0000-0000-0000-000000000001';
 b uuid := '00000000-0000-0000-0000-000000000002';
BEGIN
 IF NOT EXISTS (SELECT FROM auth_lookup('a@example.invalid') WHERE id=a) THEN
   RAISE EXCEPTION 'case insensitive lookup failed';
 END IF;
 PERFORM set_config('app.tenant_id',a::text,true);
 INSERT INTO invoices(tenant_id,created_by,customer_name,currency,total_minor)
 VALUES (a,a,'valid','USD',10);
 INSERT INTO idempotency_keys(key,tenant_id,invoice_id) VALUES (a,a,a);
 BEGIN
   INSERT INTO invoices(tenant_id,created_by,customer_name,currency,total_minor)
   VALUES (a,b,'invalid','USD',10);
   RAISE EXCEPTION 'accepted mismatched creator';
 EXCEPTION WHEN foreign_key_violation THEN NULL;
 END;
 BEGIN
   INSERT INTO idempotency_keys(key,tenant_id,invoice_id) VALUES (b,a,b);
   RAISE EXCEPTION 'accepted mismatched invoice';
 EXCEPTION WHEN foreign_key_violation THEN NULL;
 END;
END $$;


RESET ROLE;
