-- Reviewed owner operation for pve-test only. Run with psql -X.
-- Required -v parameters: action=grant|revoke, grant_id=<allocated bigint>, change_actor=<operator ID>.
\set ON_ERROR_STOP on

BEGIN;
SET LOCAL search_path TO pg_catalog, public;
SET LOCAL statement_timeout = '8s';
SET LOCAL lock_timeout = '2s';
SELECT set_config('stellar.catalog_read_action', :'action', true),
       set_config('stellar.catalog_read_grant_id', :'grant_id', true),
       set_config('stellar.catalog_read_actor', :'change_actor', true);

DO $catalog_read$
DECLARE
    target_scope constant bigint := 81000001;
    target_tenant constant bigint := 119667689788309504;
    target_producer constant text := 'tianshu-java';
    target_issuer constant text := 'https://shoubing.test.stellar.k8s.internal.egon.top/tenants/119667689788309504';
    target_client constant text := 'stellar-test-tianshu-service-tenant-a';
    target_resource constant text := 'https://jianshen.test.stellar.k8s.internal.egon.top/api';
    target_capabilities constant jsonb := '["READ_DESCRIPTOR"]';
    binding_digest constant text := encode(sha256(convert_to(format(
        '{"clientId":"%s","issuer":"%s","resourceUri":"%s"}', target_client, target_issuer, target_resource), 'UTF8')), 'hex');
    grant_id bigint := current_setting('stellar.catalog_read_grant_id')::bigint;
    actor text := current_setting('stellar.catalog_read_actor');
    action text := current_setting('stellar.catalog_read_action');
    existing public.rbac3_catalog_service_grant%ROWTYPE;
    grant_exists boolean := true;
BEGIN
    IF current_database() <> 'tianquan_jianshen_test' OR pg_is_in_recovery()
        OR (SELECT oid FROM pg_database WHERE datname = current_database()) <> 17164 THEN
        RAISE EXCEPTION 'Unexpected catalog write target';
    END IF;
    IF action NOT IN ('grant', 'revoke') OR grant_id <= 0 OR actor !~ '^[A-Za-z0-9._:@/-]{1,128}$' THEN
        RAISE EXCEPTION 'Invalid action, allocated grant ID, or operator ID';
    END IF;

    -- The catalog service also serializes grant decisions on this scope row.
    PERFORM 1 FROM public.rbac3_catalog_scope
     WHERE id = target_scope AND tenant_id = target_tenant AND business_code = 'xingyuan'
       AND application_code = 'tianshu' AND namespace_code = 'default' AND environment = 'test'
       AND status = 'ACTIVE'
       FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Expected active TianShu catalog scope is missing'; END IF;
    PERFORM 1 FROM public.rbac3_catalog_producer
     WHERE catalog_scope_id = target_scope AND producer_id = target_producer AND enabled
       FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Expected TianShu producer is missing or disabled'; END IF;

    -- Match the identity as well as its digest, so an inconsistent row cannot be silently repaired.
    BEGIN
        SELECT * INTO STRICT existing FROM public.rbac3_catalog_service_grant
         WHERE catalog_scope_id = target_scope AND producer_id = target_producer
           AND (principal_binding_digest = binding_digest
                OR (issuer = target_issuer AND client_id = target_client AND resource_uri = target_resource))
           FOR UPDATE;
    EXCEPTION WHEN NO_DATA_FOUND THEN
        grant_exists := false;
    END;
    IF NOT grant_exists THEN
        IF action = 'grant' THEN
            INSERT INTO public.rbac3_catalog_service_grant (
                id, catalog_scope_id, producer_id, issuer, client_id, resource_uri, principal_binding_digest,
                capabilities, allowed_source_refs, allow_permission_expansion, enabled,
                created_at, created_by, updated_at, updated_by)
            VALUES (grant_id, target_scope, target_producer, target_issuer, target_client, target_resource,
                binding_digest, target_capabilities, '[]'::jsonb, false, true,
                transaction_timestamp(), actor, transaction_timestamp(), actor);
        END IF;
        RETURN;
    END IF;
    IF existing.id <> grant_id OR existing.issuer <> target_issuer OR existing.client_id <> target_client
        OR existing.resource_uri <> target_resource OR existing.principal_binding_digest <> binding_digest
        OR existing.capabilities <> target_capabilities OR existing.allowed_source_refs <> '[]'::jsonb
        OR existing.allow_permission_expansion THEN
        RAISE EXCEPTION 'Existing catalog grant differs from the reviewed change';
    END IF;
    IF action = 'grant' AND NOT existing.enabled THEN
        RAISE EXCEPTION 'An existing revoked grant requires separate review';
    END IF;
    IF action = 'revoke' AND existing.enabled THEN
        UPDATE public.rbac3_catalog_service_grant
           SET enabled = false, version = existing.version + 1, updated_at = clock_timestamp(), updated_by = actor
         WHERE id = grant_id AND version = existing.version;
    END IF;
END;
$catalog_read$;

SELECT id, catalog_scope_id, producer_id, client_id, resource_uri, capabilities,
       allowed_source_refs, allow_permission_expansion, enabled, version
  FROM public.rbac3_catalog_service_grant
 WHERE id = :'grant_id'::bigint AND catalog_scope_id = 81000001 AND producer_id = 'tianshu-java'
   AND client_id = 'stellar-test-tianshu-service-tenant-a';
COMMIT;
