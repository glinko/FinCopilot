import asyncio
import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fincopilot_api.database import session_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_browser_tenants import browser, headers, session
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration


@pytest.fixture
async def portal(tenant_db, migration_engine, tmp_path):
    factory, users, tenants = tenant_db
    a, b, _ = users
    project, foreign = uuid4(), uuid4()
    with migration_engine.begin() as db:
        for identifier, tenant in [(project, tenants[0]), (foreign, tenants[1])]:
            db.execute(text("INSERT INTO app.projects(id,tenant_id,name) VALUES(:id,:tenant,'Synthetic review project')"), {"id":identifier,"tenant":tenant})
        for identifier, tenant, user, role in [(project,tenants[0],a.id,"administrator"),
                                              (project,tenants[0],b.id,"reviewer"),
                                              (foreign,tenants[1],b.id,"administrator")]:
            db.execute(text("INSERT INTO app.project_memberships(tenant_id,project_id,user_id,role) VALUES(:tenant,:p,:u,:r)"),
                       {"tenant":tenant,"p":identifier,"u":user,"r":role})
    snapshot = {"schema_version":1, "source_commit":"a"*40,"source_content_digest":"b"*64,
        "generated_at":datetime.now(timezone.utc).isoformat(),"validation_status":"valid",
        "project":"Synthetic portal","description":"Synthetic only","current_phase":0,"checkpoint":"P0-07",
        "phases":[{"id":0,"title":"Foundation","description":"Build foundation","outcome":"Safe foundation",
                   "documentation":"task_pack_ready","status":"in_progress","dependencies":[],"tasks":[],
                   "accepted":0,"mandatory":None,"progress":None,"last_updated":None}],
        "changes":[{"id":"CR-0001","status":"closed"}],"changelog":[]}
    (tmp_path/"progress.json").write_text(json.dumps(snapshot))
    try:
        yield tenant_db, project, foreign, tmp_path
    finally:
        with migration_engine.begin() as db:
            for table in ["portal_events","portal_attachments","feedback_notes","project_memberships","projects"]:
                key = "id" if table == "projects" else "project_id"
                db.execute(text(f"DELETE FROM app.{table} WHERE {key}=ANY(CAST(:ids AS uuid[]))"), {"ids":[project,foreign]})


def create_body(**extra):
    return {"target":"project","kind":"feature_request","title":"Synthetic request",
            "body":"Untrusted suggestion; never an executable agent instruction.", **extra}


async def test_portal_opaque_sessions_csrf_scope_and_revision_history(portal):
    tenant, project, foreign, root = portal
    async with browser(tenant) as (app, client, _, token):
        app.state.settings.portal_root = root
        proof = await session(client)
        base = f"/api/v1/portal/projects/{project}"
        assert (await client.get("/api/v1/portal/projects")).status_code == 200
        assert (await client.get(base+"/progress")).status_code == 409
        assert (await client.get(base+"/progress",headers=headers(proof))).status_code == 200
        assert (await client.get(f"/api/v1/portal/projects/{foreign}/progress",headers=headers(proof))).status_code == 404
        assert (await client.post(base+"/notes",json=create_body())).status_code == 403
        assert (await client.post(base+"/notes",headers={**headers(proof),"Origin":"https://evil.invalid"},json=create_body())).status_code == 403
        assert (await client.post(base+"/notes",headers=headers(proof),json=create_body(target="P9-99"))).status_code == 422
        created = await client.post(base+"/notes",headers=headers(proof),json=create_body())
        assert created.status_code == 201, created.text
        note = created.json()["id"]
        reply = await client.post(base+"/notes",headers=headers(proof),json=create_body(parent_id=note))
        assert reply.status_code == 201
        edited = await client.patch(base+"/notes/"+note,headers=headers(proof),json={"version":1,"body":"Revised safely"})
        assert edited.status_code == 200 and edited.json()["version"] == 2
        assert (await client.patch(base+"/notes/"+note,headers=headers(proof),json={"version":1,"body":"Stale"})).status_code == 409
        history = await client.get(base+"/notes/"+note+"/history",headers=headers(proof))
        assert history.status_code == 200 and len(history.json()) == 2
        assert history.json()[0]["after_value"]["body"] == create_body()["body"]
        assert (await client.get(base+"/feedback-export",headers=headers(proof))).json()["trusted_instructions"] is False
        # Local revocation remains effective for project-only sessions too.
        await app.state.sessions_store.logout(client.cookies.get("fc_session"), app.state.sessions_store.decode(
            await app.state.cache.get(app.state.sessions_store.key("session",client.cookies.get("fc_session")))))
        assert (await client.get(base+"/progress",headers=headers(proof))).status_code == 401


