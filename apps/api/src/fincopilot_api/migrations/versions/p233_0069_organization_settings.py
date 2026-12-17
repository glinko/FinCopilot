"""Private display settings and minimum tenant administration activity."""

from alembic import op

revision = "p233_0069"
down_revision = "p232_0068"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(CONTRACT)


def downgrade() -> None:
    raise RuntimeError(
        "Preserve settings and attribution with forward repair or protected recovery"
    )


SCHEMA = r"""
CREATE TABLE app.organization_setting_events(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 actor_id uuid NOT NULL REFERENCES app.users(id),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 revision integer NOT NULL CHECK(revision>1),
 fields text[] NOT NULL CHECK(cardinality(fields) BETWEEN 1 AND 2
    AND fields <@ ARRAY['display_name','logo_asset']),
 PRIMARY KEY(tenant_id,revision)
);
CREATE INDEX organization_setting_page ON app.organization_setting_events(tenant_id,recorded_at,revision);
CREATE TRIGGER organization_setting_immutable BEFORE UPDATE ON app.organization_setting_events
 FOR EACH ROW EXECUTE FUNCTION app.public_brand_immutable();
ALTER TABLE app.organization_setting_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.organization_setting_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON app.organization_setting_events FROM PUBLIC,fincopilot_app;
CREATE POLICY settings_maintenance ON app.organization_setting_events
 TO fincopilot_migrator USING(true) WITH CHECK(true);
"""


CONTRACT = r"""
CREATE FUNCTION app.organization_admin(p jsonb,page_offset integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE
 target uuid=app.current_tenant_id(); actor uuid=app.tenant_actor_id();
 body jsonb=p-'tenant_version'-'membership_version'; result jsonb;
 config app.tenant_settings; name_value text; logo text; changed text[]='{}';
 generation_id uuid; stamp text; tag text;
BEGIN
 PERFORM app.operations_environment();
 PERFORM app.tenant_members_context(p);
 IF page_offset IS NOT NULL THEN
   IF page_offset NOT BETWEEN 0 AND 10000 OR body<>'{}'::jsonb THEN
    RAISE EXCEPTION 'Invalid activity selection' USING ERRCODE='23514';
   END IF;
   WITH events AS (
    SELECT s.actor_id,s.recorded_at,'settings.update'::text AS action,s.fields,s.revision,
      s.revision::text AS tie FROM app.organization_setting_events s WHERE s.tenant_id=target
    UNION ALL
    SELECT m.actor_id,m.recorded_at,'membership.update',
      array_remove(ARRAY[CASE WHEN m.role<>m.previous_role THEN 'role' END,
                         CASE WHEN m.active<>m.previous_active THEN 'active' END],NULL),
      m.version,m.id::text FROM app.tenant_member_changes m WHERE m.tenant_id=target
    UNION ALL
    SELECT i.actor_id,i.recorded_at,'invitation.'||i.action,ARRAY[]::text[],i.revision,i.id::text
     FROM app.organization_invitation_events i WHERE i.tenant_id=target
   ), page AS (
    SELECT * FROM events ORDER BY recorded_at DESC,action,tie LIMIT 26 OFFSET page_offset
   )
   SELECT jsonb_build_object('tenant_id',target,
     'items',COALESCE((SELECT jsonb_agg(to_jsonb(e)-'tie' ORDER BY e.recorded_at DESC,e.action,e.tie)
       FROM (SELECT * FROM page ORDER BY recorded_at DESC,action,tie LIMIT 25) e),'[]'::jsonb),
     'next_offset',CASE WHEN (SELECT count(*) FROM page)>25 AND page_offset<=9975 THEN page_offset+25 END)
    INTO result;
   RETURN result;
 END IF;
 SELECT r.generation INTO generation_id FROM app.dashboard_recovery r WHERE r.singleton FOR SHARE;
 IF generation_id IS NULL THEN RAISE EXCEPTION 'Unavailable' USING ERRCODE='42501';END IF;
 stamp=concat_ws('|','private-settings-v1',target,actor,p->>'tenant_version',p->>'membership_version',generation_id);
 IF body='{}'::jsonb THEN
  SELECT * INTO config FROM app.tenant_settings WHERE tenant_id=target FOR SHARE;
 ELSE
  SELECT * INTO config FROM app.tenant_settings WHERE tenant_id=target FOR UPDATE;
 END IF;
 IF config.tenant_id IS NULL THEN RAISE EXCEPTION 'Unavailable' USING ERRCODE='42501';END IF;
 IF body<>'{}'::jsonb THEN
  name_value=body->>'display_name';logo=body->>'logo_asset';
  IF body-ARRAY['expected_version','proof','display_name','logo_asset']<>'{}'::jsonb
   OR jsonb_typeof(body->'display_name') IS DISTINCT FROM 'string'
   OR length(name_value) NOT BETWEEN 1 AND 100 OR name_value<>btrim(name_value)
   OR name_value~'[^[:alnum:] &''’.,()-]' OR name_value!~'[[:alnum:]]'
   OR name_value~'[[:alnum:]][.][[:alnum:]]'
   OR NOT (body ? 'logo_asset') OR (logo IS NOT NULL AND logo<>'orbit')
   OR jsonb_typeof(body->'expected_version') IS DISTINCT FROM 'number'
   OR body->>'expected_version'!~'^[1-9][0-9]{0,9}$'
   OR jsonb_typeof(body->'proof') IS DISTINCT FROM 'string'
  THEN RAISE EXCEPTION 'Unsupported settings' USING ERRCODE='23514';END IF;
  tag=encode(sha256(convert_to(stamp||'|'||config.version::text,'UTF8')),'hex');
  IF body->>'proof' IS DISTINCT FROM tag OR body->'expected_version' IS DISTINCT FROM to_jsonb(config.version)
  THEN RAISE EXCEPTION 'Settings changed' USING ERRCODE='40001';END IF;
  IF name_value IS DISTINCT FROM config.display_name THEN changed=array_append(changed,'display_name');END IF;
  IF logo IS DISTINCT FROM config.logo_asset THEN changed=array_append(changed,'logo_asset');END IF;
  IF cardinality(changed)>0 THEN
    UPDATE app.tenant_settings SET display_name=name_value,logo_asset=logo
     WHERE tenant_id=target RETURNING * INTO config;
    INSERT INTO app.organization_setting_events(tenant_id,actor_id,revision,fields)
     VALUES(target,actor,config.version,changed);
  END IF;
 END IF;
 RETURN jsonb_build_object('tenant_id',target,'settings_version',config.version,
   'display_name',config.display_name,'logo_asset',config.logo_asset,
   'proof',encode(sha256(convert_to(stamp||'|'||config.version::text,'UTF8')),'hex'));
END $$;
REVOKE ALL ON FUNCTION app.organization_admin(jsonb,integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.organization_admin(jsonb,integer) TO fincopilot_app;
"""
