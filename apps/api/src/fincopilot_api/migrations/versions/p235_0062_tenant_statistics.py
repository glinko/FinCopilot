"""P2-35 one immutable aggregate release per synthetic tenant.

Inputs are mock facts supplied only by the protected fixture owner, never drawn
from financial tables. Current/previous/prior are customer eligibility at the
UTC snapshot and 30/60 days earlier. Activity is last observed within 7 days,
within 30 days, or neither. Outcomes use one last attempt per current client
in 30 days. Sync is the last observed connected state (fresh within 24h).
Onboarding denotes recorded completion among current clients. An absent event
is not proof of abandonment. Partial/unknown sources release no numbers.
"""

from alembic import op

revision = "p235_0062"
down_revision = "p235_0061"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in (STORAGE, COLLECT, READ):
        op.execute(statement)


def downgrade() -> None:
    raise RuntimeError("Preserve the disclosure ledger. Use controlled recovery or forward repair.")


STORAGE = r"""
CREATE TABLE app.synthetic_statistics (
 tenant_id uuid PRIMARY KEY REFERENCES app.tenants(id) ON DELETE CASCADE,
 as_of timestamptz,
 quality text NOT NULL CHECK(quality IN ('ready','partial','unknown','suppressed','unavailable')),
 metrics jsonb,
 CHECK ((quality='ready')=(metrics IS NOT NULL)),
 CHECK ((quality='unavailable')=(as_of IS NULL))
);
REVOKE ALL ON app.synthetic_statistics FROM PUBLIC,fincopilot_app;
ALTER TABLE app.synthetic_statistics ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.synthetic_statistics FORCE ROW LEVEL SECURITY;
CREATE POLICY maintenance ON app.synthetic_statistics TO fincopilot_migrator USING(true) WITH CHECK(true);
CREATE INDEX statistics_expiry ON app.synthetic_statistics(as_of) WHERE as_of IS NOT NULL;

-- A tombstone is permanent for this disposable tenant, so neighboring releases
-- cannot be obtained by waiting for expiry, revoking and then re-enrolling.
CREATE FUNCTION app.retire_synthetic_statistics(target uuid) RETURNS void
 LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 INSERT INTO app.synthetic_statistics(tenant_id,quality) VALUES(target,'unavailable')
 ON CONFLICT (tenant_id) DO UPDATE SET quality='unavailable',metrics=NULL,as_of=NULL
$$;
CREATE FUNCTION app.statistics_retire_trigger() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF TG_TABLE_NAME='operations_grants' OR EXISTS(SELECT FROM app.operations_grants
   WHERE tenant_id=NEW.tenant_id AND capability='statistics_read') THEN
  PERFORM app.retire_synthetic_statistics(NEW.tenant_id);
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER statistics_privacy_stop AFTER INSERT ON app.privacy_intents
 FOR EACH ROW EXECUTE FUNCTION app.statistics_retire_trigger();
CREATE TRIGGER statistics_grant_stop AFTER UPDATE ON app.operations_grants
 FOR EACH ROW WHEN (OLD.capability='statistics_read') EXECUTE FUNCTION app.statistics_retire_trigger();
-- The existing recovery entry point keeps its ACL and also retires orphaned
-- releases, including when there are no active grants at replay time.
CREATE OR REPLACE FUNCTION app.platform_management_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user NOT IN('fincopilot_migrator','fincopilot_admin','postgres')
 THEN RAISE EXCEPTION 'Protected operations recovery required' USING ERRCODE='42501';END IF;
 PERFORM app.platform_management_environment();
 UPDATE app.platform_management_grants SET status='quarantined',revision=revision+1 WHERE status='active';
 UPDATE app.operations_grants SET status='quarantined',revision=revision+1 WHERE status='active';
 UPDATE app.synthetic_statistics SET quality='unavailable',metrics=NULL,as_of=NULL WHERE as_of IS NOT NULL;
END $$;
CREATE FUNCTION app.expire_synthetic_statistics() RETURNS void LANGUAGE sql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
 UPDATE app.synthetic_statistics SET quality='unavailable',metrics=NULL,as_of=NULL
 WHERE as_of<=clock_timestamp()-interval '24 hours'
$$;
REVOKE ALL ON FUNCTION app.retire_synthetic_statistics(uuid),app.statistics_retire_trigger(),
 app.expire_synthetic_statistics() FROM PUBLIC,fincopilot_app;
"""


