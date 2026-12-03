"""Canonical synthetic finance, immutable history, narrow writers and exact splits."""
from alembic import op

revision = "p007_0004"
down_revision = "p006_0003"
branch_labels = None
depends_on = None

TABLES = ("connections","accounts","transactions","transaction_versions","allocation_sets",
          "transaction_allocations","classifications","balance_snapshots")


def upgrade() -> None:
    op.execute("""
    CREATE TABLE app.connections (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id uuid NOT NULL REFERENCES app.workspaces(id),
      provider text NOT NULL CHECK(provider='mock'), namespace uuid NOT NULL REFERENCES app.users(id),
      external_id varchar(128) NOT NULL CHECK(length(external_id)>0),
      status text NOT NULL DEFAULT 'synthetic' CHECK(status='synthetic'),
      created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      UNIQUE(provider,namespace,external_id), UNIQUE(id,provider)
    );
    CREATE TABLE app.accounts (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), connection_id uuid NOT NULL,
      provider text NOT NULL CHECK(provider='mock'), source_workspace_id uuid NOT NULL REFERENCES app.workspaces(id),
      external_id varchar(128) NOT NULL CHECK(length(external_id)>0), name varchar(100) NOT NULL CHECK(length(btrim(name))>0),
      account_type text NOT NULL CHECK(account_type IN ('checking','savings','credit_card','loan','other')),
      ownership text NOT NULL CHECK(ownership IN ('individual','joint','business','unknown')),
      usage text NOT NULL CHECK(usage IN ('personal','business','mixed','unknown')),
      currency text NOT NULL CHECK(currency IN ('USD','EUR')), currency_exponent integer NOT NULL CHECK(currency_exponent=2),
      created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(connection_id,provider) REFERENCES app.connections(id,provider),
      UNIQUE(provider,connection_id,external_id), UNIQUE(id,provider),
      UNIQUE(id,source_workspace_id,currency,currency_exponent),
      UNIQUE(id,source_workspace_id,currency,currency_exponent,account_type)
    );
    CREATE TABLE app.transactions (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), account_id uuid NOT NULL, provider text NOT NULL CHECK(provider='mock'),
      source_workspace_id uuid NOT NULL, external_id varchar(128) NOT NULL CHECK(length(external_id)>0),
      currency text NOT NULL, currency_exponent integer NOT NULL,
      source_revision integer NOT NULL DEFAULT 1 CHECK(source_revision>0),
      allocation_revision integer NOT NULL DEFAULT 0 CHECK(allocation_revision>=0),
      classification_revision integer NOT NULL DEFAULT 0 CHECK(classification_revision>=0),
      allocation_state text NOT NULL DEFAULT 'unresolved' CHECK(allocation_state IN ('unresolved','finalized','needs_review')),
      active_allocation_set_id uuid, effective_classification_id uuid,
      created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      CHECK((allocation_state='finalized')=(active_allocation_set_id IS NOT NULL)),
      FOREIGN KEY(account_id,provider) REFERENCES app.accounts(id,provider),
      FOREIGN KEY(account_id,source_workspace_id,currency,currency_exponent)
        REFERENCES app.accounts(id,source_workspace_id,currency,currency_exponent),
      UNIQUE(provider,account_id,external_id), UNIQUE(id,source_workspace_id),
      UNIQUE(id,source_workspace_id,currency,currency_exponent)
    );
    CREATE TABLE app.transaction_versions (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), transaction_id uuid NOT NULL, source_workspace_id uuid NOT NULL,
      revision integer NOT NULL CHECK(revision>0), amount_minor bigint NOT NULL, source_amount_minor bigint NOT NULL,
      source_sign text NOT NULL CHECK(source_sign IN ('debit_negative','debit_positive')),
      currency text NOT NULL, currency_exponent integer NOT NULL, transaction_date date NOT NULL,
      status text NOT NULL CHECK(status IN ('pending','posted','removed')),
      merchant_name varchar(200), provider_category varchar(100), recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      CHECK(amount_minor::numeric=CASE WHEN source_sign='debit_negative' THEN source_amount_minor::numeric ELSE -source_amount_minor::numeric END),
      FOREIGN KEY(transaction_id,source_workspace_id,currency,currency_exponent)
        REFERENCES app.transactions(id,source_workspace_id,currency,currency_exponent),
      UNIQUE(transaction_id,revision)
    );
    ALTER TABLE app.transactions ADD CONSTRAINT current_source_revision
      FOREIGN KEY(id,source_revision) REFERENCES app.transaction_versions(transaction_id,revision) DEFERRABLE INITIALLY DEFERRED;
    CREATE TABLE app.allocation_sets (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), transaction_id uuid NOT NULL, source_workspace_id uuid NOT NULL,
      revision integer NOT NULL CHECK(revision>0), source_revision integer NOT NULL,
      amount_minor bigint NOT NULL, currency text NOT NULL, currency_exponent integer NOT NULL,
      actor_user_id uuid NOT NULL REFERENCES app.users(id), created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(transaction_id,source_workspace_id,currency,currency_exponent)
        REFERENCES app.transactions(id,source_workspace_id,currency,currency_exponent),
      FOREIGN KEY(transaction_id,source_revision) REFERENCES app.transaction_versions(transaction_id,revision),
      UNIQUE(transaction_id,revision), UNIQUE(id,transaction_id), UNIQUE(id,source_workspace_id,currency,currency_exponent)
    );
    CREATE TABLE app.transaction_allocations (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), set_id uuid NOT NULL, source_workspace_id uuid NOT NULL,
      ordinal integer NOT NULL CHECK(ordinal BETWEEN 0 AND 99), workspace_id uuid NOT NULL REFERENCES app.workspaces(id),
      amount_minor bigint NOT NULL, currency text NOT NULL, currency_exponent integer NOT NULL,
      purpose text NOT NULL CHECK(purpose IN ('personal','business','unknown')),
      FOREIGN KEY(set_id,source_workspace_id,currency,currency_exponent)
        REFERENCES app.allocation_sets(id,source_workspace_id,currency,currency_exponent), UNIQUE(set_id,ordinal)
    );
    ALTER TABLE app.transactions ADD CONSTRAINT active_allocation_set
      FOREIGN KEY(active_allocation_set_id,id) REFERENCES app.allocation_sets(id,transaction_id) DEFERRABLE INITIALLY DEFERRED;
    CREATE TABLE app.classifications (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), transaction_id uuid NOT NULL, source_workspace_id uuid NOT NULL,
      revision integer NOT NULL CHECK(revision>0), source_revision integer NOT NULL,
      purpose text NOT NULL CHECK(purpose IN ('personal','business','mixed','transfer','unknown')),
      category varchar(100), economic_type text NOT NULL CHECK(economic_type IN ('income','expense','transfer','refund','financing','credit_card_repayment','owner_related','unknown')),
      tax_review_status text NOT NULL CHECK(tax_review_status IN ('not_reviewed','candidate','excluded','professional_review_needed')),
      provenance text NOT NULL CHECK(provenance IN ('bank_provider','fingoal','internal_rule','ml_model','llm_suggestion','user_confirmed','accountant_reviewed')),
      confidence numeric(7,6) CHECK(confidence BETWEEN 0 AND 1), model_version varchar(100),
      review_status text NOT NULL CHECK(review_status IN ('suggested','user_confirmed')),
      actor_user_id uuid NOT NULL REFERENCES app.users(id), recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(transaction_id,source_workspace_id) REFERENCES app.transactions(id,source_workspace_id),
      FOREIGN KEY(transaction_id,source_revision) REFERENCES app.transaction_versions(transaction_id,revision),
      UNIQUE(transaction_id,revision), UNIQUE(id,transaction_id)
    );
    ALTER TABLE app.transactions ADD CONSTRAINT effective_classification
      FOREIGN KEY(effective_classification_id,id) REFERENCES app.classifications(id,transaction_id) DEFERRABLE INITIALLY DEFERRED;
    CREATE TABLE app.balance_snapshots (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), account_id uuid NOT NULL, source_workspace_id uuid NOT NULL,
      snapshot_ref varchar(128) NOT NULL CHECK(length(snapshot_ref)>0), currency text NOT NULL, currency_exponent integer NOT NULL,
      account_type text NOT NULL, current_minor bigint, available_minor bigint, credit_limit_minor bigint CHECK(credit_limit_minor>=0),
      available_credit_minor bigint, observed_at timestamptz, recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      CHECK(CASE WHEN account_type IN ('credit_card','loan') THEN available_minor IS NULL
                 ELSE credit_limit_minor IS NULL AND available_credit_minor IS NULL END),
      FOREIGN KEY(account_id,source_workspace_id,currency,currency_exponent,account_type)
        REFERENCES app.accounts(id,source_workspace_id,currency,currency_exponent,account_type), UNIQUE(account_id,snapshot_ref)
    );
    CREATE INDEX account_workspace_order ON app.accounts(source_workspace_id,id);
    CREATE INDEX transaction_workspace_order ON app.transactions(source_workspace_id,id);
    CREATE INDEX source_version_workspace ON app.transaction_versions(source_workspace_id,transaction_id,revision);
    CREATE INDEX allocation_workspace_source ON app.transaction_allocations(source_workspace_id,set_id);
    CREATE INDEX classification_workspace_source ON app.classifications(source_workspace_id,transaction_id,revision);
    CREATE INDEX balance_workspace_order ON app.balance_snapshots(source_workspace_id,account_id,recorded_at);
    """)
    for table in TABLES:
        column = "workspace_id" if table=="connections" else "source_workspace_id"
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
        op.execute(f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING (true) WITH CHECK (true)")
        op.execute(f"CREATE POLICY source_owner_read ON app.{table} FOR SELECT TO fincopilot_app USING (EXISTS(SELECT 1 FROM app.workspaces w WHERE w.id={column} AND w.owner_user_id=app.authenticated_user_id()))")
    op.execute("""
    CREATE FUNCTION app.finance_require_owner(p_workspace uuid) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      PERFORM 1 FROM app.workspaces w JOIN app.memberships m ON m.workspace_id=w.id
        WHERE w.id=p_workspace AND w.owner_user_id=app.authenticated_user_id()
        AND m.user_id=app.authenticated_user_id() AND m.role='Owner' FOR SHARE OF w,m;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
    END $$;
    CREATE FUNCTION app.finance_lock_transaction(p_workspace uuid,p_id uuid) RETURNS app.transactions
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      SELECT * INTO t FROM app.transactions WHERE id=p_id AND source_workspace_id=p_workspace FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      RETURN t;
    END $$;
    CREATE FUNCTION app.finance_connection(p_workspace uuid,p_external text) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE result uuid; existing_workspace uuid;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      INSERT INTO app.connections(workspace_id,provider,namespace,external_id)
        VALUES(p_workspace,'mock',app.authenticated_user_id(),p_external) ON CONFLICT(provider,namespace,external_id) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN
        SELECT id,workspace_id INTO result,existing_workspace FROM app.connections
          WHERE provider='mock' AND namespace=app.authenticated_user_id() AND external_id=p_external;
        IF existing_workspace IS DISTINCT FROM p_workspace THEN RAISE EXCEPTION 'Identity scope conflict' USING ERRCODE='40001'; END IF;
      END IF;
      RETURN result;
    END $$;
    CREATE FUNCTION app.finance_account(p_workspace uuid,p_connection uuid,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE c app.connections; result uuid; old app.accounts;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      SELECT * INTO c FROM app.connections WHERE id=p_connection;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.finance_require_owner(c.workspace_id);
      INSERT INTO app.accounts(connection_id,provider,source_workspace_id,external_id,name,account_type,ownership,usage,currency,currency_exponent)
        VALUES(c.id,c.provider,p_workspace,p_data->>'external_id',p_data->>'name',p_data->>'account_type',p_data->>'ownership',p_data->>'usage',p_data->>'currency',(p_data->>'currency_exponent')::integer)
        ON CONFLICT(provider,connection_id,external_id) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN
        SELECT * INTO old FROM app.accounts WHERE connection_id=c.id AND provider=c.provider AND external_id=p_data->>'external_id';
        IF old.source_workspace_id IS DISTINCT FROM p_workspace OR old.name IS DISTINCT FROM p_data->>'name'
          OR old.account_type IS DISTINCT FROM p_data->>'account_type' OR old.ownership IS DISTINCT FROM p_data->>'ownership'
          OR old.usage IS DISTINCT FROM p_data->>'usage' OR old.currency IS DISTINCT FROM p_data->>'currency'
          OR old.currency_exponent IS DISTINCT FROM (p_data->>'currency_exponent')::integer THEN
            RAISE EXCEPTION 'Account metadata requires reviewed revision' USING ERRCODE='40001'; END IF;
        result=old.id;
      END IF;
      RETURN result;
    END $$;
    CREATE FUNCTION app.finance_import(p_workspace uuid,p_account uuid,p_external text,p_expected integer,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE a app.accounts; t app.transactions; old app.transaction_versions; result uuid; next_revision integer;
      amount bigint; original bigint; day date; material boolean;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      SELECT * INTO a FROM app.accounts WHERE id=p_account AND source_workspace_id=p_workspace;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      IF jsonb_typeof(p_data->'amount_minor') IS DISTINCT FROM 'string' OR jsonb_typeof(p_data->'source_amount_minor') IS DISTINCT FROM 'string'
        OR p_data->>'currency' IS DISTINCT FROM a.currency OR (p_data->>'currency_exponent')::integer IS DISTINCT FROM a.currency_exponent
        THEN RAISE EXCEPTION 'Invalid exact source money' USING ERRCODE='23514'; END IF;
      amount=(p_data->>'amount_minor')::bigint; original=(p_data->>'source_amount_minor')::bigint; day=(p_data->>'transaction_date')::date;
      INSERT INTO app.transactions(account_id,provider,source_workspace_id,external_id,currency,currency_exponent)
        VALUES(a.id,a.provider,a.source_workspace_id,p_external,a.currency,a.currency_exponent) ON CONFLICT(provider,account_id,external_id) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN SELECT id INTO result FROM app.transactions WHERE provider=a.provider AND account_id=a.id AND external_id=p_external; END IF;
      t=app.finance_lock_transaction(p_workspace,result);
      SELECT * INTO old FROM app.transaction_versions WHERE transaction_id=t.id AND revision=t.source_revision;
      IF FOUND AND ROW(old.amount_minor,old.source_amount_minor,old.source_sign,old.transaction_date,old.status,old.merchant_name,old.provider_category)
        IS NOT DISTINCT FROM ROW(amount,original,p_data->>'source_sign',day,p_data->>'status',p_data->>'merchant_name',p_data->>'provider_category') THEN RETURN t.id; END IF;
      IF p_expected IS DISTINCT FROM (CASE WHEN old.id IS NULL THEN 0 ELSE t.source_revision END)
        THEN RAISE EXCEPTION 'Source revision conflict' USING ERRCODE='40001'; END IF;
      next_revision=CASE WHEN old.id IS NULL THEN 1 ELSE t.source_revision+1 END;
      material=old.id IS NOT NULL AND (old.amount_minor<>amount OR old.status='removed' OR p_data->>'status'='removed');
      INSERT INTO app.transaction_versions(transaction_id,source_workspace_id,revision,amount_minor,source_amount_minor,source_sign,currency,currency_exponent,transaction_date,status,merchant_name,provider_category)
        VALUES(t.id,t.source_workspace_id,next_revision,amount,original,p_data->>'source_sign',a.currency,a.currency_exponent,day,p_data->>'status',p_data->>'merchant_name',p_data->>'provider_category');
      UPDATE app.transactions SET source_revision=next_revision,
        allocation_revision=allocation_revision+CASE WHEN material AND active_allocation_set_id IS NOT NULL THEN 1 ELSE 0 END,
        allocation_state=CASE WHEN material AND allocation_state<>'unresolved' THEN 'needs_review' ELSE allocation_state END,
        active_allocation_set_id=CASE WHEN material THEN NULL ELSE active_allocation_set_id END WHERE id=t.id;
      RETURN t.id;
    END $$;
    CREATE FUNCTION app.finance_finalize(p_workspace uuid,p_id uuid,p_source integer,p_allocation integer,p_parts jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions; v app.transaction_versions; result uuid; part jsonb; position integer=0; total numeric=0; amount bigint;
    BEGIN
      t=app.finance_lock_transaction(p_workspace,p_id);
      IF t.source_revision IS DISTINCT FROM p_source OR t.allocation_revision IS DISTINCT FROM p_allocation THEN RAISE EXCEPTION 'Revision conflict' USING ERRCODE='40001'; END IF;
      SELECT * INTO STRICT v FROM app.transaction_versions WHERE transaction_id=t.id AND revision=t.source_revision;
      IF v.status='removed' OR jsonb_typeof(p_parts) IS DISTINCT FROM 'array' OR jsonb_array_length(p_parts) NOT BETWEEN 1 AND 100
        THEN RAISE EXCEPTION 'Invalid allocation set' USING ERRCODE='23514'; END IF;
      INSERT INTO app.allocation_sets(transaction_id,source_workspace_id,revision,source_revision,amount_minor,currency,currency_exponent,actor_user_id)
        VALUES(t.id,t.source_workspace_id,t.allocation_revision+1,t.source_revision,v.amount_minor,t.currency,t.currency_exponent,app.authenticated_user_id()) RETURNING id INTO result;
      FOR part IN SELECT value FROM jsonb_array_elements(p_parts) LOOP
        PERFORM app.finance_require_owner((part->>'workspace_id')::uuid);
        IF jsonb_typeof(part->'amount_minor') IS DISTINCT FROM 'string' OR part->>'currency' IS DISTINCT FROM t.currency
          OR (part->>'currency_exponent')::integer IS DISTINCT FROM t.currency_exponent THEN RAISE EXCEPTION 'Allocation currency/amount invalid' USING ERRCODE='23514'; END IF;
        amount=(part->>'amount_minor')::bigint;
        IF (v.amount_minor<0 AND amount>=0) OR (v.amount_minor>0 AND amount<=0) OR (v.amount_minor=0 AND (amount<>0 OR jsonb_array_length(p_parts)<>1))
          THEN RAISE EXCEPTION 'Allocation sign invalid' USING ERRCODE='23514'; END IF;
        total=total+amount::numeric;
        INSERT INTO app.transaction_allocations(set_id,source_workspace_id,ordinal,workspace_id,amount_minor,currency,currency_exponent,purpose)
          VALUES(result,t.source_workspace_id,position,(part->>'workspace_id')::uuid,amount,t.currency,t.currency_exponent,part->>'purpose');
        position=position+1;
      END LOOP;
      IF total<>v.amount_minor::numeric THEN RAISE EXCEPTION 'Allocation sum invalid' USING ERRCODE='23514'; END IF;
      UPDATE app.transactions SET active_allocation_set_id=result,allocation_state='finalized',allocation_revision=allocation_revision+1 WHERE id=t.id;
      RETURN result;
    END $$;
    CREATE FUNCTION app.finance_classify(p_workspace uuid,p_id uuid,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions; previous app.classifications; result uuid; confidence numeric; source text;
    BEGIN
      t=app.finance_lock_transaction(p_workspace,p_id); source=p_data->>'provenance';
      IF t.source_revision IS DISTINCT FROM (p_data->>'source_revision')::integer OR t.classification_revision IS DISTINCT FROM (p_data->>'classification_revision')::integer
        THEN RAISE EXCEPTION 'Classification revision conflict' USING ERRCODE='40001'; END IF;
      IF source NOT IN ('bank_provider','fingoal','internal_rule','ml_model','llm_suggestion','user_confirmed') OR source IS NULL
        THEN RAISE EXCEPTION 'Unsupported classification authority' USING ERRCODE='23514'; END IF;
      IF p_data->>'confidence' IS NOT NULL THEN
        IF jsonb_typeof(p_data->'confidence')<>'string' THEN RAISE EXCEPTION 'Confidence requires exact text' USING ERRCODE='23514'; END IF;
        confidence=(p_data->>'confidence')::numeric;
        IF confidence<0 OR confidence>1 OR scale(confidence)>6 THEN RAISE EXCEPTION 'Invalid confidence' USING ERRCODE='23514'; END IF;
      END IF;
      IF source='user_confirmed' AND (confidence IS NOT NULL OR p_data->>'model_version' IS NOT NULL) THEN RAISE EXCEPTION 'User decision is not a model score' USING ERRCODE='23514'; END IF;
      INSERT INTO app.classifications(transaction_id,source_workspace_id,revision,source_revision,purpose,category,economic_type,tax_review_status,provenance,confidence,model_version,review_status,actor_user_id)
        VALUES(t.id,t.source_workspace_id,t.classification_revision+1,t.source_revision,p_data->>'purpose',p_data->>'category',p_data->>'economic_type',p_data->>'tax_review_status',source,confidence,p_data->>'model_version',
          CASE WHEN source='user_confirmed' THEN 'user_confirmed' ELSE 'suggested' END,app.authenticated_user_id()) RETURNING id INTO result;
      SELECT * INTO previous FROM app.classifications WHERE id=t.effective_classification_id;
      UPDATE app.transactions SET classification_revision=classification_revision+1,
        effective_classification_id=CASE WHEN previous.provenance='user_confirmed' AND source<>'user_confirmed' THEN effective_classification_id ELSE result END WHERE id=t.id;
      RETURN result;
    END $$;
    CREATE FUNCTION app.finance_balance(p_workspace uuid,p_account uuid,p_ref text,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE a app.accounts; result uuid; old app.balance_snapshots; current_value bigint; available_value bigint; limit_value bigint; credit_value bigint; observed timestamptz;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      SELECT * INTO a FROM app.accounts WHERE id=p_account AND source_workspace_id=p_workspace;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      IF p_data->>'currency' IS DISTINCT FROM a.currency OR (p_data->>'currency_exponent')::integer IS DISTINCT FROM a.currency_exponent
        THEN RAISE EXCEPTION 'Balance currency invalid' USING ERRCODE='23514'; END IF;
      IF EXISTS(SELECT 1 FROM jsonb_each(p_data) e WHERE e.key IN ('current_minor','available_minor','credit_limit_minor','available_credit_minor') AND jsonb_typeof(e.value) NOT IN ('null','string'))
        THEN RAISE EXCEPTION 'Balances require exact text or null' USING ERRCODE='23514'; END IF;
      IF p_data->>'observed_at' IS NOT NULL AND (p_data->>'observed_at') !~ '(Z|[+-][0-9]{2}:[0-9]{2})$'
        THEN RAISE EXCEPTION 'Observation timezone required' USING ERRCODE='23514'; END IF;
      current_value=(p_data->>'current_minor')::bigint; available_value=(p_data->>'available_minor')::bigint;
      limit_value=(p_data->>'credit_limit_minor')::bigint; credit_value=(p_data->>'available_credit_minor')::bigint; observed=(p_data->>'observed_at')::timestamptz;
      INSERT INTO app.balance_snapshots(account_id,source_workspace_id,snapshot_ref,currency,currency_exponent,account_type,current_minor,available_minor,credit_limit_minor,available_credit_minor,observed_at)
        VALUES(a.id,a.source_workspace_id,p_ref,a.currency,a.currency_exponent,a.account_type,current_value,available_value,limit_value,credit_value,observed) ON CONFLICT(account_id,snapshot_ref) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN
        SELECT * INTO old FROM app.balance_snapshots WHERE account_id=a.id AND snapshot_ref=p_ref;
        IF ROW(old.current_minor,old.available_minor,old.credit_limit_minor,old.available_credit_minor,old.observed_at)
          IS DISTINCT FROM ROW(current_value,available_value,limit_value,credit_value,observed) THEN RAISE EXCEPTION 'Snapshot identity conflict' USING ERRCODE='40001'; END IF;
        result=old.id;
      END IF;
      RETURN result;
    END $$;
    CREATE FUNCTION app.finance_validate_set() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE set_id uuid; s app.allocation_sets; v app.transaction_versions; total numeric; number integer; valid boolean;
    BEGIN
      IF TG_TABLE_NAME='allocation_sets' THEN set_id=CASE WHEN TG_OP='DELETE' THEN OLD.id ELSE NEW.id END;
      ELSE set_id=CASE WHEN TG_OP='DELETE' THEN OLD.set_id ELSE NEW.set_id END; END IF;
      SELECT * INTO s FROM app.allocation_sets WHERE id=set_id; IF NOT FOUND THEN RETURN NULL; END IF;
      SELECT * INTO STRICT v FROM app.transaction_versions WHERE transaction_id=s.transaction_id AND revision=s.source_revision;
      SELECT count(*),sum(amount_minor::numeric),bool_and(CASE WHEN s.amount_minor<0 THEN amount_minor<0 WHEN s.amount_minor>0 THEN amount_minor>0 ELSE amount_minor=0 END)
        INTO number,total,valid FROM app.transaction_allocations WHERE transaction_allocations.set_id=s.id;
      IF number NOT BETWEEN 1 AND 100 OR total IS DISTINCT FROM s.amount_minor::numeric OR valid IS DISTINCT FROM true
        OR (s.amount_minor=0 AND number<>1) OR s.amount_minor<>v.amount_minor OR s.currency<>v.currency OR s.currency_exponent<>v.currency_exponent
        THEN RAISE EXCEPTION 'Deferred allocation invariant failed' USING ERRCODE='23514'; END IF;
      RETURN NULL;
    END $$;
    CREATE FUNCTION app.finance_validate_active() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions; s app.allocation_sets; v app.transaction_versions;
    BEGIN
      SELECT * INTO t FROM app.transactions WHERE id=NEW.id;
      IF NOT FOUND OR t.active_allocation_set_id IS NULL THEN RETURN NULL; END IF;
      SELECT * INTO STRICT s FROM app.allocation_sets WHERE id=t.active_allocation_set_id;
      SELECT * INTO STRICT v FROM app.transaction_versions WHERE transaction_id=t.id AND revision=t.source_revision;
      IF s.transaction_id<>t.id OR s.revision<>t.allocation_revision OR s.amount_minor<>v.amount_minor OR s.currency<>v.currency OR s.currency_exponent<>v.currency_exponent OR v.status='removed'
        THEN RAISE EXCEPTION 'Active allocation/source mismatch' USING ERRCODE='23514'; END IF;
      RETURN NULL;
    END $$;
    CREATE CONSTRAINT TRIGGER exact_set AFTER INSERT OR UPDATE OR DELETE ON app.allocation_sets
      DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.finance_validate_set();
    CREATE CONSTRAINT TRIGGER exact_parts AFTER INSERT OR UPDATE OR DELETE ON app.transaction_allocations
      DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.finance_validate_set();
    CREATE CONSTRAINT TRIGGER exact_active AFTER INSERT OR UPDATE ON app.transactions
      DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.finance_validate_active();
    """)
    signatures = {
        "finance_require_owner":"uuid", "finance_lock_transaction":"uuid,uuid",
        "finance_connection":"uuid,text", "finance_account":"uuid,uuid,jsonb",
        "finance_import":"uuid,uuid,text,integer,jsonb", "finance_finalize":"uuid,uuid,integer,integer,jsonb",
        "finance_classify":"uuid,uuid,jsonb", "finance_balance":"uuid,uuid,text,jsonb",
        "finance_validate_set":"", "finance_validate_active":"",
    }
    for name, arguments in signatures.items():
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({arguments}) FROM PUBLIC")
        if name in {"finance_connection","finance_account","finance_import","finance_finalize","finance_classify","finance_balance"}:
            op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}({arguments}) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Financial history removal requires a reviewed recovery plan.")
