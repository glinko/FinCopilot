"""Historical financial regression setup on0005 only, never product runtime.

The current workspace service requires0006. Preserve old financial assertions on
the old schema without adding an unscoped adapter to the application.
"""
from types import SimpleNamespace
from uuid import uuid4

from sqlalchemy import text


async def create_workspace(context, value):
    assert (await context.session.execute(text("SELECT version_num FROM app.alembic_version"))).scalar_one() == "p0cr_0005"
    workspace = uuid4()
    await context.session.execute(text("INSERT INTO app.workspaces(id,owner_user_id,type,name) VALUES (:id,:user,CAST(:type AS app.workspace_type),:name)"),
        {"id": workspace, "user": context.user_id, "type": value.type, "name": value.name})
    await context.session.execute(text("INSERT INTO app.memberships(id,workspace_id,user_id,role) VALUES (:id,:workspace,:user,'Owner')"),
        {"id": uuid4(), "workspace": workspace, "user": context.user_id})
    if value.type == "business":
        await context.session.execute(text("INSERT INTO app.business_entities(id,workspace_id) VALUES (:id,:workspace)"),
            {"id": uuid4(), "workspace": workspace})
    return SimpleNamespace(id=workspace)
