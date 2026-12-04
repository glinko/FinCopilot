import json
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.database import session_scope
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_api.workspaces import WorkspaceCreate, create_workspace
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.models import AccountInput, Allocation
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker
from test_finance import facts, imported
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration


async def test_independent_configurations_in_one_tenant_do_not_deduplicate(ledger,migration_engine):
    factory,a,_,personal,_,_,_,original_connection,original_cash,_=ledger
    original=await imported(ledger)
    namespace=uuid4()
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES (:id,:tenant,'mock','synthetic','reviewed_second')"),{"id":namespace,"tenant":personal.tenant_id})
    async with tenant_transaction(factory,a) as context:
        scope=await resolve_scope(context,"unified",None)
        connection=await finance.create_connection(context,scope,personal.id,"connection",namespace_id=namespace)
        retried=await finance.create_connection(context,scope,personal.id,"connection",namespace_id=namespace)
        account=await finance.create_account(context,scope,personal.id,connection.id,AccountInput("cash","Synthetic second cash","USD",2))
        transaction=await finance.import_transaction(context,scope,account.id,"transaction",facts())
        assert connection.id==retried.id and connection.id!=original_connection.id
        assert account.id!=original_cash.id and transaction.id!=original.id


@pytest.fixture
async def second_tenant(ledger, migration_engine):
    factory,a,b,*_=ledger
    tenant,namespace=uuid4(),uuid4()
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO app.tenants(id,slug,display_name) VALUES (:id,:slug,'Synthetic second finance tenant')"),{"id":tenant,"slug":"finance-"+tenant.hex})
        for user in (a,b):
            db.execute(text("INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES (:tenant,:user,'tenant_admin')"),{"tenant":tenant,"user":user.id})
        db.execute(text("INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES (:id,:tenant,'mock','synthetic','reviewed_fixture')"),{"id":namespace,"tenant":tenant})
    second=async_sessionmaker(factory.kw["bind"],expire_on_commit=False,info={"tenant_id":tenant,"namespace_id":namespace})
    try:
        async with tenant_transaction(second,a) as context:
            workspace=await create_workspace(context,WorkspaceCreate(name="Private second tenant",type="personal"))
            await privacy.grant(context, workspace.id, 'financial_data', privacy.POLICY_VERSION)
            scope=await resolve_scope(context,"unified",None)
            connection=await finance.create_connection(context,scope,workspace.id,"connection",namespace_id=namespace)
            account=await finance.create_account(context,scope,workspace.id,connection.id,AccountInput("cash","Synthetic cash","USD",2))
            transaction=await finance.import_transaction(context,scope,account.id,"transaction",facts())
        yield second,workspace,connection,account,transaction
    finally:
        with migration_engine.begin() as db:
            for table in ("transaction_allocations","allocation_sets","classifications","balance_snapshots","transaction_versions","transactions","accounts","connections","business_entities","memberships","workspaces"):
                db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),{"tenant":tenant})
            for table in ("provider_namespaces","tenant_memberships","tenants"):
                key="id" if table=="tenants" else "tenant_id"
                db.execute(text(f"DELETE FROM app.{table} WHERE {key}=:tenant"),{"tenant":tenant})


async def test_same_actor_identical_external_ids_and_aggregates_are_tenant_local(ledger,second_tenant):
    factory,a,b,personal,_,_,_,link,cash,_=ledger
    second,other,other_link,other_cash,other_tx=second_tenant
    own=await imported(ledger)
    assert link.id!=other_link.id and cash.id!=other_cash.id and own.id!=other_tx.id
    async with tenant_transaction(second,a) as context:
        foreign_scope=await resolve_scope(context,"unified",None)
    async with tenant_transaction(factory,a) as context:
        scope=await resolve_scope(context,"unified",None)
        assert [t.id for t in await finance.list_transactions(context,scope)]==[own.id]
        assert (await context.session.execute(text("SELECT sum(v.amount_minor::numeric) FROM app.transactions t JOIN app.transaction_versions v ON v.transaction_id=t.id AND v.revision=t.source_revision"))).scalar_one()==-120000
        for account in (other_cash.id,uuid4()):
            with pytest.raises(FinancialAccessDenied):
                await finance.get_account(context,scope,account)
        with pytest.raises(FinancialAccessDenied):
            await finance.get_transaction(context,scope,other_tx.id)
        with pytest.raises(FinancialAccessDenied):
            await finance.list_transactions(context,foreign_scope)
    async with tenant_transaction(second,b) as context:
        scope=await resolve_scope(context,"unified",None)
        assert await finance.list_accounts(context,scope)==[]
        assert (await context.session.execute(text("SELECT count(*) FROM app.transactions"))).scalar_one()==0
    with pytest.raises((FinancialAccessDenied,TenantAccessDenied)):
        await finance.list_transactions(context,scope)