COLLECT = r"""
CREATE FUNCTION app.publish_synthetic_statistics(target uuid,stamp timestamptz,coverage text,samples jsonb)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE guard_row infra.environment_guard; release_state text; result jsonb; unsafe boolean;
 item jsonb; account jsonb; field text; required text[]=ARRAY['client','kind','permitted','prior',
 'previous','current','activity','onboarded','sync','outcome','accounts'];
BEGIN
 guard_row=app.platform_management_environment();
 IF session_user<>'fincopilot_migrator' OR guard_row.environment IS DISTINCT FROM 'development'
  OR guard_row.data_mode IS DISTINCT FROM 'synthetic' THEN
  RAISE EXCEPTION 'Collection prohibited' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM app.tenants WHERE id=target AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Inactive cohort' USING ERRCODE='42501';END IF;
 PERFORM 1 FROM app.operations_grants WHERE tenant_id=target AND scope_kind='tenant'
  AND capability='statistics_read' AND status='active' AND instance_id=guard_row.instance_id
  AND environment=guard_row.environment FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'No release authority' USING ERRCODE='42501'; END IF;
 IF stamp IS NULL OR stamp>clock_timestamp() OR stamp<=clock_timestamp()-interval '24 hours'
  OR coverage IS NULL OR coverage NOT IN('complete','partial','unknown')
  OR jsonb_typeof(samples) IS DISTINCT FROM 'array' OR octet_length(samples::text)>1048576
  OR jsonb_array_length(samples)>1000 THEN
  RAISE EXCEPTION 'Invalid coverage' USING ERRCODE='23514';END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(samples) LOOP
  IF jsonb_typeof(item)<>'object' OR NOT(item ?& required) OR item-required<>'{}'::jsonb
   OR item->'permitted' IS DISTINCT FROM 'true'::jsonb OR item->>'kind' IS NULL
   OR item->>'kind' NOT IN('customer','staff','admin','invited','test')
   OR item->>'client' IS NULL OR item->>'client'<>((item->>'client')::uuid)::text
   OR item->>'activity' IS NULL OR item->>'activity' NOT IN ('week','month','none')
   OR item->>'sync' IS NULL OR item->>'sync' NOT IN('fresh','late','none')
   OR item->>'outcome' IS NULL OR item->>'outcome' NOT IN('success','error','cancel','none')
   OR jsonb_typeof(item->'accounts')<>'array' OR jsonb_array_length(item->'accounts')>32 THEN
   RAISE EXCEPTION 'Invalid or unauthorized observation' USING ERRCODE='23514'; END IF;
  FOREACH field IN ARRAY ARRAY['prior','previous','current','onboarded'] LOOP
   IF jsonb_typeof(item->field)<>'boolean' THEN
    RAISE EXCEPTION 'Invalid flag' USING ERRCODE='23514';END IF;
  END LOOP;
  FOR account IN SELECT value FROM jsonb_array_elements(item->'accounts') LOOP
   IF jsonb_typeof(account)<>'object' OR account-ARRAY['canonical','usage']<>'{}'::jsonb
    OR account->>'canonical' IS NULL OR account->>'canonical'<>((account->>'canonical')::uuid)::text
    OR account->>'usage' IS NULL OR account->>'usage' NOT IN('personal','business','mixed','unknown')
   THEN RAISE EXCEPTION 'Invalid designation' USING ERRCODE='23514';END IF;
  END LOOP;
 END LOOP;

 -- Count each client once, including identical retries. Normalize reconnects
 -- by canonical key. A disagreement or ambiguous joint account fails closed.
 WITH clients AS (
  SELECT DISTINCT value-'accounts' AS obs FROM jsonb_array_elements(samples) WHERE value->>'kind'='customer'
 ), assets AS (
  SELECT DISTINCT s.value->>'client' AS holder,a.value->>'canonical' AS canonical,a.value->>'usage' AS usage
  FROM jsonb_array_elements(samples) s CROSS JOIN LATERAL jsonb_array_elements(s.value->'accounts') a
  WHERE s.value->>'kind'='customer' AND s.value->>'current'='true'
 ), assignments AS (
  SELECT holder,count(*) FILTER(WHERE usage='personal') AS personal,
   count(*) FILTER(WHERE usage='business') AS business,
   count(*) FILTER(WHERE usage='mixed') AS mixed,
   count(*) FILTER(WHERE usage='unknown') AS unknown_usage FROM assets GROUP BY holder
 ), profiles AS (
  SELECT obs-'client' AS flags,coalesce(personal,0) AS personal,coalesce(business,0) AS business,
   coalesce(mixed,0) AS mixed,coalesce(unknown_usage,0) AS unknown_usage
  FROM clients LEFT JOIN assignments ON holder=obs->>'client'
 ), summary AS (
  SELECT flags->>'current'='true' AS now_member,flags->>'previous'='true' AS last_member,
   flags->>'prior'='true' AS prior_member,* FROM profiles
 )
 SELECT
  EXISTS(SELECT FROM clients GROUP BY obs->>'client' HAVING count(*)>1)
  OR EXISTS(SELECT FROM assets GROUP BY canonical HAVING count(*)>1)
  OR EXISTS(SELECT FROM profiles GROUP BY flags,personal,business,mixed,unknown_usage HAVING count(*)<10)
  OR count(*) FILTER (WHERE now_member)<10,
  jsonb_build_object(
   'clients',count(*) FILTER (WHERE now_member),
   'previous_clients',count(*) FILTER (WHERE last_member),
   'new_clients',count(*) FILTER (WHERE now_member AND NOT last_member),
   'departed_clients',count(*) FILTER (WHERE last_member AND NOT now_member),
   'previous_new_clients',count(*) FILTER (WHERE last_member AND NOT prior_member),
   'previous_departed_clients',count(*) FILTER (WHERE prior_member AND NOT last_member),
   'active_7d',count(*) FILTER (WHERE now_member AND flags->>'activity'='week'),
   'active_30d',count(*) FILTER (WHERE now_member AND flags->>'activity' IN('week','month')),
   'onboarded',count(*) FILTER (WHERE now_member AND flags->>'onboarded'='true'),
   'connected',count(*) FILTER (WHERE now_member AND flags->>'sync'<>'none'),
   'fresh',count(*) FILTER (WHERE now_member AND flags->>'sync'='fresh'),
   'success',count(*) FILTER (WHERE now_member AND flags->>'outcome'='success'),
   'error',count(*) FILTER (WHERE now_member AND flags->>'outcome'='error'),
   'cancel',count(*) FILTER (WHERE now_member AND flags->>'outcome'='cancel'),
   'accounts',(SELECT count(*) FROM assets),
   'personal',sum(personal),'business',sum(business),'mixed',sum(mixed),'unknown_usage',sum(unknown_usage))
 INTO unsafe,result FROM summary;
 release_state=CASE WHEN coverage<>'complete' THEN coverage WHEN unsafe THEN 'suppressed' ELSE 'ready' END;
 INSERT INTO app.synthetic_statistics VALUES(target,stamp,release_state,CASE WHEN release_state='ready' THEN result END);
EXCEPTION WHEN invalid_text_representation THEN
 RAISE EXCEPTION 'Invalid observation identifier' USING ERRCODE='23514';
END $$;
REVOKE ALL ON FUNCTION app.publish_synthetic_statistics(uuid,timestamptz,text,jsonb) FROM PUBLIC,fincopilot_app;
"""


