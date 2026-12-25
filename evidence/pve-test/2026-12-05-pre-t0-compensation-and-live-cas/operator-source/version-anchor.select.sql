WITH wanted(key,host,client_id,app,business) AS (
     VALUES ('tianshu','tianshu','stellar-test-tianshu-service-tenant-a','tianshu','xingyuan'),
            ('jianshen','jianshen','stellar-test-jianshen-service-tenant-a','tianquan-jianshen','permission')
), verified_actor AS (
    SELECT w.key,c.id,c.version,c.client_name,c.access_ttl_seconds,c.refresh_ttl_seconds,
           m.id AS manager_row_id,m.credential_version AS manager_credential_version,
           sec.id AS security_id,sec.version AS security_version,sec.generation,sec.revision,sec.enabled,sec.reason_code
    FROM wanted w
    JOIN tianquan_oauth.oauth_client c ON c.tenant_id=119667689788309504 AND c.client_id=w.client_id
         AND c.app_id=w.app AND c.status='ACTIVE' AND c.purpose='SERVICE' AND c.client_type='CONFIDENTIAL'
         AND NOT c.browser_bound AND c.deleted_at IS NULL
    JOIN tianquan_oauth.oauth_resource s ON s.tenant_id=1
         AND s.resource_uri='https://'||w.host||'.test.stellar.k8s.internal.egon.top/api'
         AND s.app_code=w.app AND s.biz_code=w.business AND s.environment='test'
         AND s.status='ACTIVE' AND s.deleted_at IS NULL
    JOIN tianquan_oauth.oauth_client m ON m.tenant_id=1 AND m.id=s.management_client_pk
         AND m.app_id=w.app AND m.status='ACTIVE' AND m.purpose='SERVICE' AND m.client_type='CONFIDENTIAL'
         AND NOT m.browser_bound AND m.deleted_at IS NULL
    JOIN tianquan_oauth.oauth_security_state sec ON sec.tenant_id=c.tenant_id
         AND sec.target_type='CLIENT' AND sec.target_key=c.id::text AND sec.enabled AND sec.deleted_at IS NULL
), anchor_rows AS (
    SELECT key, jsonb_build_object(
        'rowId',id,'version',version,'clientName',client_name,'accessTtlSeconds',access_ttl_seconds,
        'refreshTtlSeconds',refresh_ttl_seconds,'managerRowId',manager_row_id,
        'managerCredentialVersion',manager_credential_version,
        'tokenAuditCount',(SELECT count(*) FROM tianquan_oauth.oauth_audit a
             WHERE a.tenant_id=119667689788309504 AND a.occurred_at >= '__AUDIT_SINCE__'::timestamptz
               AND a.deleted_at IS NULL AND a.client_ref=encode(sha256(convert_to(v.id::text,'UTF8')),'hex')
               AND a.subject_ref IS NULL AND a.event_type='CLIENT_CREDENTIALS_TOKEN_ISSUED'
               AND a.reason_code='CLIENT_CREDENTIALS_TOKEN_ISSUED' AND a.result='SUCCESS' AND a.audit_kind='OAUTH'),
        'security',jsonb_build_object('id',security_id,'version',security_version,'generation',generation,
            'revision',revision,'enabled',enabled,'reasonCode',reason_code)) AS row
    FROM verified_actor v
)
SELECT jsonb_build_object('section','version-anchor','auditSince','__AUDIT_SINCE__'::timestamptz,
                          'capturedAt',transaction_timestamp(),
                          'actors',CASE WHEN count(*)=2 AND count(DISTINCT key)=2 THEN jsonb_object_agg(key,row) ELSE NULL END)
FROM anchor_rows;
ROLLBACK;