async def test_cross_tenant_allocation_and_parent_reference_fail_atomically(ledger,second_tenant,migration_engine):
    factory,a,_,personal,*_=ledger
    second,other,_,other_cash,_=second_tenant
    own=await imported(ledger)
    async with tenant_transaction(factory,a) as context:
        scope=await resolve_scope(context,"unified",None)
        prior=await finance.finalize_allocations(context,scope,own.id,1,0,(Allocation(personal.id,Money(-120000,"USD",2)),))
    with pytest.raises(DBAPIError):
        async with tenant_transaction(factory,a) as context:
            await context.session.execute(text("SELECT app.finance_finalize(:ws,:id,1,1,CAST(:parts AS jsonb))"),{"ws":personal.id,"id":own.id,"parts":json.dumps([Allocation(other.id,Money(-120000,"USD",2)).to_json()])})
    async with tenant_transaction(factory,a) as context:
        assert (await context.session.execute(text("SELECT active_allocation_set_id FROM app.transactions WHERE id=:id"),{"id":own.id})).scalar_one()==prior
    with pytest.raises(DBAPIError) as error:
        with migration_engine.begin() as db:
            db.execute(text("INSERT INTO app.transactions(tenant_id,account_id,provider,source_workspace_id,external_id,currency,currency_exponent) VALUES (:tenant,:account,'mock',:ws,'forged','USD',2)"),{"tenant":personal.tenant_id,"account":other_cash.id,"ws":other.id})
    assert error.value.orig.sqlstate=='23503'


async def test_namespace_revocation_denies_ingestion_but_retains_authorized_history(ledger,migration_engine):
    factory,a,_,personal,_,_,_,_,cash,_=ledger
    own=await imported(ledger)
    namespace=factory.kw["info"]["namespace_id"]
    with migration_engine.begin() as db:
        db.execute(text("UPDATE app.provider_namespaces SET status='revoked' WHERE id=:id"),{"id":namespace})
    for operation in ("connection","import"):
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(factory,a) as context:
                scope=await resolve_scope(context,"unified",None)
                if operation=="connection":
                    await finance.create_connection(context,scope,personal.id,"new",namespace_id=namespace)
                else:
                    await finance.import_transaction(context,scope,cash.id,"new",facts())
    async with tenant_transaction(factory,a) as context:
        scope=await resolve_scope(context,"unified",None)
        assert (await finance.get_transaction(context,scope,own.id)).facts==own.facts


async def test_financial_write_serializes_before_membership_revocation(ledger,migration_engine):
    import asyncio

    factory,a,_,personal,_,_,_,_,cash,_=ledger
    entered,release=asyncio.Event(),asyncio.Event()
    async def writer():
        async with tenant_transaction(factory,a) as context:
            scope=await resolve_scope(context,"unified",None)
            entered.set()
            await release.wait()
            await finance.import_transaction(context,scope,cash.id,"ordered",facts())
    def revoke():
        with migration_engine.begin() as db:
            db.execute(text("UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:user"),{"tenant":personal.tenant_id,"user":a.id})
    writing=asyncio.create_task(writer())
    await asyncio.wait_for(entered.wait(),3)
    revoking=asyncio.create_task(asyncio.to_thread(revoke))
    try:
        await asyncio.sleep(.1)
        assert not revoking.done()
    finally:
        release.set()
    await asyncio.wait_for(writing,5)
    await asyncio.wait_for(revoking,5)
    with pytest.raises(TenantAccessDenied):
        async with tenant_transaction(factory,a):
            pytest.fail("Revoked financial context was accepted")
    with migration_engine.connect() as db:
        assert db.execute(text("SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND external_id='ordered'"),{"tenant":personal.tenant_id}).scalar_one()==1