READ = r"""
CREATE FUNCTION app.read_tenant_statistics(target uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE snapshot app.synthetic_statistics; state text; scope jsonb;
BEGIN
 scope=jsonb_build_object('capability','statistics_read','scope_kind','tenant','tenant_id',target);
 PERFORM app.operations_context(scope);
 UPDATE app.synthetic_statistics SET quality='unavailable',metrics=NULL,as_of=NULL
 WHERE tenant_id=target AND as_of<=clock_timestamp()-interval '24 hours';
 SELECT * INTO snapshot FROM app.synthetic_statistics WHERE tenant_id=target FOR SHARE;
 state=CASE WHEN snapshot.as_of IS NULL OR snapshot.as_of<=clock_timestamp()-interval '24 hours'
  THEN 'unavailable' WHEN snapshot.as_of<=clock_timestamp()-interval '6 hours'
  THEN 'stale' ELSE snapshot.quality END;
 RETURN jsonb_build_object('tenant_id',target,'definition','synthetic-v1','source','mock','state',state,
  'as_of',CASE WHEN state<>'unavailable' THEN snapshot.as_of END,
  'metrics',CASE WHEN state='ready' THEN snapshot.metrics END);
END $$;
REVOKE ALL ON FUNCTION app.read_tenant_statistics(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.read_tenant_statistics(uuid) TO fincopilot_app;
"""
