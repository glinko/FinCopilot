import asyncio
import time
from contextlib import asynccontextmanager
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, Request
from fincopilot_api.app import create_app
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.sessions import require_principal
from fincopilot_api.settings import load_settings
from fincopilot_api.tenancy import read_configuration
from sqlalchemy import text
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration


@asynccontextmanager
async def browser(tenant_db):
    _, (user, _, _), _ = tenant_db
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    token = jwt.encode({'iss': settings.oidc_issuer, 'sub': 'tenant-'+user.id.hex,
        'aud': 'fincopilot-api', 'azp': 'fincopilot-bff', 'typ': 'Bearer', 'jti': uuid4().hex,
        'iat': now, 'exp': now+300, 'roles': ['platform_admin'], 'tenant_id': str(uuid4())},
        key, algorithm='RS256', headers={'kid': 'browser-test'})
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {'browser-test': jwt.PyJWK.from_json(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))}
        app.state.oidc.expires = time.monotonic()+300
        cookie, _ = await app.state.sessions_store.create(token, await app.state.oidc.access(token))
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=settings.app_origin) as client:
                client.cookies.set('fc_session', cookie)
                yield app, client, cookie, token
        finally:
            await app.state.cache.delete(app.state.sessions_store.key('session', cookie))


async def session(client):
    response = await client.get('/api/auth/session')
    assert response.status_code == 200, response.status_code
    return response.json()


def headers(value, tenant=None):
    return {'Origin': 'http://localhost:13000', 'X-CSRF-Token': value['csrf_token'],
            'X-Session-Generation': value['session_generation'],
            **({'X-Tenant-Id': str(tenant)} if tenant else {})}


async def select(client, tenant, value=None):
    value = value or await session(client)
    return await client.post('/api/auth/tenant', headers=headers(value),
        json={'tenant_id': str(tenant) if tenant else None, 'session_generation': value['session_generation']})


async def test_explicit_selection_selectors_admin_and_no_financial_fallback(tenant_db):
    _, _, (ta, tb) = tenant_db
    async with browser(tenant_db) as (_, client, _, token):
        initial = await session(client)
        assert initial['active_tenant'] is None
        path = f'/api/v1/tenants/{ta}/settings'
        assert (await client.get(path)).status_code == 404
        assert (await select(client, uuid4())).status_code == 404
        body = {'tenant_id': str(ta), 'session_generation': initial['session_generation']}
        assert (await client.post('/api/auth/tenant', json=body)).status_code == 403
        assert (await client.post('/api/auth/tenant', headers=headers(initial), json={**body, 'role': 'tenant_admin'})).status_code == 422
        assert (await client.post('/api/auth/tenant', headers={**headers(initial), 'Origin': 'https://evil.invalid'}, json=body)).status_code == 403
        assert (await client.post('/api/auth/tenant', headers={**headers(initial), 'Host': 'tenant-b.invalid'}, json=body)).status_code == 400
        assert (await client.post('/api/auth/tenant', headers={**headers(initial), 'X-Session-Generation': 'f'*64}, json=body)).status_code == 409
        response = await select(client, ta)
        assert response.status_code == 200
        active = response.json()
        assert active['session_generation'] != initial['session_generation'] and active['csrf_token'] != initial['csrf_token']
        assert active['active_tenant']['tenant_id'] == str(ta)
        assert (await client.get(path, headers=headers(active, ta))).status_code == 200
        assert (await client.get(path, headers=headers(active, tb))).status_code == 404
        assert (await client.get(f'/api/v1/tenants/{tb}/settings', headers=headers(active, tb))).status_code == 404
        for path in ['/api/v1/accounts', '/api/v1/transactions']:
            assert (await client.get(path, headers=headers(active, ta), params={'mode':'unified'})).json() == []
        assert (await client.get('/api/v1/workspaces', headers=headers(active, ta))).json()['items'] == []
        selected_b = (await select(client, tb)).json()
        assert (await client.get(f'/api/v1/tenants/{tb}/settings', headers=headers(selected_b, tb))).status_code == 200
        assert (await client.get(f'/api/v1/tenants/{ta}/settings', headers=headers(active, ta))).status_code == 409
        client.cookies.clear()
        assert (await client.get('/api/v1/users/me', headers={'Authorization': 'Bearer '+token})).status_code == 200
        assert (await client.get(f'/api/v1/tenants/{ta}/settings', headers={'Authorization': 'Bearer '+token, **headers(active, ta)})).status_code == 401