async def test_missing_context_and_immutable_tenant_roots(ledger,second_tenant,migration_engine):
    factory,a,_,personal,*_=ledger
    _,other,*_=second_tenant
    own=await imported(ledger)
    async with session_scope(factory) as db:
        async with db.begin():
            await db.execute(text("SELECT set_config('fincopilot.user_id',:id,true)"),{"id":str(a.id)})
            for table in ("connections","accounts","transactions","transaction_versions","allocation_sets","transaction_allocations","classifications","balance_snapshots","provider_namespaces"):
                assert (await db.execute(text(f"SELECT count(*) FROM app.{table}"))).scalar_one()==0
    for table in ("transactions","transaction_versions"):
        with pytest.raises(DBAPIError) as error:
            with migration_engine.begin() as db:
                key="id" if table=="transactions" else "transaction_id"
                db.execute(text(f"UPDATE app.{table} SET tenant_id=:tenant WHERE {key}=:id"),{"tenant":other.tenant_id,"id":own.id})
        assert error.value.orig.sqlstate=='23514'


async def test_privileged_writers_reject_missing_context_and_foreign_roots(ledger,second_tenant):
    factory,a,_,personal,*_=ledger
    second,other,other_connection,other_account,_=second_tenant
    namespace=second.kw["info"]["namespace_id"]
    with pytest.raises(DBAPIError) as error:
        async with session_scope(factory) as db:
            async with db.begin():
                await db.execute(text("SELECT set_config('fincopilot.user_id',:id,true)"),{"id":str(a.id)})
                await db.execute(text("SELECT app.finance_connection(:ws,:namespace,'missing-context')"),{"ws":personal.id,"namespace":factory.kw["info"]["namespace_id"]})
    assert error.value.orig.sqlstate=='42501'
    for statement,params in [
        ("SELECT app.finance_connection(:ws,:ns,'foreign-namespace')",{"ws":personal.id,"ns":namespace}),
        ("SELECT app.finance_account(:ws,:link,'{}'::jsonb)",{"ws":personal.id,"link":other_connection.id}),
        ("SELECT app.finance_import(:ws,:account,'foreign-account',0,'{}'::jsonb)",{"ws":personal.id,"account":other_account.id}),
    ]:
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory,a) as context:
                await context.session.execute(text(statement),params)
        assert error.value.orig.sqlstate=='42501'


async def test_cross_tenant_every_financial_lineage_fk(ledger,second_tenant,migration_engine):
    factory,a,_,personal,_,_,_,_,cash,_=ledger
    _,other,other_link,other_cash,other_tx=second_tenant
    own=await imported(ledger)
    wrong={"tenant":personal.tenant_id,"ws":other.id,"tx":other_tx.id,"account":other_cash.id,"link":other_link.id,"actor":a.id,"id":uuid4()}
    # Keep every referenced old UUID/currency valid: only the tenant differs.
    statements=[
        "INSERT INTO app.accounts(tenant_id,connection_id,provider,source_workspace_id,external_id,name,account_type,ownership,usage,currency,currency_exponent) VALUES (:tenant,:link,'mock',:ws,'forged-account','Synthetic','checking','individual','personal','USD',2)",
        "INSERT INTO app.transaction_versions(tenant_id,transaction_id,source_workspace_id,revision,amount_minor,source_amount_minor,source_sign,currency,currency_exponent,transaction_date,status) VALUES (:tenant,:tx,:ws,2,-120000,-120000,'debit_negative','USD',2,'2026-11-25','posted')",
        "INSERT INTO app.classifications(tenant_id,transaction_id,source_workspace_id,revision,source_revision,purpose,economic_type,tax_review_status,provenance,review_status,actor_user_id) VALUES (:tenant,:tx,:ws,1,1,'personal','expense','not_reviewed','user_confirmed','user_confirmed',:actor)",
        "INSERT INTO app.balance_snapshots(tenant_id,account_id,source_workspace_id,snapshot_ref,currency,currency_exponent,account_type,current_minor) VALUES (:tenant,:account,:ws,'forged-observation','USD',2,'checking',1)",
        "INSERT INTO app.allocation_sets(tenant_id,transaction_id,source_workspace_id,revision,source_revision,amount_minor,currency,currency_exponent,actor_user_id) VALUES (:tenant,:tx,:ws,1,1,-120000,'USD',2,:actor)",
    ]
    for statement in statements:
        with pytest.raises(DBAPIError) as error:
            with migration_engine.begin() as db:
                db.execute(text(statement),wrong)
        assert error.value.orig.sqlstate=='23503'
    async with tenant_transaction(factory,a) as context:
        scope=await resolve_scope(context,"unified",None)
        assert (await finance.get_transaction(context,scope,own.id)).source_revision==1


