"""Closed, synthetic ADR-027 fixtures for the owned registration browser run only."""

from uuid import uuid4


def fixture() -> str:
    """The caller verifies all six project nonce labels before passing SQL to psql."""
    namespace = uuid4()
    target = "(SELECT id FROM app.tenants WHERE slug='estuary-test' AND status='active')"
    sql = f"""
BEGIN;
INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref)
VALUES ('{namespace}',{target},'mock','synthetic','reviewed_fixture');
"""
    # Owners 1 and 2 eligible. Owner 3 lacks the agreement and 4 lacks rights.
    # The fifth account joins only after owner 1 opts into later sources.
    for index in range(1, 5):
        user, workspace = uuid4(), uuid4()
        sql += f"""
INSERT INTO app.users(id,oidc_issuer,oidc_subject)
VALUES ('{user}','http://localhost:18080/realms/fincopilot-dev','p251-owner-{user}');
INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ({target},'{user}','tenant_user');
SELECT set_config('fincopilot.tenant_id',{target}::text,true);
SET LOCAL ROLE fincopilot_app;
SELECT set_config('fincopilot.user_id','{user}',true);
SELECT * FROM app.verify_tenant(app.current_tenant_id());
INSERT INTO app.workspaces(tenant_id,id,owner_user_id,type,name)
VALUES (app.current_tenant_id(),'{workspace}','{user}','personal','Synthetic owner {index}');
INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role)
VALUES (app.current_tenant_id(),gen_random_uuid(),'{workspace}','{user}','Owner');
SELECT app.privacy_grant('{workspace}','financial_data','phase0-synthetic-v1');
DO $fixture$
DECLARE
  w uuid='{workspace}'; ns uuid='{namespace}'; link uuid; acct uuid; slot integer;
  period jsonb=jsonb_build_object('workspace_ids',jsonb_build_array(w),'expected_revision',0,
      'start','2026-11-01','end_exclusive','2026-12-01');
BEGIN
  FOR slot IN {index}..{5 if index == 1 else index} BY 4 LOOP
    link=app.finance_connection(w,ns,'staff-link-'||slot);
    acct=app.finance_account(w,link,jsonb_build_object('external_id','staff-cash-'||slot,
      'name','Synthetic cash '||slot,'currency','USD','currency_exponent',2,
      'account_type','checking','ownership','individual','usage','personal'));
    PERFORM app.finance_import(w,acct,'staff-purchase-'||slot,0,
      jsonb_build_object('amount_minor',(-1000-slot)::text,'source_amount_minor',(-1000-slot)::text,
        'currency','USD','currency_exponent',2,'source_sign','debit_negative','transaction_date','2026-11-25','status','posted',
        'merchant_name','Synthetic shop '||slot,'provider_category',NULL));
    IF slot<>5 THEN
      IF slot<>3 THEN
        PERFORM app.staff_agreement(period || (app.staff_document()-ARRAY['tenant_id','content','purpose'])
          || jsonb_build_object('action','accept','later_sources',slot=1,'request_id',gen_random_uuid(),
            'fields',ARRAY['label','account_type','currency','currency_exponent','current','available',
              'observed_at','date','amount_minor','status','merchant']));
      END IF;
      IF slot<>4 THEN
        PERFORM app.staff_source_rights(period || jsonb_build_object('active',true,'request_id',gen_random_uuid()));
      END IF;
    END IF;
  END LOOP;
END $fixture$;
RESET ROLE;
RESET fincopilot.user_id;
RESET fincopilot.tenant_id;
"""
    return sql + "COMMIT;"
