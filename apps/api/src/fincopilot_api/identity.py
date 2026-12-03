"""Authenticated identity mapping; no email merge or authorization grants."""
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api.contracts import ApiModel


class Principal(ApiModel):
    id: UUID
    email: str | None


async def principal_for_identity(
    session: AsyncSession, issuer: str, subject: str, email: str | None,
) -> Principal:
    async with session.begin():
        row = (await session.execute(text(
            "SELECT id,email FROM app.users WHERE oidc_issuer=:issuer AND oidc_subject=:subject"
        ), {"issuer": issuer, "subject": subject})).one_or_none()
        if row is None:
            row = (await session.execute(text(
                "INSERT INTO app.users(id,oidc_issuer,oidc_subject,email) "
                "VALUES (:id,:issuer,:subject,:email) "
                "ON CONFLICT (oidc_issuer,oidc_subject) DO UPDATE SET email=EXCLUDED.email "
                "RETURNING id,email"
            ), {"id": uuid4(), "issuer": issuer, "subject": subject, "email": email})).one()
        elif email is not None and row.email != email:
            row = (await session.execute(text(
                "UPDATE app.users SET email=:email WHERE id=:id RETURNING id,email"
            ), {"id": row.id, "email": email})).one()
        result = Principal(id=row.id, email=row.email)
    return result
