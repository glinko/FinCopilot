"""Owner-only local manual sources; bounded imports never relabel provider facts."""

from alembic import op
from fincopilot_api.migrations.versions.p118_0026_events import PROOF
from fincopilot_api.migrations.versions.p121_0030_privacy import REQUESTS

revision = "p123_0032"
down_revision = "p124_0031"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(WRITERS)
    op.execute(ADAPTERS)
    # Reuse the frozen complete privacy writers, changing only the local-source
    # external-obligation predicate. Token/Profile obligations stay untouched.
    for name in ("privacy_request", "privacy_replay_intent"):
        start = REQUESTS.index("CREATE FUNCTION app." + name + "(")
        end = REQUESTS.index("END $$;", start) + len("END $$;")
        function = REQUESTS[start:end]
        assert function.count("n.provider<>'mock'") == 1
        op.execute(
            function.replace("CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1).replace(
                "n.provider<>'mock'", "n.provider NOT IN ('mock','manual')"
            )
        )
    # Keep the accepted complete event proof/locks; only admit a local manual
    # source without an external Profile. Every Owner/consent/root check remains.
    old = "n.provider<>'mock' AND provider_roots='[]'::jsonb"
    assert PROOF.count(old) == 1
    op.execute(
        PROOF.replace(
            "CREATE FUNCTION app.event_proof", "CREATE OR REPLACE FUNCTION app.event_proof"
        ).replace(old, "n.provider NOT IN ('mock','manual') AND provider_roots='[]'::jsonb")
    )
    for table in ("manual_import_batches", "manual_import_rows"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    for signature in (
        "manual_require(uuid)",
        "manual_preview_proof(uuid)",
        "manual_account_create(uuid,uuid,jsonb)",
        "manual_batch_existing(uuid,uuid,text)",
        "manual_candidates(uuid,text,date,bigint,text)",
        "manual_import_row(uuid,uuid,integer,text,text,jsonb)",
        "manual_import_complete(uuid,uuid,text,integer,integer,uuid[],jsonb)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError(
        "Manual source history requires reviewed forward repair; never relabel imported facts"
    )


SCHEMA = r"""
ALTER TABLE app.provider_namespaces DROP CONSTRAINT account_namespace_environment;
ALTER TABLE app.provider_namespaces ADD CONSTRAINT account_namespace_environment CHECK(
 (provider IN ('mock','manual') AND environment='synthetic') OR(provider='quiltt' AND environment='sandbox'));
ALTER TABLE app.connections DROP CONSTRAINT connections_provider_check;
ALTER TABLE app.connections ADD CONSTRAINT connections_provider_check CHECK(provider IN('mock','quiltt','manual'));
ALTER TABLE app.accounts DROP CONSTRAINT accounts_provider_check;
ALTER TABLE app.accounts ADD CONSTRAINT accounts_provider_check CHECK(provider IN('mock','quiltt','manual'));
ALTER TABLE app.transactions DROP CONSTRAINT transactions_provider_check;
ALTER TABLE app.transactions ADD CONSTRAINT transactions_provider_check CHECK(provider IN('mock','quiltt','manual'));
CREATE TABLE app.manual_import_batches(
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,account_id uuid NOT NULL,request_id uuid NOT NULL,
 actor_id uuid NOT NULL,input_digest text NOT NULL CHECK(input_digest~'^[a-f0-9]{64}$'),
 receipt jsonb NOT NULL CHECK(octet_length(receipt::text)<16384),recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 review jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(review)='object' AND octet_length(review::text)<2048),
 PRIMARY KEY(tenant_id,account_id,request_id),
 FOREIGN KEY(tenant_id,workspace_id,account_id) REFERENCES app.accounts(tenant_id,source_workspace_id,id) ON DELETE CASCADE
);
CREATE TABLE app.manual_import_rows(
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,account_id uuid NOT NULL,transaction_id uuid NOT NULL,
 source_hash text CHECK(source_hash~'^[a-f0-9]{64}$'),source_digest text NOT NULL CHECK(source_digest~'^[a-f0-9]{64}$'),
 request_id uuid NOT NULL,position integer NOT NULL CHECK(position BETWEEN 1 AND 100),
 source_kind text NOT NULL DEFAULT 'manual_csv' CHECK(source_kind='manual_csv'),
 PRIMARY KEY(tenant_id,transaction_id),UNIQUE(tenant_id,account_id,source_hash),
 FOREIGN KEY(tenant_id,workspace_id,account_id,transaction_id) REFERENCES app.transactions(tenant_id,source_workspace_id,account_id,id) ON DELETE CASCADE
);
CREATE INDEX manual_rows_account ON app.manual_import_rows(tenant_id,account_id,request_id,position);
"""

WRITERS = r"""
CREATE FUNCTION app.manual_require(p_account uuid) RETURNS app.accounts
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;BEGIN
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN RAISE EXCEPTION 'Manual source unavailable' USING ERRCODE='42501';END IF;
 SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account AND provider='manual';
 IF NOT FOUND THEN RAISE EXCEPTION 'Manual source unavailable' USING ERRCODE='42501';END IF;
 PERFORM app.finance_require_owner(a.source_workspace_id);
 PERFORM app.privacy_require_consent(a.source_workspace_id,'financial_data');
 SELECT * INTO a FROM app.accounts WHERE tenant_id=a.tenant_id AND id=a.id FOR SHARE;
 PERFORM app.finance_require_namespace((SELECT provider_namespace_id FROM app.connections WHERE tenant_id=a.tenant_id AND id=a.connection_id));
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||a.tenant_id::text,0));
 PERFORM pg_advisory_xact_lock(hashtextextended('manual-source:'||a.id::text,0));
 RETURN a;
END $$;
CREATE FUNCTION app.manual_preview_proof(p_account uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;BEGIN a=app.manual_require(p_account);RETURN app.privacy_owner_proof(a.tenant_id,app.tenant_actor_id(),a.source_workspace_id,true);END $$;
CREATE FUNCTION app.manual_account_create(p_workspace uuid,p_request uuid,p_data jsonb) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE ns uuid;c uuid;BEGIN
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') OR p_request IS NULL THEN RAISE EXCEPTION 'Manual source unavailable' USING ERRCODE='42501';END IF;
 PERFORM app.finance_require_owner(p_workspace);PERFORM app.privacy_require_consent(p_workspace,'financial_data');
 INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref)
 VALUES(gen_random_uuid(),app.current_tenant_id(),'manual','synthetic','local_manual_v1') ON CONFLICT(tenant_id,provider,environment,configuration_ref) DO NOTHING;
 SELECT id INTO ns FROM app.provider_namespaces WHERE tenant_id=app.current_tenant_id() AND provider='manual' AND environment='synthetic' AND configuration_ref='local_manual_v1' AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Manual namespace unavailable' USING ERRCODE='42501';END IF;
 INSERT INTO app.connections(tenant_id,provider_namespace_id,workspace_id,provider,namespace,external_id)
 VALUES(app.current_tenant_id(),ns,p_workspace,'manual',app.tenant_actor_id(),'manual:'||p_workspace)
 ON CONFLICT(tenant_id,provider_namespace_id,provider,namespace,external_id) DO NOTHING;
 SELECT id INTO c FROM app.connections WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace AND provider_namespace_id=ns AND provider='manual' AND namespace=app.tenant_actor_id() AND external_id='manual:'||p_workspace FOR SHARE;
 IF c IS NULL THEN RAISE EXCEPTION 'Manual connection unavailable' USING ERRCODE='42501';END IF;
 -- Only this explicit manual guard may reuse the provider-neutral pre-P106
 -- insert. The public Mock acquisition writer and its provider fence stay intact.
 RETURN app.finance_account_mock(p_workspace,c,p_data||jsonb_build_object('external_id',p_request::text));
END $$;
CREATE FUNCTION app.manual_batch_existing(p_account uuid,p_request uuid,p_digest text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;b app.manual_import_batches;BEGIN
 a=app.manual_require(p_account);
 SELECT * INTO b FROM app.manual_import_batches WHERE tenant_id=a.tenant_id AND account_id=a.id AND request_id=p_request;
 IF NOT FOUND THEN RETURN NULL;END IF;
 IF b.actor_id<>app.tenant_actor_id() OR b.input_digest IS DISTINCT FROM p_digest THEN RAISE EXCEPTION 'Manual request conflict' USING ERRCODE='40001';END IF;
 RETURN b.receipt;
END $$;
CREATE FUNCTION app.manual_candidates(p_account uuid,p_hash text,p_date date,p_amount bigint,p_description text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;existing app.manual_import_rows;matches jsonb;BEGIN
 a=app.manual_require(p_account);
 SELECT * INTO existing FROM app.manual_import_rows WHERE tenant_id=a.tenant_id AND account_id=a.id AND source_hash=p_hash;
 SELECT coalesce(jsonb_agg(id),'[]') INTO matches FROM(SELECT t.id FROM app.transactions t
 JOIN app.transaction_versions v ON(v.tenant_id,v.transaction_id,v.revision)=(t.tenant_id,t.id,t.source_revision)
 WHERE t.tenant_id=a.tenant_id AND t.source_workspace_id=a.source_workspace_id AND v.transaction_date=p_date
 AND v.amount_minor=p_amount AND v.currency=a.currency AND v.merchant_name=p_description AND v.status='posted'
 AND NOT EXISTS(SELECT 1 FROM app.reconciliation_transaction_links l WHERE l.tenant_id=t.tenant_id AND l.transaction_id=t.id)
 ORDER BY t.id LIMIT 6) found;
 RETURN jsonb_build_object('transaction_id',existing.transaction_id,'source_digest',existing.source_digest,'candidates',matches);
END $$;
CREATE FUNCTION app.manual_import_row(p_account uuid,p_request uuid,p_position integer,p_hash text,p_digest text,p_facts jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;r app.manual_import_rows;tx uuid;external text;BEGIN
 a=app.manual_require(p_account);
 IF p_request IS NULL OR p_position IS NULL OR p_position NOT BETWEEN 1 AND 100 OR p_digest IS NULL OR p_digest!~'^[a-f0-9]{64}$' OR(p_hash IS NOT NULL AND p_hash!~'^[a-f0-9]{64}$') OR p_facts IS NULL OR p_facts->>'status' IS DISTINCT FROM 'posted' THEN RAISE EXCEPTION 'Invalid manual row' USING ERRCODE='23514';END IF;
 SELECT * INTO r FROM app.manual_import_rows WHERE tenant_id=a.tenant_id AND account_id=a.id AND source_hash=p_hash;
 IF FOUND THEN
  IF r.source_digest IS DISTINCT FROM p_digest THEN RAISE EXCEPTION 'Changed stable manual identity' USING ERRCODE='40001';END IF;
  RETURN jsonb_build_object('id',r.transaction_id,'created',false);
 END IF;
 external=CASE WHEN p_hash IS NULL THEN 'import:'||p_request::text||':'||p_position::text ELSE 'csv:'||p_hash END;
 -- Never call a generic provider acquisition route or update an existing fact.
 IF EXISTS(SELECT 1 FROM app.transactions WHERE tenant_id=a.tenant_id AND account_id=a.id AND external_id=external) THEN RAISE EXCEPTION 'Manual identity conflict' USING ERRCODE='40001';END IF;
 tx=app.finance_import_pre_lifecycle(a.source_workspace_id,a.id,external,0,p_facts);
 INSERT INTO app.manual_import_rows VALUES(a.tenant_id,a.source_workspace_id,a.id,tx,p_hash,p_digest,p_request,p_position,'manual_csv');
 RETURN jsonb_build_object('id',tx,'created',true);
END $$;
CREATE FUNCTION app.manual_import_complete(p_account uuid,p_request uuid,p_digest text,p_created integer,p_unchanged integer,p_transactions uuid[],p_review jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;result jsonb;BEGIN
 a=app.manual_require(p_account);
 IF p_request IS NULL OR p_digest IS NULL OR p_digest!~'^[a-f0-9]{64}$' OR p_created IS NULL OR p_unchanged IS NULL OR p_created<0 OR p_unchanged<0 OR p_created+p_unchanged NOT BETWEEN 1 AND 100 OR p_transactions IS NULL OR cardinality(p_transactions)<>p_created+p_unchanged
 OR EXISTS(SELECT 1 FROM unnest(p_transactions) requested(id) WHERE NOT EXISTS(SELECT 1 FROM app.manual_import_rows r WHERE r.tenant_id=a.tenant_id AND r.account_id=a.id AND r.transaction_id=requested.id))
 OR p_created<>(SELECT count(*) FROM app.manual_import_rows WHERE tenant_id=a.tenant_id AND account_id=a.id AND request_id=p_request)
 OR p_review IS NULL OR jsonb_typeof(p_review)<>'object' OR p_review->>'preview_digest' IS NULL OR p_review->>'preview_digest'!~'^[a-f0-9]{64}$' OR jsonb_typeof(p_review->'acknowledged_rows') IS DISTINCT FROM 'array' OR jsonb_array_length(p_review->'acknowledged_rows')>100
 THEN RAISE EXCEPTION 'Invalid manual receipt' USING ERRCODE='23514';END IF;
 result=jsonb_build_object('tenant_id',a.tenant_id,'account_id',a.id,'request_id',p_request,'created',p_created,'unchanged',p_unchanged,'transactions',p_transactions,'source_kind','manual_csv');
 INSERT INTO app.manual_import_batches(tenant_id,workspace_id,account_id,request_id,actor_id,input_digest,receipt,review)
 VALUES(a.tenant_id,a.source_workspace_id,a.id,p_request,app.tenant_actor_id(),p_digest,result,p_review);
 RETURN result;
END $$;
"""

ADAPTERS = r"""
ALTER FUNCTION app.lifecycle_require_acquisition(uuid) RENAME TO lifecycle_require_acquisition_pre_manual;
REVOKE ALL ON FUNCTION app.lifecycle_require_acquisition_pre_manual(uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.lifecycle_require_acquisition(p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections;BEGIN
 c=app.lifecycle_source(p_id);
 IF c.provider='manual' THEN PERFORM app.finance_require_owner(c.workspace_id);PERFORM app.privacy_require_consent(c.workspace_id,'financial_data');RETURN;END IF;
 PERFORM app.lifecycle_require_acquisition_pre_manual(p_id);
END $$;
REVOKE ALL ON FUNCTION app.lifecycle_require_acquisition(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.lifecycle_require_acquisition(uuid) TO fincopilot_app;
ALTER FUNCTION app.lifecycle_view(uuid) RENAME TO lifecycle_view_pre_manual;
REVOKE ALL ON FUNCTION app.lifecycle_view_pre_manual(uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.lifecycle_view(p_id uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections;BEGIN
 c=app.lifecycle_source(p_id);
 IF c.provider<>'manual' THEN RETURN app.lifecycle_view_pre_manual(p_id);END IF;
 RETURN jsonb_build_object('id',c.id,'tenant_id',c.tenant_id,'workspace_id',c.workspace_id,'provider','manual','environment','synthetic',
 'revision',0,'generation',1,'control','enabled','authorization','unknown','connectivity','unknown','coverage','unknown','enrichment','unknown',
 'provider_observed_at',NULL,'acquisition_enabled',false,'next_action_at',NULL);
END $$;
REVOKE ALL ON FUNCTION app.lifecycle_view(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.lifecycle_view(uuid) TO fincopilot_app;
ALTER FUNCTION app.lifecycle_disconnect(uuid,integer,uuid) RENAME TO lifecycle_disconnect_pre_manual;
REVOKE ALL ON FUNCTION app.lifecycle_disconnect_pre_manual(uuid,integer,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.lifecycle_disconnect(p_id uuid,p_revision integer,p_request uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections;BEGIN c=app.lifecycle_source(p_id);
 IF c.provider='manual' THEN RAISE EXCEPTION 'Local manual source has no upstream disconnect' USING ERRCODE='23514';END IF;
 RETURN app.lifecycle_disconnect_pre_manual(p_id,p_revision,p_request);END $$;
REVOKE ALL ON FUNCTION app.lifecycle_disconnect(uuid,integer,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.lifecycle_disconnect(uuid,integer,uuid) TO fincopilot_app;
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_manual;
REVOKE ALL ON FUNCTION app.privacy_export_rows_pre_manual(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE rows jsonb;item jsonb;result jsonb='[]';source app.manual_import_rows;review jsonb;BEGIN
 rows=app.privacy_export_rows_pre_manual(p_tenant,p_actor,p_workspace,p_section,p_cursor);
 FOR item IN SELECT value FROM jsonb_array_elements(rows) LOOP
  IF p_section=1 THEN
   SELECT * INTO source FROM app.manual_import_rows WHERE tenant_id=p_tenant AND transaction_id=(item->'value'->>'transaction_id')::uuid;
   IF FOUND THEN
    SELECT b.review INTO review FROM app.manual_import_batches b WHERE b.tenant_id=source.tenant_id AND b.account_id=source.account_id AND b.request_id=source.request_id;
    item=jsonb_set(item,'{value}',item->'value'||jsonb_build_object('record_type','manual_version','source_kind',source.source_kind,'import_request_id',source.request_id,'import_row',source.position,'has_stable_source_id',source.source_hash IS NOT NULL,'duplicate_reviewed',source.position IN(SELECT selected.value::integer FROM jsonb_array_elements_text(coalesce(review->'acknowledged_rows','[]')) selected(value))));
   END IF;
  END IF;
  result=result||jsonb_build_array(item);
 END LOOP;RETURN result;
END $$;
REVOKE ALL ON FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
-- A stable-ID replay may produce arbitrarily many request receipts per account.
-- Bound those children before the existing privacy account-parent phase.
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_manual;
REVOKE ALL ON FUNCTION worker.privacy_erase_pre_manual(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  DELETE FROM app.manual_import_batches WHERE ctid IN(SELECT ctid FROM app.manual_import_batches WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed>0 THEN
   UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
   RETURN jsonb_build_object('continue',true);
  END IF;
 END IF;
 RETURN worker.privacy_erase_pre_manual(p_principal,p_tenant,p_id,p_claim);
END $$;
REVOKE ALL ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
 REVOKE ALL ON FUNCTION worker.privacy_erase_pre_manual(uuid,uuid,uuid,uuid) FROM fincopilot_worker;
 GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;
END IF;END $$;
"""