@pytest.mark.parametrize('sql', [
    "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:id AND user_id=:user",
    "UPDATE app.tenants SET status='suspended' WHERE id=:id",
    "UPDATE app.tenant_memberships SET role='tenant_user' WHERE tenant_id=:id AND user_id=:user",
])
async def test_lifecycle_or_membership_generation_invalidates_active_session(tenant_db, migration_engine, sql):
    _, (user, _, _), (ta, _) = tenant_db
    async with browser(tenant_db) as (_, client, _, _):
        active = (await select(client, ta)).json()
        with migration_engine.begin() as db:
            db.execute(text(sql), {'id': ta, 'user': user.id})
        fresh = await session(client)
        assert fresh['active_tenant'] is None
        assert fresh['session_generation'] != active['session_generation']
        assert fresh['csrf_token'] != active['csrf_token']
        assert (await client.get(f'/api/v1/tenants/{ta}/settings', headers=headers(active, ta))).status_code == 409


async def test_competing_switches_use_one_generation_and_cannot_silently_overwrite(tenant_db):
    _, _, (ta, tb) = tenant_db
    async with browser(tenant_db) as (_, client, _, _):
        initial = await session(client)
        results = await asyncio.gather(select(client, ta, initial), select(client, tb, initial))
        assert sorted(r.status_code for r in results) == [200, 403]
        winner = next(r.json() for r in results if r.status_code == 200)
        assert (await session(client))['active_tenant'] == winner['active_tenant']


async def test_scoped_operation_holds_session_lock_until_transaction_finishes(tenant_db):
    _, _, (ta, tb) = tenant_db
    async with browser(tenant_db) as (app, client, _, _):
        entered, release = asyncio.Event(), asyncio.Event()
        @app.get('/_test/held')
        async def held(request: Request, principal=Depends(require_principal)):
            async with browser_tenant_transaction(request, principal, ta) as context:
                entered.set()
                await release.wait()
                return (await read_configuration(context, context.scope)).model_dump(mode='json')
        active = (await select(client, ta)).json()
        operation = asyncio.create_task(client.get('/_test/held', headers=headers(active, ta)))
        await asyncio.wait_for(entered.wait(), 2)
        switch = asyncio.create_task(select(client, tb, active))
        try:
            await asyncio.sleep(0.05)
            assert not switch.done()
        finally:
            release.set()
        old_response, new_response = await asyncio.gather(operation, switch)
        assert old_response.status_code == new_response.status_code == 200
        assert old_response.json()['tenant_id'] == str(ta)
        assert new_response.json()['active_tenant']['tenant_id'] == str(tb)
        assert (await client.get(f'/api/v1/tenants/{ta}/settings', headers=headers(active, ta))).status_code == 409


async def test_rotation_retains_ttl_and_cas_cannot_resurrect_logout(tenant_db):
    _, _, (ta, _) = tenant_db
    async with browser(tenant_db) as (app, client, cookie, _):
        store = app.state.sessions_store
        key = store.key('session', cookie)
        before = await app.state.cache.pttl(key)
        active = (await select(client, ta)).json()
        after = await app.state.cache.pttl(key)
        assert 0 < after <= before
        old_ciphertext = await app.state.cache.get(key)
        old_data = await store.get('session', cookie)
        assert (await client.post('/api/auth/logout', headers=headers(active))).status_code == 200
        assert not await store.replace(cookie, old_ciphertext, old_data)
        assert await app.state.cache.get(key) is None
        assert await store.revoked(old_data['jti'])
        assert (await client.get('/api/auth/session', headers={'Cookie': 'fc_session='+cookie})).status_code == 401
        await app.state.cache.delete(store.key('revoked', old_data['jti']))