async def test_actual_financial_http_switch_and_stale_mutation(ledger,second_tenant,migration_engine):
    import time

    import httpx2 as httpx
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from fincopilot_api.app import create_app
    from fincopilot_api.settings import load_settings

    factory,a,_,personal,*_=ledger
    _,other,_,other_cash,other_tx=second_tenant
    own=await imported(ledger)
    settings=load_settings()
    app=create_app(settings)
    async with tenant_transaction(factory,a) as context:
        subject=(await context.session.execute(text("SELECT oidc_subject FROM app.users WHERE id=:id"),{"id":a.id})).scalar_one()
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    token_id=uuid4().hex
    now=int(time.time())
    token=jwt.encode({"iss":settings.oidc_issuer,"sub":subject,"aud":"fincopilot-api","azp":"fincopilot-bff","typ":"Bearer","jti":token_id,"iat":now,"exp":now+300},key,algorithm="RS256",headers={"kid":"tenant-finance"})
    async with app.router.lifespan_context(app):
        app.state.oidc.keys={"tenant-finance":jwt.PyJWK.from_json(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))}
        app.state.oidc.expires=time.monotonic()+300
        cookie,_=await app.state.sessions_store.create(token,await app.state.oidc.access(token))
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=settings.app_origin) as client:
                client.cookies.set("fc_session",cookie)
                async def choose(tenant):
                    initial=(await client.get("/api/auth/session")).json()
                    response=await client.post("/api/auth/tenant",headers={"Origin":settings.app_origin,"X-CSRF-Token":initial["csrf_token"]},json={"tenant_id":str(tenant),"session_generation":initial["session_generation"]})
                    assert response.status_code==200
                    value=response.json()
                    return {"Origin":settings.app_origin,"X-CSRF-Token":value["csrf_token"],"X-Tenant-Id":str(tenant),"X-Session-Generation":value["session_generation"]}
                first=await choose(personal.tenant_id)
                response=await client.get("/api/v1/transactions",params={"mode":"unified"},headers=first)
                assert [v["id"] for v in response.json()]==[str(own.id)]
                assert response.json()[0]["tenant_id"]==str(personal.tenant_id)
                second=await choose(other.tenant_id)
                assert (await client.get("/api/v1/transactions",params={"mode":"unified"},headers=first)).status_code==409
                for path in [f"/api/v1/transactions/{own.id}",f"/api/v1/accounts/{ledger[8].id}"]:
                    denied=await client.get(path,params={"mode":"unified"},headers=second)
                    assert denied.status_code==404 and str(personal.id) not in denied.text
                decision={"source_revision":1,"classification_revision":0,"purpose":"personal","economic_type":"expense","tax_review_status":"not_reviewed"}
                assert (await client.post(f"/api/v1/transactions/{own.id}/classification",params={"mode":"unified"},headers=first,json=decision)).status_code==403
                assert (await client.post(f"/api/v1/transactions/{own.id}/classification",params={"mode":"unified"},headers=second,json=decision)).status_code==404
                values=(await client.get("/api/v1/transactions",params={"mode":"unified"},headers=second)).json()
                assert [v["id"] for v in values]==[str(other_tx.id)]
                assert values[0]["tenant_id"]==str(other.tenant_id)
                with migration_engine.begin() as db:
                    db.execute(text("UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:user"),{"tenant":other.tenant_id,"user":a.id})
                assert (await client.get("/api/v1/transactions",params={"mode":"unified"},headers=second)).status_code==404
                assert (await client.get("/api/auth/session")).json()["active_tenant"] is None
        finally:
            await app.state.cache.delete(app.state.sessions_store.key("session",cookie),app.state.sessions_store.key("revoked",token_id))
