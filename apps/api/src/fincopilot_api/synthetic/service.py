"""Authenticated, atomic owned demo activation/reset. No evaluation truth imports."""

import asyncio
import json
import re
from uuid import NAMESPACE_URL, UUID, uuid5

from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import privacy
from fincopilot_api.contracts import ApiModel
from fincopilot_api.providers.gateway import ProviderGateway, ProviderRegistry
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.generator import generate
from fincopilot_api.synthetic.provider import DatasetProvider
from fincopilot_api.tenancy import TenantAccessDenied, VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope, authorize_workspace
from fincopilot_api.workspaces import BusinessInput, WorkspaceCreate, create_workspace


class DemoReceipt(ApiModel):
    dataset_id: UUID
    config: dict[str, str | int]
    workspace_ids: tuple[UUID, ...]
    account_count: int
    transaction_count: int


def database_error(error: DBAPIError) -> Exception:
    code = getattr(error.orig, "sqlstate", None)
    if code == "42501":
        return FinancialAccessDenied("Demo access denied")
    if code in {"40001", "23505", "40P01", "55P03"}:
        return FinancialConflict("Demo state conflict")
    if code in {"23514", "23503", "23502", "22P02"}:
        return FinancialValidation("Invalid demo state")
    if code in {"42702", "42804", "42809", "42P01", "55006", "57014"}:
        # Only fixed PostgreSQL invariant codes, never SQL text/parameters/values.
        return FinancialValidation("Demo SQL invariant rejected (" + code + ")")
    return FinancialValidation("Demo operation unavailable")


def check_context(context: VerifiedTenantTransaction, instance_id: str) -> None:
    try:
        context.require_scope(context.scope)
    except TenantAccessDenied:
        raise FinancialAccessDenied("Demo access denied") from None
    if not isinstance(instance_id, str) or not re.fullmatch(r"[a-f0-9]{32}", instance_id):
        raise FinancialAccessDenied("Demo environment denied")


async def begin_dataset(context: VerifiedTenantTransaction, parameters: dict[str, object]) -> None:
    # Retry only the pre-write claim, never provider calls/imports or a completed
    # activation. Each failed claim has its own rolled-back savepoint. Do not
    # weaken the application's short global statement/lock timeouts.
    for attempt in range(50):
        try:
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.demo_begin(:id,:namespace,CAST(:config AS jsonb),:instance)"),
                    parameters,
                )
            return
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) != "55P03" or attempt == 49:
                raise
        await asyncio.sleep(0.2)


async def activate(
    context: VerifiedTenantTransaction,
    config: DatasetConfig,
    instance_id: str,
    consent_version: str | None = None,
) -> DemoReceipt:
    check_context(context, instance_id)
    privacy.validate_grant("financial_data", consent_version or "")
    dataset = generate(config)
    identity = f"p010:{context.scope.tenant_id}:{context.scope.user_id}:{dataset.dataset_id}"
    dataset_id = uuid5(NAMESPACE_URL, identity)
    namespace_id = uuid5(dataset_id, "provider-namespace")
    try:
        # The savepoint preserves prior valid state even if a caller catches failure.
        async with context.session.begin_nested():
            await begin_dataset(
                context,
                {
                    "id": dataset_id,
                    "namespace": namespace_id,
                    "config": json.dumps(config.canonical()),
                    "instance": instance_id,
                },
            )
            row = (
                (
                    await context.session.execute(
                        text(
                            "SELECT status,receipt FROM app.demo_datasets WHERE tenant_id=:tenant AND id=:id"
                        ),
                        {"tenant": context.scope.tenant_id, "id": dataset_id},
                    )
                )
                .mappings()
                .one()
            )
            if row["status"] == "active":
                receipt = DemoReceipt.model_validate(row["receipt"])
                for existing_workspace in receipt.workspace_ids:
                    await authorize_workspace(context, existing_workspace, "manage_settings")
                    await privacy.require_consent(context, existing_workspace, "financial_data")
                return receipt
            workspaces: dict[str, UUID] = {}
            for spec in dataset.workspaces:
                business = (
                    BusinessInput(entity_type=spec.entity_type) if spec.type == "business" else None
                )
                workspace = await create_workspace(
                    context, WorkspaceCreate(name=spec.name, type=spec.type, business=business)
                )
                # The caller explicitly acknowledged this exact synthetic policy.
                # Existing/revoked datasets never receive an implicit regrant.
                await privacy.grant(context, workspace.id, "financial_data", consent_version or "")
                workspaces[spec.key] = workspace.id
            scope = WorkspaceScope(context.scope, "unified", tuple(workspaces.values()))
            registry = ProviderRegistry()
            registry.register("mock", "synthetic", DatasetProvider(dataset))
            gateway = ProviderGateway(registry)
            accounts = transactions = 0
            for source in dataset.connections:
                workspace_id = workspaces[source.workspace_key]
                connection = await gateway.connect(
                    context, scope, workspace_id, namespace_id, source.key
                )
                await context.session.execute(
                    text("SELECT app.demo_register(:id,:workspace,:connection)"),
                    {"id": dataset_id, "workspace": workspace_id, "connection": connection.id},
                )
                result = await gateway.import_snapshot(context, scope, connection.id)
                accounts += len(result.account_ids)
                transactions += len(result.transaction_ids)
            receipt = DemoReceipt(
                dataset_id=dataset_id,
                config=config.canonical(),
                workspace_ids=tuple(workspaces.values()),
                account_count=accounts,
                transaction_count=transactions,
            )
            await context.session.execute(
                text("SELECT app.demo_complete(:id,CAST(:receipt AS jsonb))"),
                {"id": dataset_id, "receipt": receipt.model_dump_json()},
            )
            return receipt
    except DBAPIError as error:
        raise database_error(error) from None


async def reset(context: VerifiedTenantTransaction, dataset_id: UUID, instance_id: str) -> None:
    check_context(context, instance_id)
    try:
        async with context.session.begin_nested():
            # Each SQL statement keeps its existing 1500ms deadline. Connection/
            # account locks make the remaining set finite; no batch commits.
            # A deferred DB guard rejects any commit before finalization, even
            # if a caller invokes the batch function without this service.
            while True:
                removed = (
                    await context.session.execute(
                        text("SELECT app.demo_reset_batch(:id,:instance)"),
                        {"id": dataset_id, "instance": instance_id},
                    )
                ).scalar_one()
                if removed == 0:
                    break
            await context.session.execute(
                text("SELECT app.demo_reset(:id,:instance)"),
                {"id": dataset_id, "instance": instance_id},
            )
    except DBAPIError as error:
        raise database_error(error) from None
