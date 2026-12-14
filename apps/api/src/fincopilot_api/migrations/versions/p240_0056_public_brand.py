"""Separate published tenant entry and policy from protected settings and access."""

from alembic import op

revision = "p240_0056"
down_revision = "p225_0055"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    for table in ("public_brand_publications", "public_brand_heads"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    for signature in (
        "public_brand_contrast(text,text)",
        "public_brand_validate(jsonb)",
        "public_brand_method(text)",
        "public_brand_immutable()",
        "public_brand_read(text)",
        "public_brand_manage_read(uuid)",
        "public_brand_publish(uuid,integer,uuid,boolean,jsonb)",
        "public_brand_auth_resolve(text,text,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    for signature in (
        "public_brand_read(text)",
        "public_brand_manage_read(uuid)",
        "public_brand_publish(uuid,integer,uuid,boolean,jsonb)",
        "public_brand_auth_resolve(text,text,text)",
    ):
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Preserve publication history; use forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.public_brand_publications(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 revision integer NOT NULL CHECK(revision>0), expected_revision integer NOT NULL CHECK(expected_revision>=0),
 request_id uuid NOT NULL, published boolean NOT NULL, payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 actor_id uuid NOT NULL, management_grant_id uuid NOT NULL, management_revision integer NOT NULL CHECK(management_revision>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,revision), UNIQUE(tenant_id,request_id), CHECK(revision::bigint=expected_revision::bigint+1)
);
CREATE TABLE app.public_brand_heads(
 tenant_id uuid PRIMARY KEY REFERENCES app.tenants(id) ON DELETE CASCADE,
 revision integer NOT NULL CHECK(revision>0),
 FOREIGN KEY(tenant_id,revision) REFERENCES app.public_brand_publications(tenant_id,revision) ON DELETE CASCADE
);
CREATE FUNCTION app.public_brand_immutable() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN RAISE EXCEPTION 'Immutable publication revision' USING ERRCODE='23514';END $$;
CREATE TRIGGER public_brand_immutable BEFORE UPDATE ON app.public_brand_publications
 FOR EACH ROW EXECUTE FUNCTION app.public_brand_immutable();
"""

FUNCTIONS = r"""
CREATE FUNCTION app.public_brand_contrast(p_first text,p_second text) RETURNS numeric
 LANGUAGE plpgsql IMMUTABLE SET search_path=pg_catalog,pg_temp AS $$
DECLARE color text;component numeric;light numeric;lights numeric[]='{}';weights numeric[]=ARRAY[0.2126,0.7152,0.0722];i integer;
BEGIN
 FOREACH color IN ARRAY ARRAY[p_first,p_second] LOOP
  IF color IS NULL OR color!~'^#[0-9a-fA-F]{6}$' THEN RAISE EXCEPTION 'Invalid brand color' USING ERRCODE='23514';END IF;
  light=0;
  FOR i IN 0..2 LOOP
   component=get_byte(decode(substring(color FROM 2),'hex'),i)::numeric/255;
   component=CASE WHEN component<=0.04045 THEN component/12.92 ELSE power((component+0.055)/1.055,2.4) END;
   light=light+component*weights[i+1];
  END LOOP;
  lights=array_append(lights,light);
 END LOOP;
 RETURN(greatest(lights[1],lights[2])+0.05)/(least(lights[1],lights[2])+0.05);
END $$;

CREATE FUNCTION app.public_brand_validate(p jsonb) RETURNS void LANGUAGE plpgsql
 IMMUTABLE SET search_path=pg_catalog,pg_temp AS $$
DECLARE key text;method jsonb;
BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>4096
  OR NOT(p ?& ARRAY['display_name','logo_asset','logo_revision','accent_color','canvas_color','text_color','terms_path','privacy_path','support_path','enrollment_mode','allowed_methods'])
  OR(p-ARRAY['display_name','logo_asset','logo_revision','accent_color','canvas_color','text_color','terms_path','privacy_path','support_path','enrollment_mode','allowed_methods'])<>'{}'::jsonb
 THEN RAISE EXCEPTION 'Invalid publication payload' USING ERRCODE='23514';END IF;
 FOREACH key IN ARRAY ARRAY['display_name','logo_asset','accent_color','canvas_color','text_color','terms_path','privacy_path','support_path','enrollment_mode'] LOOP
  IF jsonb_typeof(p->key) IS DISTINCT FROM 'string' THEN RAISE EXCEPTION 'Invalid publication field' USING ERRCODE='23514';END IF;
 END LOOP;
 IF length(p->>'display_name') NOT BETWEEN 1 AND 100 OR btrim(p->>'display_name')=''
  OR p->>'display_name'~'[<>[:cntrl:]]' OR p->>'display_name'~U&'[\200B-\200F\202A-\202E\2060-\206F\FEFF]'
  OR p->>'logo_asset'<>'orbit' OR p->>'terms_path'<>'/terms' OR p->>'privacy_path'<>'/privacy' OR p->>'support_path'<>'/support'
  OR jsonb_typeof(p->'logo_revision') IS DISTINCT FROM 'number' OR p->>'logo_revision' IS DISTINCT FROM '1'
  OR p->>'enrollment_mode' NOT IN('closed','invite_only','approval_required','open_customer')
  OR jsonb_typeof(p->'allowed_methods') IS DISTINCT FROM 'array'
 THEN RAISE EXCEPTION 'Invalid publication values' USING ERRCODE='23514';END IF;
 IF jsonb_array_length(p->'allowed_methods') NOT BETWEEN 1 AND 6
  OR(SELECT count(DISTINCT value) FROM jsonb_array_elements(p->'allowed_methods'))<>jsonb_array_length(p->'allowed_methods')
 THEN RAISE EXCEPTION 'Invalid publication methods' USING ERRCODE='23514';END IF;
 FOR method IN SELECT value FROM jsonb_array_elements(p->'allowed_methods') LOOP
  IF jsonb_typeof(method) IS DISTINCT FROM 'string' OR method#>>'{}' NOT IN('username_password','email_password','phone','google','apple','facebook')
  THEN RAISE EXCEPTION 'Unknown publication method' USING ERRCODE='23514';END IF;
 END LOOP;
 IF app.public_brand_contrast(p->>'text_color',p->>'canvas_color')<4.5
  OR app.public_brand_contrast(p->>'accent_color',p->>'canvas_color')<4.5
 THEN RAISE EXCEPTION 'Unreadable public brand' USING ERRCODE='23514';END IF;
END $$;

CREATE FUNCTION app.public_brand_method(p_method text) RETURNS jsonb LANGUAGE sql IMMUTABLE
 SET search_path=pg_catalog,pg_temp AS $$
 SELECT jsonb_build_object('method',p_method,'level','L1','state',CASE p_method
  WHEN 'username_password' THEN 'verified' WHEN 'email_password' THEN 'compatibility_unverified' ELSE 'not_configured' END)
$$;

CREATE FUNCTION app.public_brand_read(p_slug text) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.public_brand_publications;t app.tenants;methods jsonb;
BEGIN
 PERFORM app.platform_management_environment();
 IF p_slug IS NULL OR p_slug!~'^[a-z][a-z0-9-]{0,62}$' THEN RAISE EXCEPTION 'Invalid entry' USING ERRCODE='23514';END IF;
 SELECT * INTO t FROM app.tenants WHERE slug=p_slug AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Public entry unavailable' USING ERRCODE='42501';END IF;
 SELECT publication.* INTO p FROM app.public_brand_heads h JOIN app.public_brand_publications publication
  ON(publication.tenant_id,publication.revision)=(h.tenant_id,h.revision) WHERE h.tenant_id=t.id AND publication.published FOR SHARE OF h;
 IF NOT FOUND THEN RAISE EXCEPTION 'Public entry unavailable' USING ERRCODE='42501';END IF;
 PERFORM app.public_brand_validate(p.payload);
 SELECT jsonb_agg(app.public_brand_method(value) ORDER BY ordinal) INTO methods
  FROM jsonb_array_elements_text(p.payload->'allowed_methods') WITH ORDINALITY entries(value,ordinal);
 RETURN(p.payload-'allowed_methods')||jsonb_build_object('slug',t.slug,'revision',p.revision,'policy_revision',p.revision,'methods',methods);
END $$;

CREATE FUNCTION app.public_brand_manage_read(p_tenant uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.public_brand_publications;
BEGIN
 PERFORM app.platform_management_context(jsonb_build_object('capability','configuration_publish','scope_kind','tenant','tenant_id',p_tenant));
 SELECT publication.* INTO p FROM app.public_brand_heads h JOIN app.public_brand_publications publication
  ON(publication.tenant_id,publication.revision)=(h.tenant_id,h.revision) WHERE h.tenant_id=p_tenant;
 IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM app.public_brand_validate(p.payload);
 RETURN jsonb_build_object('tenant_id',p.tenant_id,'revision',p.revision,'policy_revision',p.revision,'published',p.published,'payload',p.payload);
END $$;

CREATE FUNCTION app.public_brand_publish(p_tenant uuid,p_expected integer,p_request uuid,p_published boolean,p_payload jsonb)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb;prior app.public_brand_publications;head integer;next_revision integer;
BEGIN
 proof=app.platform_management_context(jsonb_build_object('capability','configuration_publish','scope_kind','tenant','tenant_id',p_tenant));
 IF p_expected IS NULL OR p_expected NOT BETWEEN 0 AND 2147483646 OR p_request IS NULL OR p_published IS NULL
 THEN RAISE EXCEPTION 'Invalid publication request' USING ERRCODE='23514';END IF;
 PERFORM app.public_brand_validate(p_payload);
 PERFORM pg_advisory_xact_lock(hashtextextended('public-brand:'||p_tenant::text,0));
 SELECT * INTO prior FROM app.public_brand_publications WHERE tenant_id=p_tenant AND request_id=p_request;
 IF FOUND THEN
  IF prior.actor_id<>app.tenant_actor_id() OR prior.expected_revision<>p_expected OR prior.published<>p_published OR prior.payload<>p_payload
  THEN RAISE EXCEPTION 'Publication request changed' USING ERRCODE='40001';END IF;
  RETURN jsonb_build_object('tenant_id',prior.tenant_id,'revision',prior.revision,'policy_revision',prior.revision,'published',prior.published,'payload',prior.payload);
 END IF;
 SELECT revision INTO head FROM app.public_brand_heads WHERE tenant_id=p_tenant FOR UPDATE;
 IF coalesce(head,0)<>p_expected THEN RAISE EXCEPTION 'Publication revision changed' USING ERRCODE='40001';END IF;
 next_revision=p_expected+1;
 INSERT INTO app.public_brand_publications(tenant_id,revision,expected_revision,request_id,published,payload,actor_id,management_grant_id,management_revision)
  VALUES(p_tenant,next_revision,p_expected,p_request,p_published,p_payload,app.tenant_actor_id(),(proof->>'grant_id')::uuid,(proof->>'revision')::integer);
 INSERT INTO app.public_brand_heads(tenant_id,revision) VALUES(p_tenant,next_revision)
  ON CONFLICT(tenant_id) DO UPDATE SET revision=EXCLUDED.revision;
 RETURN jsonb_build_object('tenant_id',p_tenant,'revision',next_revision,'policy_revision',next_revision,'published',p_published,'payload',p_payload);
END $$;

CREATE FUNCTION app.public_brand_auth_resolve(p_slug text,p_method text,p_purpose text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.tenants;p app.public_brand_publications;
BEGIN
 PERFORM app.platform_management_environment();
 IF p_slug IS NULL OR p_slug!~'^[a-z][a-z0-9-]{0,62}$' OR p_purpose IS NULL OR p_purpose NOT IN('login','register')
 THEN RAISE EXCEPTION 'Invalid authentication entry' USING ERRCODE='23514';END IF;
 SELECT * INTO t FROM app.tenants WHERE slug=p_slug AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Authentication entry unavailable' USING ERRCODE='42501';END IF;
 SELECT publication.* INTO p FROM app.public_brand_heads h JOIN app.public_brand_publications publication
  ON(publication.tenant_id,publication.revision)=(h.tenant_id,h.revision) WHERE h.tenant_id=t.id AND publication.published FOR SHARE OF h;
 IF NOT FOUND THEN RAISE EXCEPTION 'Authentication entry unavailable' USING ERRCODE='42501';END IF;
 PERFORM app.public_brand_validate(p.payload);
 IF p_method IS DISTINCT FROM 'username_password' OR NOT(p.payload->'allowed_methods' ? p_method)
  OR(p_purpose='register' AND p.payload->>'enrollment_mode'='closed')
 THEN RAISE EXCEPTION 'Authentication method unavailable' USING ERRCODE='42501';END IF;
 RETURN jsonb_build_object('slug',t.slug,'tenant_id',t.id,'tenant_version',t.version,
  'publication_revision',p.revision,'policy_revision',p.revision,'enrollment_mode',p.payload->>'enrollment_mode','method',p_method,'purpose',p_purpose);
END $$;
"""
