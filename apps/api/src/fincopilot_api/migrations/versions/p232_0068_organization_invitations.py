"""Private, purpose-specific tenant_user invitations on the disposable issuer."""

from alembic import op

revision = "p232_0068"
down_revision = "p234_0067"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in ("organization_invitations", "organization_invitation_events"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY invitation_owner ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    op.execute(VIEW)
    op.execute(MANAGE)
    op.execute(RECIPIENT)
    op.execute(
        "REVOKE ALL ON FUNCTION app.organization_invitation_view(app.organization_invitations) FROM PUBLIC,fincopilot_app"
    )
    for fn in ("organization_invitation_manage", "organization_invitation_recipient"):
        op.execute(f"REVOKE ALL ON FUNCTION app.{fn}(jsonb) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{fn}(jsonb) TO fincopilot_app")
    op.execute(RECOVERY)


def downgrade() -> None:
    raise RuntimeError(
        "Preserve isolated invitation receipts with forward repair or protected recovery"
    )


SCHEMA = r"""
CREATE TABLE app.organization_invitations(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 tenant_version integer NOT NULL,issuer_id uuid NOT NULL REFERENCES app.users(id),
 issuer_version integer NOT NULL,recipient bytea NOT NULL CHECK(octet_length(recipient)=32),
 state text NOT NULL CHECK(state IN ('pending','cancelled','accepted','invalidated')),
 revision integer NOT NULL CHECK(revision>0),
 issued_at timestamptz NOT NULL,expires_at timestamptz NOT NULL,
 nonce text,digest text,
 CHECK ((state='pending' AND nonce IS NOT NULL AND digest IS NOT NULL
         AND nonce~'^[0-9a-f]{64}$' AND digest~'^[0-9a-f]{64}$')
     OR (state<>'pending' AND nonce IS NULL AND digest IS NULL))
);
CREATE UNIQUE INDEX organization_pending ON app.organization_invitations(tenant_id,recipient) WHERE state='pending';
CREATE INDEX organization_recent ON app.organization_invitations(tenant_id,issued_at DESC,id);
CREATE TABLE app.organization_invitation_events(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 invitation_id uuid NOT NULL REFERENCES app.organization_invitations(id) ON DELETE CASCADE,
 actor_id uuid NOT NULL REFERENCES app.users(id),
 action text NOT NULL CHECK(action IN ('issue','resend','cancel','accept')),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 revision integer NOT NULL,request_id uuid,fingerprint bytea,
 UNIQUE(tenant_id,request_id),UNIQUE(invitation_id,revision)
);
CREATE INDEX organization_issue_budget ON app.organization_invitation_events(tenant_id,recorded_at);
CREATE TRIGGER invitation_immutable BEFORE UPDATE ON app.organization_invitation_events
 FOR EACH ROW EXECUTE FUNCTION app.public_brand_immutable();
"""

VIEW = r"""
CREATE FUNCTION app.organization_invitation_view(i app.organization_invitations) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE disposition text=i.state;
BEGIN
 IF disposition='pending' THEN
  IF i.expires_at<=clock_timestamp() THEN disposition='expired';
  ELSIF NOT EXISTS(SELECT FROM app.tenant_memberships m JOIN app.tenants t ON t.id=m.tenant_id
   WHERE m.tenant_id=i.tenant_id AND t.version=i.tenant_version AND t.status='active'
   AND m.user_id=i.issuer_id AND m.version=i.issuer_version AND m.role='tenant_admin' AND m.status='active')
  THEN disposition='invalidated';END IF;
 END IF;
 RETURN jsonb_build_object('tenant_id',i.tenant_id,'invitation_id',i.id,'status',disposition,
  'revision',i.revision,'expires_at',i.expires_at,'can_resend',
  disposition='pending' AND app.tenant_actor_id()=i.issuer_id AND i.issued_at<=clock_timestamp()-interval '60 seconds');
END $$;
"""

MANAGE = r"""
CREATE FUNCTION app.organization_invitation_manage(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE target uuid=app.current_tenant_id(); actor uuid=app.tenant_actor_id(); act text=p->>'action';
 base text[]=ARRAY['action','tenant_version','membership_version']; extra text[]; item app.organization_invitations;
 prior app.organization_invitation_events; req uuid; fingerprint_value bytea; recipient_hash bytea;
 at_time timestamptz; result jsonb;
BEGIN
 PERFORM app.operations_environment();
 PERFORM app.tenant_members_context(p);
 IF act IS NULL OR NOT(p ?& base) THEN RAISE EXCEPTION 'Invalid invitation' USING ERRCODE='23514';END IF;
 IF act='list' AND p-base='{}'::jsonb THEN
  SELECT COALESCE(jsonb_agg(app.organization_invitation_view(q.i) ORDER BY (q.i).issued_at DESC,(q.i).id),'[]')
  INTO result FROM (SELECT i FROM app.organization_invitations i
   WHERE tenant_id=target ORDER BY i.issued_at DESC,i.id LIMIT 50) q;
  RETURN jsonb_build_object('tenant_id',target,'items',result);
 END IF;
 extra=CASE act WHEN 'issue' THEN ARRAY['request_id','recipient_subject','nonce','digest']
  WHEN 'resend' THEN ARRAY['request_id','invitation_id','expected_revision','nonce','digest']
  WHEN 'cancel' THEN ARRAY['request_id','invitation_id','expected_revision'] END;
 IF extra IS NULL OR NOT(p ?& extra) OR p-base-extra<>'{}'::jsonb
   OR jsonb_typeof(p->'request_id') IS DISTINCT FROM 'string'
   OR (act='issue' AND (jsonb_typeof(p->'recipient_subject') IS DISTINCT FROM 'string'
      OR p->>'recipient_subject'!~'^[!-~]{1,255}$'))
   OR (act<>'issue' AND (jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
      OR jsonb_typeof(p->'invitation_id') IS DISTINCT FROM 'string'))
   OR (act<>'cancel' AND (jsonb_typeof(p->'nonce') IS DISTINCT FROM 'string'
      OR jsonb_typeof(p->'digest') IS DISTINCT FROM 'string'))
 THEN RAISE EXCEPTION 'Invalid invitation' USING ERRCODE='23514';END IF;
 req=(p->>'request_id')::uuid;
 fingerprint_value=sha256(convert_to((p-'nonce'-'digest')::text,'UTF8'));
 PERFORM pg_advisory_xact_lock(hashtextextended('membership-invitation:'||target::text,0));
 SELECT * INTO prior FROM app.organization_invitation_events WHERE tenant_id=target AND request_id=req;
 IF FOUND THEN
  SELECT * INTO item FROM app.organization_invitations WHERE tenant_id=target AND id=prior.invitation_id;
  IF NOT FOUND OR prior.actor_id<>actor OR prior.fingerprint<>fingerprint_value OR prior.revision<>item.revision
  THEN RAISE EXCEPTION 'Invitation changed' USING ERRCODE='40001';END IF;
  RETURN app.organization_invitation_view(item);
 END IF;
 at_time=clock_timestamp();
 IF act<>'cancel' AND (SELECT count(*) FROM app.organization_invitation_events e WHERE e.tenant_id=target
     AND e.action IN ('issue','resend') AND e.recorded_at>at_time-interval '24 hours')>=20
 THEN RAISE EXCEPTION 'Invitation budget exhausted' USING ERRCODE='P0429';END IF;
 IF act='issue' THEN
  -- Do not resolve or reveal whether a principal exists. Only the verified issuer
  -- inbox can present a matching subject, and acceptance never overwrites membership.
  recipient_hash=sha256(convert_to(target::text||'/'||(p->>'recipient_subject'),'UTF8'));
  UPDATE app.organization_invitations i SET state='invalidated',nonce=NULL,digest=NULL
   WHERE i.tenant_id=target AND i.recipient=recipient_hash AND i.state='pending'
    AND app.organization_invitation_view(i)->>'status'<>'pending';
  INSERT INTO app.organization_invitations(tenant_id,tenant_version,issuer_id,issuer_version,recipient,
   state,revision,issued_at,expires_at,nonce,digest)
   VALUES(target,(p->>'tenant_version')::integer,actor,(p->>'membership_version')::integer,recipient_hash,
    'pending',1,at_time,at_time+interval '24 hours',p->>'nonce',p->>'digest') RETURNING * INTO item;
 ELSE
  SELECT * INTO item FROM app.organization_invitations WHERE tenant_id=target AND id=(p->>'invitation_id')::uuid FOR UPDATE;
  IF NOT FOUND OR (act='resend' AND item.issuer_id<>actor)
  THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501'; END IF;
  IF app.organization_invitation_view(item)->>'status'<>'pending'
   OR p->'expected_revision'<>to_jsonb(item.revision)
  THEN RAISE EXCEPTION 'Invitation changed' USING ERRCODE='40001';END IF;
  IF act='resend' AND item.issued_at>at_time-interval '60 seconds'
  THEN RAISE EXCEPTION 'Invitation cooldown' USING ERRCODE='P0429';END IF;
  UPDATE app.organization_invitations SET state=CASE WHEN act='cancel' THEN 'cancelled' ELSE 'pending' END,
   nonce=p->>'nonce',digest=p->>'digest',revision=revision+1,
   issued_at=CASE WHEN act='resend' THEN at_time ELSE issued_at END,
   expires_at=CASE WHEN act='resend' THEN at_time+interval '24 hours' ELSE expires_at END
   WHERE id=item.id RETURNING * INTO item;
 END IF;
 INSERT INTO app.organization_invitation_events(tenant_id,invitation_id,actor_id,action,revision,request_id,fingerprint)
 VALUES(target,item.id,actor,act,item.revision,req,fingerprint_value);
 RETURN app.organization_invitation_view(item);
END $$;
"""

RECIPIENT = r"""
CREATE FUNCTION app.organization_invitation_recipient(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE actor uuid=app.tenant_actor_id(); subject text; target uuid; item app.organization_invitations;
 result jsonb; current_version integer; previous_tenant text;
BEGIN
 PERFORM app.operations_environment();
 IF session_user<>'fincopilot_app' OR actor IS NULL
 THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 SELECT oidc_subject INTO subject FROM app.users WHERE id=actor
  AND oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject~'^[!-~]{1,255}$' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 IF p='{}'::jsonb THEN
  SELECT COALESCE(jsonb_agg(q.payload ORDER BY q.issued_at DESC,q.id),'[]') INTO result FROM (
   SELECT i.issued_at,i.id,jsonb_build_object('tenant_id',i.tenant_id,'invitation_id',i.id,
     'display_name',t.display_name,'expires_at',i.expires_at,'nonce',i.nonce) payload
    FROM app.tenants t JOIN app.organization_invitations i ON i.tenant_id=t.id
     AND i.recipient=sha256(convert_to(t.id::text||'/'||subject,'UTF8'))
    JOIN app.tenant_memberships m ON m.tenant_id=i.tenant_id AND m.user_id=i.issuer_id
     AND m.status='active' AND m.role='tenant_admin' AND m.version=i.issuer_version
    WHERE i.state='pending' AND t.status='active' AND i.tenant_version=t.version AND i.expires_at>clock_timestamp()
     AND NOT EXISTS(SELECT FROM app.tenant_memberships self WHERE self.tenant_id=t.id AND self.user_id=actor)
    ORDER BY i.issued_at DESC,i.id LIMIT 50 FOR SHARE OF t,i,m
  ) q;
  RETURN jsonb_build_object('items',result);
 END IF;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR p-'tenant_id'-'invitation_id'-'digest'<>'{}'::jsonb
  OR jsonb_typeof(p->'tenant_id') IS DISTINCT FROM 'string' OR jsonb_typeof(p->'invitation_id') IS DISTINCT FROM 'string'
  OR jsonb_typeof(p->'digest') IS DISTINCT FROM 'string'
 THEN RAISE EXCEPTION 'Invalid invitation' USING ERRCODE='23514';END IF;
 target=(p->>'tenant_id')::uuid;
 SELECT version INTO current_version FROM app.tenants WHERE id=target AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('membership-invitation:'||target::text,0));
 SELECT * INTO item FROM app.organization_invitations i
  WHERE i.id=(p->>'invitation_id')::uuid AND i.tenant_id=target AND i.tenant_version=current_version
    AND i.recipient=sha256(convert_to(target::text||'/'||subject,'UTF8'))
    AND i.state='pending' AND i.digest=p->>'digest' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 PERFORM 1 FROM app.tenant_memberships m WHERE m.tenant_id=target AND m.user_id=item.issuer_id
  AND m.status='active' AND m.role='tenant_admin' AND m.version=item.issuer_version FOR SHARE;
 IF NOT FOUND OR item.expires_at<=clock_timestamp()
   OR EXISTS(SELECT FROM app.tenant_memberships WHERE tenant_id=target AND user_id=actor)
 THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 -- The authenticated actor and exact tenant are required by the ordinary
 -- privacy audit on membership creation. Restore the caller's prior selector.
 previous_tenant=current_setting('fincopilot.tenant_id',true);
 PERFORM set_config('fincopilot.tenant_id',target::text,true);
 INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(target,actor,'tenant_user');
 PERFORM set_config('fincopilot.tenant_id',COALESCE(previous_tenant,''),true);
 UPDATE app.organization_invitations SET state='accepted',revision=revision+1,nonce=NULL,digest=NULL
  WHERE id=item.id AND expires_at>clock_timestamp();
 IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 INSERT INTO app.organization_invitation_events(tenant_id,invitation_id,actor_id,action,revision)
  VALUES(target,item.id,actor,'accept',item.revision+1);
 RETURN jsonb_build_object('tenant_id',target);
END $$;
"""

RECOVERY = r"""
ALTER FUNCTION app.platform_management_restore_quarantine() RENAME TO invitation_prior_quarantine;
REVOKE ALL ON FUNCTION app.invitation_prior_quarantine() FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.platform_management_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM app.invitation_prior_quarantine();
 UPDATE app.organization_invitations SET state='invalidated',nonce=NULL,digest=NULL
  WHERE state='pending';
END $$;
REVOKE ALL ON FUNCTION app.platform_management_restore_quarantine() FROM PUBLIC,fincopilot_app;
GRANT EXECUTE ON FUNCTION app.platform_management_restore_quarantine() TO fincopilot_migrator;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_admin') THEN
 REVOKE ALL ON FUNCTION app.invitation_prior_quarantine() FROM fincopilot_admin;
 GRANT EXECUTE ON FUNCTION app.platform_management_restore_quarantine() TO fincopilot_admin;
END IF; END $$;
"""
