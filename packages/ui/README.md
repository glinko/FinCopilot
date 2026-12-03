# Shared UI foundation

`@fincopilot/ui` provides a typed, source-owned Button with Radix Slot,
class-variance-authority and Tailwind, following shadcn/ui-compatible structure.
It has explicit variants, disabled behavior and visible keyboard focus. No
financial calculation, token handling or authorization belongs in this package.

Neutral tokens are provisional; [UI conventions](../../docs/design/UI_FOUNDATION.md)
record routes/states/accessibility and P0DOC-003's broader design-system proposal.
Keep future components consistent with readable exact values and honest
unavailable/error states; do not treat presentation choices as final brand approval.
