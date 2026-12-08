# FinCopilot Modern — Dashboard Gallery

All illustrations use **English UI text and synthetic example data**. These are proposed wireframes, not screenshots of a deployed Modern interface.

[Read the full implementation specification](FinCopilot_Modern_Design_EN.md).

## Desktop Present

The default perspective on ordinary entry into Modern: actual account observations, debt, data freshness, and review tasks. Planned income is excluded from actual balances.

[![Desktop Present dashboard](assets/present.png)](assets/present.png)

[Open full-size Present PNG](assets/present.png) · [Read Present requirements](FinCopilot_Modern_Design_EN.md#dashboard-present)

## Desktop Past

Transactions, filters, category suggestions, review, and decision history. Source facts and user interpretations remain distinct.

[![Desktop Past dashboard](assets/past.png)](assets/past.png)

[Open full-size Past PNG](assets/past.png) · [Read Past requirements](FinCopilot_Modern_Design_EN.md#dashboard-past)

## Desktop Future

Baseline forecasting, alternative scenarios, upcoming events, and contextual Copilot. Scenarios do not mutate actual accounts.

[![Desktop Future dashboard](assets/future.png)](assets/future.png)

[Open full-size Future PNG](assets/future.png) · [Read Future requirements](FinCopilot_Modern_Design_EN.md#dashboard-future)

## Mobile Past / Present / Future

Single-column cards, bottom navigation, and Copilot access from every perspective. Ordinary entry opens Present.

[![Mobile Past, Present, and Future dashboards](assets/mobile.png)](assets/mobile.png)

[Open full-size mobile PNG](assets/mobile.png) · [Read mobile requirements](FinCopilot_Modern_Design_EN.md#dashboard-mobile)

## Financial Event lifecycle

[![Financial Event lifecycle](assets/lifecycle.png)](assets/lifecycle.png)

[Open full-size lifecycle PNG](assets/lifecycle.png) · [Read lifecycle requirements](FinCopilot_Modern_Design_EN.md#event-lifecycle)

## Shared architecture

[![Classic and Modern shared architecture](assets/architecture.png)](assets/architecture.png)

[Open full-size architecture PNG](assets/architecture.png) · [Read architecture requirements](FinCopilot_Modern_Design_EN.md#shared-architecture)

## Reusing this package

Keep both Markdown files and the `assets/` folder together. Links are relative so the package can be moved into a repository without changing local paths. Public URLs require a separate hosting or repository publication step; this package does not perform that step.
