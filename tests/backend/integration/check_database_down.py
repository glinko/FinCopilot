"""Invoked only after the harness stops the separate test database container."""
import asyncio
import time

import httpx2 as httpx
from fincopilot_api.app import create_app
from fincopilot_api.settings import load_settings


async def main():
    app = create_app(load_settings())
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            start = time.monotonic()
            response = await client.get("/ready")
            assert time.monotonic() - start < 5
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "not_ready"
            assert "postgres" not in response.text
            assert "password" not in response.text.lower()
            assert (await client.get("/health")).json() == {"status": "healthy"}
    print("PASS stopped isolated PostgreSQL: bounded sanitized readiness503; liveness200")


if __name__ == "__main__":
    asyncio.run(main())