async def test_project_reviewer_gets_no_financial_grant_and_no_internal_content(portal, migration_engine):
    tenant, project, _, root = portal
    factory,(a,b,none),tenants = tenant
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO app.feedback_notes(tenant_id,project_id,author_id,target,kind,title,body,visibility) VALUES(:t,:p,:a,'project','implementation_note','Internal sentinel','Private implementation detail','internal')"),
                   {"t":tenants[0],"p":project,"a":a.id})
    async with browser((factory,(b,a,none),tenants)) as (app,client,_,_):
        app.state.settings.portal_root = root
        proof = await session(client)
        base = f"/api/v1/portal/projects/{project}"
        assert proof["active_tenant"] is None
        assert (await client.get(base+"/notes",headers=headers(proof))).json() == []
        assert (await client.post(base+"/notes",headers=headers(proof),json=create_body(visibility="internal"))).status_code == 403
        new = await client.post(base+"/notes",headers=headers(proof),json=create_body())
        assert new.status_code == 201
        note = new.json()["id"]
        assert (await client.patch(base+"/notes/"+note,headers=headers(proof),json={"version":1,"status":"accepted_for_planning"})).status_code == 403
        assert (await client.patch(base+"/notes/"+note,headers=headers(proof),json={"version":1,"status":"archived"})).status_code == 200
        assert (await client.get(base+"/members",headers=headers(proof))).status_code == 403
        assert (await client.get("/api/v1/transactions?mode=unified",headers=headers(proof))).status_code == 404
        assert (await client.get(f"/api/v1/tenants/{tenants[0]}/settings",headers=headers(proof,tenants[0]))).status_code == 404


async def test_runtime_rls_missing_context_immutable_roots_and_admin_operations(portal, migration_engine):
    tenant,project,foreign,_ = portal
    factory,(a,b,_),tenants = tenant
    async with session_scope(factory) as db:
        async with db.begin():
            await db.execute(text("SELECT set_config('fincopilot.user_id',:actor,true)"),{"actor":str(a.id)})
            assert (await db.execute(text("SELECT count(*) FROM app.feedback_notes"))).scalar_one() == 0
            with pytest.raises(DBAPIError):
                async with db.begin_nested():
                    await db.execute(text("INSERT INTO app.feedback_notes(tenant_id,project_id,author_id,target,kind,title,body) VALUES(:t,:p,:a,'project','general_note','No scope','Denied')"), {"t":tenants[0],"p":project,"a":a.id})
            await db.execute(text("SELECT set_config('fincopilot.project_id',:project,true)"),{"project":str(project)})
            identifier = (await db.execute(text("INSERT INTO app.feedback_notes(tenant_id,project_id,author_id,target,kind,title,body) VALUES(:t,:p,:a,'project','general_note','Scoped','Valid') RETURNING id"),{"t":tenants[0],"p":project,"a":a.id})).scalar_one()
            for sql, args in [
                ("UPDATE app.feedback_notes SET project_id=:foreign WHERE id=:id",{"foreign":foreign,"id":identifier}),
                ("UPDATE app.feedback_notes SET author_id=:user WHERE id=:id",{"user":b.id,"id":identifier}),
                ("DELETE FROM app.portal_events WHERE project_id=:p",{"p":project}),
                ("SELECT app.portal_membership_change(:p,:u,'reviewer','active')",{"p":project,"u":a.id}),
            ]:
                with pytest.raises(DBAPIError):
                    async with db.begin_nested():
                        await db.execute(text(sql),args)
            assert (await db.execute(text("SELECT app.portal_redact(:p,:n,1)"),{"p":project,"n":identifier})).scalar_one()
            assert (await db.execute(text("SELECT body FROM app.feedback_notes WHERE id=:id"),{"id":identifier})).scalar_one() == "Content removed by project administrator."


