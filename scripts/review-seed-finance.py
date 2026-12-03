#!/usr/bin/env python3
"""Explicitly approved toy data in the owned review DB; never a Phase 0 seed/reset."""
import fcntl
import importlib.util
import json
from pathlib import Path
import re
from uuid import UUID, uuid4

spec=importlib.util.spec_from_file_location("review_stack",Path(__file__).with_name("review-stack.py"))
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
ROLES={"administrator","developer","owner","reviewer","viewer"}


def literal(value):
    return "'"+str(value).replace("'","''")+"'"


def seed():
    v=R.values();R.ownership(v)
    def sql(query):
        return R.compose("exec","-T","postgres","psql","-U","fincopilot_admin","-d","fincopilot_review",
                         "-XAtq","-v","ON_ERROR_STOP=1",v=v,stdin=query)
    guard=sql("SELECT environment||':'||data_mode||':'||project||':'||instance_id FROM infra.environment_guard;").strip()
    if guard!="review:synthetic:fincopilot-review:"+v["FINCOPILOT_INSTANCE_ID"]:
        raise ValueError("Review seed target differs")
    receipt_path=R.BASE/"enrollment-identities.private.json"
    if receipt_path.is_symlink() or receipt_path.stat().st_mode&0o077:
        raise ValueError("Unsafe identity receipt")
    identities=json.loads(receipt_path.read_text())["identities"]
    if set(identities)!={"review-"+r for r in ROLES}:
        raise ValueError("Explicit five-account allowlist differs")
    for subject in identities.values():
        if not re.fullmatch("[a-f0-9-]{36}",subject):
            raise ValueError("Invalid immutable subject")
    users=json.loads(sql("SELECT jsonb_object_agg(oidc_subject,id)::text FROM app.users WHERE oidc_issuer='https://fincopilot.rootnode.cv/identity/realms/fincopilot-review' AND oidc_subject IN ("+
                         ",".join(literal(s) for s in identities.values())+");").strip())
    if set(users)!=set(identities.values()):
        raise ValueError("All authorized immutable review principals are required")
    path=R.BASE/"synthetic-financial-demo.private.json"
    if path.exists():
        if path.is_symlink() or path.stat().st_mode&0o077:
            raise ValueError("Unsafe demo fixture manifest")
        fixture=json.loads(path.read_text())
    else:
        fixture={"schema_version":1,"instance_id":v["FINCOPILOT_INSTANCE_ID"],"tenant_id":str(uuid4()),
                 "namespace_id":str(uuid4()),"authorization":"Maintainer: all five review accounts, 2026-12-03",
                 "accounts":{name:{"subject":subject,"user_id":users[subject],
                   "workspaces":{kind:str(uuid4()) for kind in ["personal","business"]}} for name,subject in identities.items()}}
        R.private_write(path,json.dumps(fixture))
    if fixture["instance_id"]!=v["FINCOPILOT_INSTANCE_ID"] or set(fixture["accounts"])!=set(identities):
        raise ValueError("Demo fixture belongs to another instance or account set")
    tenant=str(UUID(fixture["tenant_id"]));namespace=str(UUID(fixture["namespace_id"]))
    q=["BEGIN;","SET CONSTRAINTS ALL DEFERRED;",
       "INSERT INTO app.tenants(id,slug,display_name) VALUES("+literal(tenant)+",'review-financial-demo','Financial Copilot - Synthetic Demo') ON CONFLICT(id) DO NOTHING;",
       "INSERT INTO app.tenant_settings(tenant_id,display_name,features) VALUES("+literal(tenant)+",'Financial Copilot - Synthetic Demo','{\"workspace_management\":true}'::jsonb) ON CONFLICT(tenant_id) DO NOTHING;",
       "INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES("+literal(namespace)+","+literal(tenant)+",'mock','synthetic','review_demo_v1') ON CONFLICT(id) DO NOTHING;"]
    for name,account in fixture["accounts"].items():
        if account["subject"]!=identities[name] or account["user_id"]!=users[identities[name]]:
            raise ValueError("Demo principal mapping changed")
        user=str(UUID(account["user_id"]))
        q.append("INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES("+literal(tenant)+","+literal(user)+",'tenant_user') ON CONFLICT(tenant_id,user_id) DO NOTHING;")
        q.append("SET LOCAL ROLE fincopilot_app;")
        q.append("SELECT set_config('fincopilot.user_id',"+literal(user)+",true); SELECT * FROM app.verify_tenant("+literal(tenant)+"); SELECT set_config('fincopilot.tenant_id',"+literal(tenant)+",true);")
        for kind,identifier in account["workspaces"].items():
            if kind not in {"personal","business"}:
                raise ValueError("Unexpected demo workspace kind")
            workspace=str(UUID(identifier))
            q.extend([
                "INSERT INTO app.workspaces(tenant_id,id,owner_user_id,type,name) VALUES("+",".join(literal(x) for x in [tenant,workspace,user,kind,"Synthetic "+kind.title()])+") ON CONFLICT(id) DO NOTHING;",
                "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES("+",".join(literal(x) for x in [tenant,str(uuid4()),workspace,user,"Owner"])+") ON CONFLICT(workspace_id,user_id) DO NOTHING;"])
            if kind=="business":
                q.append("INSERT INTO app.business_entities(tenant_id,id,workspace_id,legal_name,entity_type) VALUES("+",".join(literal(x) for x in [tenant,str(uuid4()),workspace,"Northstar Sample Studio - Synthetic","unknown"])+") ON CONFLICT(workspace_id) DO NOTHING;")
            metadata={"external_id":"review-"+kind+"-checking","name":"Synthetic "+kind.title()+" Checking",
                      "currency":"USD","currency_exponent":2,"account_type":"checking",
                      "ownership":"individual" if kind=="personal" else "business","usage":kind}
            facts=[{"amount_minor":"250000","merchant_name":"Synthetic payroll" if kind=="personal" else "Synthetic client invoice","transaction_date":"2026-12-01"},
                   {"amount_minor":"-7450","merchant_name":"Synthetic grocery" if kind=="personal" else "Synthetic office supplies","transaction_date":"2026-12-02"}]
            balance={"currency":"USD","currency_exponent":2,"current_minor":"242550","available_minor":None,
                     "credit_limit_minor":None,"available_credit_minor":None,"observed_at":None}
            calls=[]
            for i,fact in enumerate(facts):
                data={**fact,"source_amount_minor":fact["amount_minor"],"source_sign":"debit_negative",
                      "currency":"USD","currency_exponent":2,"status":"posted","provider_category":None}
                calls.append("PERFORM app.finance_import("+literal(workspace)+",account,"+literal("review-demo-source-"+str(i))+",0,"+literal(json.dumps(data))+"::jsonb);")
            q.append("DO $seed$ DECLARE link uuid; account uuid; BEGIN link=app.finance_connection("+literal(workspace)+","+literal(namespace)+","+literal("review-demo-"+kind)+"); account=app.finance_account("+literal(workspace)+",link,"+literal(json.dumps(metadata))+"::jsonb); "+" ".join(calls)+" PERFORM app.finance_balance("+literal(workspace)+",account,'review-demo-balance-v1',"+literal(json.dumps(balance))+"::jsonb); END $seed$;")
        q.append("RESET ROLE;")
    q.append("COMMIT;")
    # A single transaction uses the existing app-role ownership/RLS writers.
    # No truncate, reset, old source correction, consent bypass or shared dev access.
    sql("\n".join(q))
    return {"synthetic_review_principals":5,"isolated_owned_workspaces":10,"fixture_accounts":10,
            "fixture_transactions":20,"live_banking":False,"phase_0_statuses_changed":False}


if __name__=="__main__":
    try:
        with (R.BASE/"operation.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            result=seed()
        print(json.dumps(result))
    except Exception:
        raise SystemExit("Explicit synthetic review seeding refused/failed; private diagnostics suppressed.") from None
