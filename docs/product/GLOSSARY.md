# Financial domain dictionary

The [end-user context contract](END_USER_ACCESS.md), recorded 2026-12-08, separates
Personal, Household and Business purpose from authorization. Household means an
explicit financial context, not permission to every member's private account.
Business means a selected entity context, not automatic accounting/tax treatment
or personal-source disclosure. Unified remains a computed same-tenant authorized
selection; it does not create ownership, consent or a bulk-write permission.
The historical implementation vocabulary below retains its source-bound scope.

Implemented vocabulary for P0-06/07. See [domain contract](../architecture/FINANCIAL_DOMAIN.md).

| Term | Meaning and boundary |
|---|---|
| Workspace | Authorization container: personal, household or business. Owner permission is implemented; other roles fail closed. |
| Unified | Computed authorized selection, never a stored workspace or permission grant. |
| Connection | Synthetic link with tenant/provider-configuration namespace and preserved actor UUID; no credential, inferred upstream profile or consent assertion. |
| Account | Stable canonical UUID plus scoped external identity. Legal ownership and personal/business/mixed usage are independent. |
| Source workspace | Permission boundary of the account and its facts. Attribution to another workspace does not disclose the source. |
| Transaction | Stable identity, current source revision and independent decision generations. Not a mutable provider payload. |
| Source version | Immutable reported amount/sign/date/status/merchant/category, with local recording time. A correction appends history. |
| Money | Signed int64 minor units with explicit supported currency/exponent. JSON amounts are strings. |
| Debit / credit | Canonical outflow negative / inflow positive. Sign does not establish expense, income or tax treatment. |
| Classification | Interpretation of purpose/category/economic type/tax review, separate from bank facts. |
| Provenance | Origin of an interpretation; user confirmation is distinct from model/rule/provider suggestions. Unknown confidence is null. |
| Allocation set | One atomic, versioned set of signed parts conserving source amount/currency exactly. |
| Allocation destination | Authorized attribution target, never a grant to read the source transaction or account. |
| Needs review | A material source correction invalidated an active split; preserved history must be reconsidered. |
| Balance observation | Independently reported current/available/credit values and optional observation time. Missing is unknown, never zero. |
| Available cash | Provider-reported available balance for a cash account; not inferred from history or available credit. |
| Liability / available credit | Debt and borrowing capacity; distinct from cash, income and net worth. No aggregation is implemented. |
| Tax candidate | A review state, not a claim of deductibility or professional approval. |

Future consent, shared-account access, transfer matching and expense evidence require
their own approved contracts; these definitions do not implement them.

CR-0001 vocabulary: Tenant is an organization isolation/contract boundary, not a financial workspace or legal owner. Tenant membership permits supported organization operations only; workspace/source permission and consent remain independent. A verified tenant scope binds actor, tenant and authoritative lifecycle generations. A feature/brand setting is metadata, never a permission grant. No cross-tenant Unified or financial link is allowed.

Provider namespace: immutable tenant/provider/environment/configuration identity.
An opaque configuration reference is metadata, not a credential or financial grant.
Mock/synthetic is the only implemented environment. Revocation stops new ingestion;
Owner access to preserved history is separately authorized.