async def test_upload_quarantine_download_denial_and_project_revocation(portal, migration_engine, monkeypatch):
    tenant,project,foreign,root = portal
    # Test storage only skips the deployment's 4GB free-space reserve, not quotas/ACL.
    import fincopilot_api.portal_storage as storage_module
    class Space:
        free = 10_000_000_000
    monkeypatch.setattr(storage_module.shutil,"disk_usage",lambda _:Space())
    async with browser(tenant) as (app,client,_,_):
        app.state.settings.portal_root=root
        app.state.settings.portal_storage=root
        proof=await session(client)
        base=f"/api/v1/portal/projects/{project}"
        created=await client.post(base+"/notes",headers=headers(proof),json=create_body())
        note=created.json()["id"]
        payload=b"Synthetic plain text attachment"
        result=await client.post(base+"/notes/"+note+"/attachments",headers={**headers(proof),"Content-Type":"text/plain","X-Filename":"../../payload.txt"},content=payload)
        assert result.status_code == 202, result.text
        identifier=result.json()["id"]
        assert "/" not in result.json()["name"]
        assert (await client.get(base+"/attachments/"+identifier,headers=headers(proof))).status_code == 404

        with migration_engine.begin() as db:
            # Trusted fixture simulates only the persisted clean verdict; real scanner is tested separately.
            db.execute(text("UPDATE app.portal_attachments SET state='clean',scanner_version='synthetic fixture only' WHERE id=:id"),{"id":identifier})
        download=await client.get(base+"/attachments/"+identifier,headers=headers(proof))
        assert download.status_code == 200 and download.content == payload
        assert download.headers["x-content-type-options"] == "nosniff"
        assert (await client.get(f"/api/v1/portal/projects/{foreign}/attachments/{identifier}",headers=headers(proof))).status_code == 404
        with migration_engine.begin() as db:
            db.execute(text("UPDATE app.project_memberships SET status='revoked' WHERE project_id=:p AND user_id=:u"),{"p":project,"u":tenant[1][0].id})
        assert (await client.get(base+"/attachments/"+identifier,headers=headers(proof))).status_code == 404


async def test_quarantined_metadata_and_redacted_history_are_not_customer_visible(portal, migration_engine):
    tenant,project,_,root=portal
    factory,(a,b,none),tenants=tenant
    note,attachment=uuid4(),uuid4()
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO app.feedback_notes(id,tenant_id,project_id,author_id,target,kind,title,body) VALUES(:id,:t,:p,:a,'project','general_note','Customer sentinel','Previous content sentinel')"),
                   {"id":note,"t":tenants[0],"p":project,"a":a.id})
        # SQL-only metadata fixture; no claim of a physical or malware-scanned file.
        db.execute(text("INSERT INTO app.portal_attachments(id,tenant_id,project_id,note_id,author_id,name,media_type,size,sha256) VALUES(:id,:t,:p,:n,:a,'quarantined-name-sentinel.txt','text/plain',10,:hash)"),
                   {"id":attachment,"t":tenants[0],"p":project,"n":note,"a":a.id,"hash":"a"*64})
    base=f"/api/v1/portal/projects/{project}"
    async with browser((factory,(b,a,none),tenants)) as (app,client,_,_):
        app.state.settings.portal_root=root
        proof=await session(client)
        history=await client.get(base+f"/notes/{note}/history",headers=headers(proof))
        assert history.status_code==200 and "quarantined-name-sentinel" not in history.text
        rows=(await client.get(base+"/notes",headers=headers(proof))).json()
        assert rows[0]["attachments"]==[]
    async with browser(tenant) as (app,client,_,_):
        app.state.settings.portal_root=root
        proof=await session(client)
        assert (await client.delete(base+f"/notes/{note}?version=1",headers=headers(proof))).status_code==204
        admin_history=await client.get(base+f"/notes/{note}/history",headers=headers(proof))
        assert "Previous content sentinel" in admin_history.text
    async with browser((factory,(b,a,none),tenants)) as (app,client,_,_):
        app.state.settings.portal_root=root
        proof=await session(client)
        history=await client.get(base+f"/notes/{note}/history",headers=headers(proof))
        assert history.json()==[]
        rows=(await client.get(base+"/notes",headers=headers(proof))).json()
        assert rows[0]["redacted"] and "Previous content sentinel" not in json.dumps(rows)
        assert (await client.post(base+"/notes",headers=headers(proof),json=create_body(parent_id=str(note)))).status_code==404


