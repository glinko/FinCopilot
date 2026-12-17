# Dashboard presets in isolated development

Use the synthetic identity stack at http://localhost:13000. Select an active
organization and open **Dashboard presets** under **Tenant Administrator**.
The web origin check limits discovery. The API and database independently
check environment, current session and membership. A platform role alone
does not give access. Shared review has no editor rollout.

1. Start with Overview, Cash focus or Review focus. Customize the order,
   visibility and spacing of Financial metrics, Safe to spend and Insights.
   Leave at least one section visible. Density affects spacing only.
2. Validate and preview. The five-minute preview uses synthetic content
   and does not read an account. Saving a draft does not change Today.
3. Confirm the organization before publishing. A competing update invalidates
   the edit. Reload and compare before saving again. Do not retry a stale edit.
4. Check Today with an independently authorized source. Empty workspaces
   remain empty. Changing a layout cannot change money, consent, mode or access.
5. Restore a compatible publication from history to create a new revision.
   The editor lists up to 25. Disabled analytics has no effective layout.
   After entitlement, publication generation or recovery changes, review
   the built-in layout and publish a new draft if needed.

## Operations

The generated API exposes GET/POST /api/v1/dashboard-presets and its
/navigation child. Navigation stores only the current user's group state
and selected tool in that organization. It cannot activate unavailable tools.
The [P2-34 destinations](ORGANIZATION_OVERVIEW.md) extend the original
member management and preset links on the isolated stack. A missing staff group can also mean
that no eligible delegation was found within the bounded selection. Check
authority at the destination. Never infer data access from a navigation item.

Apply p250_0066 after p249_0065. The journal and personal state are private
presentation metadata in the isolated test database. Use forward repair or
protected recovery with the existing management quarantine before reopening
traffic. It rotates the generation so restored preferences and publications
cannot restore authority. Do not downgrade or manually reinstate old receipts.
Do not log commands, proof values, identities or financial payloads.
