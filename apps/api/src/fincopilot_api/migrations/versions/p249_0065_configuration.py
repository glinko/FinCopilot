"""P2-49 synthetic configuration snapshots over the existing public head.

Public payloads, policy revision and authentication intent continue to use
P2-40. Configuration publication only narrows released capabilities. The
private journal contains no customer acceptance or staff authorization.
"""

from alembic import op

revision = "p249_0065"
down_revision = "p236_0064"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in ("configuration_ceiling", "configuration_journal"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY configuration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    op.execute(HELPERS)
    op.execute(CONFIG)
    op.execute(RECOVERY)
    for fn in (
        "configuration_ceiling_guard()",
        "configuration_validate(jsonb,jsonb)",
        "public_brand_commit(uuid,integer,uuid,boolean,jsonb)",
        "public_brand_publish(uuid,integer,uuid,boolean,jsonb)",
        "tenant_configuration(uuid,jsonb)",
        "tenant_dashboard_enabled()",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{fn} FROM PUBLIC,fincopilot_app")
    for fn in (
        "public_brand_publish(uuid,integer,uuid,boolean,jsonb)",
        "tenant_configuration(uuid,jsonb)",
        "tenant_dashboard_enabled()",
    ):
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{fn} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Preserve publication history through protected restore or forward repair")


SCHEMA = r"""
CREATE TABLE app.configuration_ceiling(
 tenant_id uuid PRIMARY KEY REFERENCES app.tenants(id) ON DELETE CASCADE,
 revision integer NOT NULL CHECK(revision>0),
 customer_registration boolean NOT NULL,
 dashboard_analytics boolean NOT NULL
);
CREATE TABLE app.configuration_journal(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 request_id uuid NOT NULL, actor_id uuid NOT NULL, grant_id uuid NOT NULL, grant_revision integer NOT NULL,
 tenant_revision integer NOT NULL, ceiling_revision integer NOT NULL, catalog_version integer NOT NULL CHECK(catalog_version=1),
 action text NOT NULL CHECK(action IN ('save','publish','restore')),
 reason text NOT NULL CHECK(reason IN ('branding','policy','recovery')),
 revision integer NOT NULL CHECK(revision>=0), draft_revision integer NOT NULL CHECK(draft_revision>0),
 restore_revision integer, snapshot jsonb NOT NULL, documents jsonb NOT NULL, fingerprint bytea NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,request_id), UNIQUE(tenant_id,draft_revision)
);
CREATE UNIQUE INDEX configuration_publication ON app.configuration_journal(tenant_id,revision) WHERE action<>'save';
CREATE TRIGGER configuration_immutable BEFORE UPDATE ON app.configuration_journal
 FOR EACH ROW EXECUTE FUNCTION app.public_brand_immutable();
"""

HELPERS = r"""
-- A ceiling is provisioned solely by protected owner maintenance. Lowering
-- registration first requires closing enrollment with a new policy revision.
CREATE FUNCTION app.configuration_ceiling_guard() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF (session_user<>'fincopilot_migrator' AND
    (session_user NOT IN ('fincopilot_admin','postgres') OR NEW.customer_registration OR NEW.dashboard_analytics))
    OR (app.operations_environment()).environment<>'development'
 THEN RAISE EXCEPTION 'Owner scope required' USING ERRCODE='42501';END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('public-brand:'||NEW.tenant_id::text,0));
 IF (TG_OP='INSERT' AND NEW.revision<>1) OR
    (TG_OP='UPDATE' AND (NEW.revision<>OLD.revision+1 OR NEW.tenant_id<>OLD.tenant_id))
 THEN RAISE EXCEPTION 'Ceiling changed' USING ERRCODE='40001';END IF;
 IF NOT NEW.customer_registration AND EXISTS(
   SELECT FROM app.public_brand_heads h JOIN app.public_brand_publications b USING(tenant_id,revision)
    WHERE h.tenant_id=NEW.tenant_id AND b.published AND b.payload->>'enrollment_mode'<>'closed')
 THEN RAISE EXCEPTION 'Close admission before removing entitlement' USING ERRCODE='40001';END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER configuration_ceiling_guard BEFORE INSERT OR UPDATE ON app.configuration_ceiling
 FOR EACH ROW EXECUTE FUNCTION app.configuration_ceiling_guard();

CREATE FUNCTION app.configuration_validate(s jsonb,limits jsonb) RETURNS void LANGUAGE plpgsql
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE c jsonb=s->'capabilities';b jsonb=s->'brand';
BEGIN
 IF jsonb_typeof(s) IS DISTINCT FROM 'object' OR s-'brand'-'capabilities'<>'{}'::jsonb
  OR jsonb_typeof(c) IS DISTINCT FROM 'object' OR c-'customer_registration'-'dashboard_analytics'<>'{}'::jsonb
  OR jsonb_typeof(c->'customer_registration') IS DISTINCT FROM 'boolean'
  OR jsonb_typeof(c->'dashboard_analytics') IS DISTINCT FROM 'boolean'
  OR b->'allowed_methods' IS DISTINCT FROM '["username_password"]'::jsonb
  OR (c->>'customer_registration'='false' AND b->>'enrollment_mode'<>'closed')
 THEN RAISE EXCEPTION 'Unsupported configuration' USING ERRCODE='23514';END IF;
 PERFORM app.public_brand_validate(b);
 IF (c->>'customer_registration'='true' AND limits->>'customer_registration' IS DISTINCT FROM 'true')
   OR (c->>'dashboard_analytics'='true' AND limits->>'dashboard_analytics' IS DISTINCT FROM 'true')
 THEN RAISE EXCEPTION 'Capability unavailable' USING ERRCODE='42501';END IF;
END $$;

-- Keep the original P2-40 endpoint for untouched tenants. Once the governed
-- workflow is used, a legacy client cannot bypass policy or stale-draft checks.
ALTER FUNCTION app.public_brand_publish(uuid,integer,uuid,boolean,jsonb) RENAME TO public_brand_commit;
CREATE FUNCTION app.public_brand_publish(p_tenant uuid,p_expected integer,p_request uuid,p_published boolean,p_payload jsonb)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM app.platform_management_context(jsonb_build_object('capability','configuration_publish','scope_kind','tenant','tenant_id',p_tenant));
 PERFORM pg_advisory_xact_lock(hashtextextended('public-brand:'||p_tenant::text,0));
 IF EXISTS(SELECT FROM app.configuration_journal WHERE tenant_id=p_tenant)
  OR EXISTS(SELECT FROM app.configuration_ceiling WHERE tenant_id=p_tenant)
 THEN RAISE EXCEPTION 'Use current publication contract' USING ERRCODE='40001';END IF;
 RETURN app.public_brand_commit(p_tenant,p_expected,p_request,p_published,p_payload);
END $$;

CREATE FUNCTION app.tenant_dashboard_enabled() RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE target uuid=app.current_tenant_id(); allowed boolean;
BEGIN
 IF session_user<>'fincopilot_app' OR target IS NULL OR app.tenant_actor_id() IS NULL
 THEN RETURN false; END IF;
 PERFORM 1 FROM app.tenants t JOIN app.tenant_memberships m ON m.tenant_id=t.id
  WHERE t.id=target AND t.status='active' AND m.status='active' AND m.user_id=app.tenant_actor_id() FOR SHARE OF t,m;
 IF NOT FOUND THEN RETURN false;END IF;
 PERFORM pg_advisory_xact_lock_shared(hashtextextended('public-brand:'||target::text,0));
 IF EXISTS(SELECT FROM app.configuration_ceiling WHERE tenant_id=target AND NOT dashboard_analytics)
 THEN RETURN false;END IF;
 SELECT j.snapshot->'capabilities'->'dashboard_analytics'='true'::jsonb INTO allowed
 FROM app.configuration_journal j WHERE j.tenant_id=target AND j.action<>'save'
 ORDER BY j.revision DESC LIMIT 1;
 IF NOT FOUND THEN RETURN true;END IF;
 RETURN allowed IS TRUE;
END $$;
"""

CONFIG = r"""
CREATE FUNCTION app.tenant_configuration(target uuid,p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp SET timezone='UTC' AS $$
DECLARE
 authority jsonb; ver integer; ceiling_ver integer; limits jsonb; defaults jsonb;
 docs jsonb='{"terms":{"version": 2,"digest":"a9d17ab1b30645ea339d76f16f637adfd62a99eefc966c23d2afdbd4310c6510"},"privacy":{"version": 2,"digest":"6b65a37d4112e5b70fa4ba82b3c935c2cca71fc16529e29377dd3dbd0540ab10"}}';
 base integer; seq integer; latest app.configuration_journal; prior app.configuration_journal;
 tag text; history jsonb; draft jsonb; active jsonb; snapshot_value jsonb; req uuid;
 op_name text=p->>'action'; reason_code text=p->>'reason'; source_revision integer;
 extra jsonb; digest_value bytea; result jsonb;
BEGIN
 PERFORM app.operations_environment();
 authority=app.platform_management_context(jsonb_build_object('capability','configuration_publish','scope_kind','tenant','tenant_id',target));
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>8192
 THEN RAISE EXCEPTION 'Invalid change' USING ERRCODE='23514';END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('public-brand:'||target::text,0));
 SELECT t.version INTO ver FROM app.tenants t WHERE t.id=target AND t.status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Target unavailable' USING ERRCODE='42501';END IF;
 defaults='{"customer_registration": true,"dashboard_analytics": true}';
 SELECT c.revision,jsonb_build_object('customer_registration',c.customer_registration,'dashboard_analytics',c.dashboard_analytics)
  INTO ceiling_ver,limits FROM app.configuration_ceiling c WHERE c.tenant_id=target;
 ceiling_ver=COALESCE(ceiling_ver,0);limits=COALESCE(limits,defaults);
 SELECT h.revision INTO base FROM app.public_brand_heads h WHERE h.tenant_id=target;
 base=COALESCE(base,0);
 SELECT * INTO latest FROM app.configuration_journal j WHERE j.tenant_id=target ORDER BY j.draft_revision DESC LIMIT 1;
 seq=COALESCE(latest.draft_revision,0);
 tag=encode(sha256(convert_to(concat_ws('/',target,authority::text,ver,ceiling_ver,limits::text,base,seq,docs::text,'v1'),'UTF8')),'hex');
 IF latest.action='save' AND latest.tenant_revision=ver AND latest.revision=base AND latest.ceiling_revision=ceiling_ver
   AND latest.documents=docs AND latest.grant_id=(authority->>'grant_id')::uuid
   AND latest.grant_revision=(authority->>'revision')::integer
 THEN draft=latest.snapshot;END IF;
 IF p='{}'::jsonb THEN
  SELECT COALESCE(jsonb_agg(jsonb_build_object('revision',b.revision,'published',b.published,
    'at',b.created_at,'reason',COALESCE(j.reason,CASE WHEN b.published THEN 'legacy' ELSE 'withdrawn' END),
    'snapshot',COALESCE(j.snapshot,jsonb_build_object('brand',b.payload,'capabilities',defaults)))
     ORDER BY b.revision DESC),'[]'::jsonb)
  INTO history FROM (SELECT * FROM app.public_brand_publications WHERE tenant_id=target ORDER BY revision DESC LIMIT 25) b
   LEFT JOIN app.configuration_journal j ON j.tenant_id=b.tenant_id AND j.revision=b.revision AND j.action<>'save';
  IF history->0->>'published'='true' THEN active=history->0->'snapshot'; END IF;
  RETURN jsonb_build_object('tenant_id',target,'tenant_revision',ver,'proof',tag,'publication_revision',base,
    'draft_revision',seq,'catalog_version',1,'ceiling',limits,'draft',draft,'current',active,'history',history,'documents',docs);
 END IF;
 extra=CASE WHEN op_name IN ('preview','save') THEN jsonb_build_object('snapshot',p->'snapshot')
    WHEN op_name='restore' THEN jsonb_build_object('restore_revision',p->'restore_revision') ELSE '{}'::jsonb END;
 IF p-ARRAY['action','reason','request_id','expected_revision','tenant_revision','draft_revision','proof']<>extra
  OR op_name IS NULL OR op_name NOT IN ('preview','save','publish','restore')
  OR reason_code IS NULL OR reason_code NOT IN ('branding','policy','recovery')
  OR jsonb_typeof(p->'request_id') IS DISTINCT FROM 'string'
  OR (op_name='restore' AND (reason_code<>'recovery' OR jsonb_typeof(p->'restore_revision') IS DISTINCT FROM 'number'
   OR p->>'restore_revision'!~'^[1-9][0-9]{0,9}$'))
 THEN RAISE EXCEPTION 'Invalid publication operation' USING ERRCODE='23514';END IF;
 req=(p->>'request_id')::uuid;digest_value=sha256(convert_to(p::text,'UTF8'));
 SELECT * INTO prior FROM app.configuration_journal j WHERE j.tenant_id=target AND j.request_id=req;
 IF FOUND THEN
  IF prior.actor_id<>app.tenant_actor_id() OR prior.fingerprint<>digest_value
    OR prior.grant_id<>(authority->>'grant_id')::uuid OR prior.grant_revision<>(authority->>'revision')::integer
    OR prior.tenant_revision<>ver OR prior.ceiling_revision<>ceiling_ver OR prior.documents<>docs
  THEN RAISE EXCEPTION 'Receipt changed' USING ERRCODE='40001';END IF;
  RETURN jsonb_build_object('revision',prior.revision,'draft_revision',prior.draft_revision,'preview',NULL,'expires_at',NULL);
 END IF;
 IF p->>'proof' IS DISTINCT FROM tag OR p->'expected_revision' IS DISTINCT FROM to_jsonb(base)
   OR p->'tenant_revision' IS DISTINCT FROM to_jsonb(ver) OR p->'draft_revision' IS DISTINCT FROM to_jsonb(seq)
   OR EXISTS(SELECT FROM app.public_brand_publications b WHERE b.tenant_id=target AND b.request_id=req)
 THEN RAISE EXCEPTION 'Publication changed' USING ERRCODE='40001';END IF;
 IF op_name='publish' THEN
  IF draft IS NULL THEN RAISE EXCEPTION 'Draft changed' USING ERRCODE='40001';END IF;
  snapshot_value=draft;
 ELSIF op_name='restore' THEN
  source_revision=(p->>'restore_revision')::integer;
  SELECT COALESCE(j.snapshot,jsonb_build_object('brand',b.payload,'capabilities',defaults))
    INTO snapshot_value FROM app.public_brand_publications b
    LEFT JOIN app.configuration_journal j ON j.tenant_id=b.tenant_id AND j.revision=b.revision AND j.action<>'save'
    WHERE b.tenant_id=target AND b.revision=source_revision AND b.published;
  IF NOT FOUND THEN RAISE EXCEPTION 'Source unavailable' USING ERRCODE='42501';END IF;
 ELSE snapshot_value=p->'snapshot';END IF;
 PERFORM app.configuration_validate(snapshot_value,limits);
 IF op_name='preview' THEN
  RETURN jsonb_build_object('revision',base,'draft_revision',seq,'preview',snapshot_value,
     'expires_at',clock_timestamp()+interval '5 minutes');
 END IF;
 IF op_name IN ('publish','restore') THEN
  result=app.public_brand_commit(target,base,req,true,snapshot_value->'brand');
  base=(result->>'revision')::integer;
 END IF;
 INSERT INTO app.configuration_journal(tenant_id,request_id,actor_id,grant_id,grant_revision,
  tenant_revision,ceiling_revision,catalog_version,action,reason,revision,draft_revision,restore_revision,snapshot,documents,fingerprint)
 VALUES(target,req,app.tenant_actor_id(),(authority->>'grant_id')::uuid,(authority->>'revision')::integer,
   ver,ceiling_ver,1,op_name,reason_code,base,seq+1,source_revision,snapshot_value,docs,digest_value);
 RETURN jsonb_build_object('revision',base,'draft_revision',seq+1,'preview',NULL,'expires_at',NULL);
EXCEPTION WHEN invalid_text_representation OR numeric_value_out_of_range
 THEN RAISE EXCEPTION 'Invalid publication input' USING ERRCODE='23514';
END $$;
"""

RECOVERY = r"""
-- Recovery is a system withdrawal, never a new act by the former publisher.
-- Keep mandatory attribution on every ordinary immutable publication.
ALTER TABLE app.public_brand_publications
 ADD COLUMN recovery_withdrawal boolean NOT NULL DEFAULT false,
 ALTER COLUMN actor_id DROP NOT NULL,
 ALTER COLUMN management_grant_id DROP NOT NULL,
 ALTER COLUMN management_revision DROP NOT NULL,
 ADD CONSTRAINT publication_actor_required CHECK(
  (NOT recovery_withdrawal AND actor_id IS NOT NULL AND management_grant_id IS NOT NULL AND management_revision IS NOT NULL)
  OR (recovery_withdrawal AND NOT published AND actor_id IS NULL AND management_grant_id IS NULL AND management_revision IS NULL)
 );

-- Preserve the P2-35 quarantine even on equal privacy-head restores. During
-- offline replay an old snapshot cannot establish current entitlements.
CREATE OR REPLACE FUNCTION app.platform_management_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE target uuid; prior app.public_brand_publications;
BEGIN
 IF session_user NOT IN('fincopilot_migrator','fincopilot_admin','postgres')
 THEN RAISE EXCEPTION 'Protected operations recovery required' USING ERRCODE='42501';END IF;
 PERFORM app.platform_management_environment();
 UPDATE app.platform_management_grants SET status='quarantined',revision=revision+1 WHERE status='active';
 UPDATE app.operations_grants SET status='quarantined',revision=revision+1 WHERE status='active';
 UPDATE app.synthetic_statistics SET quality='unavailable',metrics=NULL,as_of=NULL WHERE as_of IS NOT NULL;
 FOR target IN SELECT tenant_id FROM app.configuration_journal
   UNION SELECT tenant_id FROM app.configuration_ceiling ORDER BY 1
 LOOP
  PERFORM pg_advisory_xact_lock(hashtextextended('public-brand:'||target::text,0));
  SELECT b.* INTO prior FROM app.public_brand_heads h JOIN app.public_brand_publications b
    USING(tenant_id,revision) WHERE h.tenant_id=target AND b.published FOR UPDATE OF h;
  IF FOUND THEN
   INSERT INTO app.public_brand_publications(tenant_id,revision,expected_revision,request_id,published,payload,recovery_withdrawal)
    VALUES(target,prior.revision+1,prior.revision,gen_random_uuid(),false,prior.payload,true);
   UPDATE app.public_brand_heads SET revision=prior.revision+1 WHERE tenant_id=target;
  END IF;
  INSERT INTO app.configuration_ceiling AS c(tenant_id,revision,customer_registration,dashboard_analytics)
   VALUES(target,1,false,false) ON CONFLICT(tenant_id) DO UPDATE SET revision=c.revision+1,
   customer_registration=false,dashboard_analytics=false WHERE c.customer_registration OR c.dashboard_analytics;
 END LOOP;
END $$;
"""