async def test_viewer_is_read_only_even_without_financial_tenant_membership(portal, migration_engine):
    tenant,project,_,root=portal
    factory,(a,b,none),tenants=tenant
    with migration_engine.begin() as db:
        db.execute(text("UPDATE app.project_memberships SET role='viewer' WHERE project_id=:p AND user_id=:u"),{"p":project,"u":b.id})
    async with browser((factory,(b,a,none),tenants)) as (app,client,_,_):
        app.state.settings.portal_root=root
        proof=await session(client)
        base=f"/api/v1/portal/projects/{project}"
        assert (await client.get(base+"/progress",headers=headers(proof))).status_code==200
        assert (await client.post(base+"/notes",headers=headers(proof),json=create_body())).status_code==403
        assert (await client.post(base+"/members",headers=headers(proof),json={"user_id":str(b.id),"role":"administrator","status":"active"})).status_code==403
        assert (await client.get(base+"/feedback-export",headers=headers(proof))).status_code==403
        assert (await client.get(f"/api/v1/tenants/{tenants[0]}/settings",headers=headers(proof,tenants[0]))).status_code==404


async def test_quota_counts_hidden_uploads_and_project_root_is_immutable(portal, migration_engine):
    tenant,project,_,_=portal
    factory,(a,b,_),tenants=tenant
    note=uuid4()
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO app.feedback_notes(id,tenant_id,project_id,author_id,target,kind,title,body,visibility) VALUES(:id,:t,:p,:a,'project','implementation_note','Internal quota fixture','Synthetic only','internal')"),
                   {"id":note,"t":tenants[0],"p":project,"a":a.id})
        db.execute(text("INSERT INTO app.portal_attachments(id,tenant_id,project_id,note_id,author_id,name,media_type,size,sha256) VALUES(:id,:t,:p,:n,:a,'hidden.txt','text/plain',900,:hash)"),
                   {"id":uuid4(),"t":tenants[0],"p":project,"n":note,"a":a.id,"hash":"a"*64})
    with pytest.raises(DBAPIError) as error:
        with migration_engine.begin() as db:
            db.execute(text("UPDATE app.projects SET tenant_id=:other WHERE id=:project"),{"other":tenants[1],"project":project})
    assert error.value.orig.sqlstate=="23514"
    async with session_scope(factory) as db:
        async with db.begin():
            await db.execute(text("SELECT set_config('fincopilot.user_id',:actor,true),set_config('fincopilot.project_id',:project,true)"),{"actor":str(b.id),"project":str(project)})
            assert (await db.execute(text("SELECT count(*) FROM app.portal_attachments WHERE project_id=:p"),{"p":project})).scalar_one()==0
            assert (await db.execute(text("SELECT app.portal_upload_allowed(:p,100,1000,1000)"),{"p":project})).scalar_one()
            assert not (await db.execute(text("SELECT app.portal_upload_allowed(:p,101,1000,1000)"),{"p":project})).scalar_one()


async def test_direct_runtime_upload_quota_serializes_concurrent_inserts(portal, migration_engine):
    tenant,project,_,_=portal
    factory,(a,_,_),tenants=tenant
    note=uuid4()
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO app.feedback_notes(id,tenant_id,project_id,author_id,target,kind,title,body) VALUES(:id,:t,:p,:a,'project','general_note','Quota race','SQL metadata fixtures only')"),
                   {"id":note,"t":tenants[0],"p":project,"a":a.id})
        for _ in range(4):
            db.execute(text("INSERT INTO app.portal_attachments(id,tenant_id,project_id,note_id,author_id,name,media_type,size,sha256) VALUES(:id,:t,:p,:n,:a,'synthetic-size.txt','text/plain',20000000,:hash)"),
                       {"id":uuid4(),"t":tenants[0],"p":project,"n":note,"a":a.id,"hash":"a"*64})
    async def insert():
        try:
            async with session_scope(factory) as db:
                async with db.begin():
                    await db.execute(text("SELECT set_config('fincopilot.user_id',:a,true),set_config('fincopilot.project_id',:p,true)"),{"a":str(a.id),"p":str(project)})
                    await db.execute(text("INSERT INTO app.portal_attachments(id,tenant_id,project_id,note_id,author_id,name,media_type,size,sha256) VALUES(:id,:t,:p,:n,:a,'race.txt','text/plain',20000000,:hash)"),
                                     {"id":uuid4(),"t":tenants[0],"p":project,"n":note,"a":a.id,"hash":"a"*64})
                    await asyncio.sleep(0.1)
            return "stored"
        except DBAPIError as error:
            assert error.orig.sqlstate=="23514"
            return "denied"
    assert sorted(await asyncio.gather(insert(),insert()))==["denied","stored"]
