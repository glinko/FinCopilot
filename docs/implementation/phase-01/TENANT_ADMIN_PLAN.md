# PLAN-TENANT-ADMIN-001 — администрирование организаций

**Sidebar visual direction — 2026-12-09:** maintainer задал единый левый sidebar:
первая/раскрытая administrator group с собственными dashboards сверху, ниже все
tenant role groups и их dashboards/tools. [Navigation contract NAV-01–08](../../design/ROLE_BASED_SIDEBAR.md)
и TAD-17 уточняют click/keyboard/multi-expand/active context. Platform Operator
section требует собственной authority; раскрытие не назначает роль. Current code
не меняется. TAD каталог теперь содержит 17 stories; TAN-01 navigation уточнён.

**Дата / версия:** 2026-12-09 / 0.6.  
**Статус:** OPD-17–25 и их критерии приняты maintainer как продуктовые требования; остальной technical/pack baseline требует актуальной reconciliation. Реализация, phase acceptance и активация не заявляются.  
**Цель:** управлять жизненным циклом тенантов, брендом, функциями, регистрацией и dashboard presets; в собственном tenant разрешать admin accounts+transactions read и делегировать специализированные аналитические роли по принятому customer analysis agreement.  
**Baseline:** `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, `codex/p1-16-financial-taxonomy`; [planning report](reports/TENANT_ADMIN_MOCK_PLANNING_REPORT.md).

**Dashboard stories, 2026-12-09:** [25 user stories главного экрана оператора](../../design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md)
с observable acceptance и maintainer additions: pins, saved filters, assigned attention,
«В работе»/snooze и proposed [tenant statistics](TENANT_STATISTICS_PLAN.md).
OPD-17–25 зафиксированы как [accepted_product](../../design/OPERATOR_STORIES_17_25_ACCEPTANCE.md)
с поэтапными W1–W5 handoffs; OPD-01–16 имеют ранее поддержанное направление,
но не получают этим решением отдельного acceptance всех критериев. Это не новые
task IDs или готовая реализация. [Уточнённый draft TAD-01–17](../../design/TENANT_ADMIN_USER_STORIES.md)
и [TAN-01–08](../../design/TENANT_ANALYST_USER_STORIES.md) отражают новое product direction:
Tenant Administrator видит все authorized accounts+transactions своего tenant по роли.
Details/criteria новых редакций остаются discussion drafts; само это access direction
и admin default transactions уже прямо подтверждены пользователем.
[Текущий отчёт](reports/OPD_ACCEPTANCE_TENANT_STORIES_REPORT.md) сохраняет историю и проверки.

**Access amendment:** [role/agreement plan](TENANT_ANALYSIS_ACCESS_PLAN.md) и
[ADR-021 Proposed](../../decisions/ADR-021-tenant-analysis-access.md) заменяют прежнюю
product assumption «admin не может просматривать клиентские финансы» для своего tenant.
Current source/RLS остаются Owner-based до новой проверенной реализации; no bypass,
read-only/tenant/source/ownership/consent invariants не отменяются.

## 1. Состояние и переиспользование

Полноценная панель и management API не найдены. `tenant_routes.py` содержит только authenticated GET списка доступных организаций и GET защищённых настроек. `tenancy.py` знает `tenant_user`/`tenant_admin`, display name, built-in `orbit` logo, три color tokens и единственный feature metadata key `workspace_management`. Это не редактор tenant, entitlements или dashboard configuration.

Есть tenant/session generations, verified context, RLS, immutable identity и отдельные финансовые grants. В [архитектуре](../../architecture/MULTI_TENANT_ARCHITECTURE.md) partner management/full management portal отложены; [ADR-014](../../decisions/ADR-014-tenancy.md) принят только в foundational scope. Этот запрос добавляет предлагаемый ограниченный operational control plane, не объявляет commercial white-label suite готовым и не переписывает историческую acceptance.

Переиспользовать [tenant API](../../api/TENANTS.md), [access controls](../../security/ACCESS_CONTROL.md), существующие BFF/session/tenant/worker conventions и [Design System](../../design/DESIGN_SYSTEM.md). Не использовать Keycloak admin console как продуктовую панель tenant: identity realm administration и организация/продукт — разные обязанности. Панель не выдаёт браузеру DB/IdP credentials.

## 2. Два административных контура

Названия ниже — предлагаемые capabilities, не существующие roles/API. Их mapping и bootstrap надо принять в этапе A; нельзя молча добавить полномочия всем существующим `tenant_admin`.

| Операция | Оператор платформы | Администратор организации |
|---|---|---|
| Организации | Создать, найти, активировать/приостановить, архивировать конкретный tenant по control-plane authority | Прочитать и настроить только свой tenant в разрешённых пределах |
| Бренд | Задать допустимые assets/tokens, проверить/опубликовать или делегировать публикацию | Подготовить/предпросмотреть/опубликовать brand draft при отдельном разрешении |
| Capabilities | Управлять approved catalog и назначать tenant entitlements в пределах release/коммерческих прав | Включить/выключить лишь доступные этому tenant настройки |
| Дашборды | Публиковать versioned catalog templates/widgets и допустимые параметры | Выбрать defaults, порядок и допустимые виджеты из выданного набора |
| Регистрация | Разрешить доступные методы и верхние границы enrollment policy | Настроить own tenant open/invite/approval policy, рассмотреть заявки при отдельном праве |
| Администраторы | Назначить scoped tenant administrator и approved capability catalog без выдачи platform-wide customer read | Делегировать management и Statistics/Account/Transaction profiles в пределах own tenant authority |
| Финансовые данные клиентов | Нет нового blanket cross-tenant/raw доступа | Все authorized accounts+transactions своего tenant по роли, через customer analysis/source/purpose contract |
| Секреты и IdP | Только отдельные operational procedures, не form/API этой панели | Нет raw credentials, arbitrary issuer или глобального identity administration |
| Статистика | Только отдельно разрешённые tenant-level aggregate projections с metric purpose/privacy controls | Aggregate view отделён от identified account/transaction workspace, raw read требует соответствующей роли и agreement |

Оператор может видеть разрешённые cross-tenant **управленческие metadata**, не global financial query. Это отдельный capability-scoped путь с минимальной проекцией и аудитом, не отключение RLS или impersonation клиента. Tenant management context нельзя использовать как финансовый context. Права на финансовые workspaces/sources проверяются независимо, включая случаи, когда администратор сам является обычным клиентом.

## 3. UX и функциональный scope

### Platform console

- Пагинированный список организаций: name, public slug, management lifecycle, configuration revision, published/draft state, доступность методов. Поиск по разрешённым metadata; без customer balances, transaction counts, contact lists или global user search.
- Создание draft tenant, явное назначение первого администратора и безопасное принятие приглашения; без общего default-admin password, автоматического enrollment оператора или финансового workspace.
- Tenant detail с отдельными вкладками: Overview/Lifecycle, Brand, Capabilities, Dashboards, Registration, Administrators, Changes/Audit. Предлагаемые названия страниц не утверждают готовые маршруты.
- Publish показывает diff, затронутый tenant, expected revision, validation и последствия. Suspend/archive требуют причины и явного подтверждения; повтор после timeout сначала читает receipt.
- Личные закрепления, именованные saved filters и attention workflow: eligible ответственный, «В работе», личное напоминание. Эти изменения не дают новых tenant/financial прав и не прячут unresolved critical finding.
- Statistics выбранного tenant — [отдельный metric/privacy plan](TENANT_STATISTICS_PLAN.md), не browse клиентов/банковских записей. Текущий read-only tenant API ещё не выдаёт эти customer counts/derived projections.

### Tenant console

- Administrator account/transaction registry и dedicated specialist workspaces по [access plan](TENANT_ANALYSIS_ACCESS_PLAN.md); подлинные imported authorized records, без raw credential delegation, financial fact edits или cross-tenant scope.
- Явно выбранная организация, read-only unavailable fields и понятные причины ограничений платформы.
- Brand editor: display name, утверждённый logo asset, colors/tokens, allowed typography variant, публичные support/legal ссылки. Preview login/register/email template/dashboard на синтетическом контенте.
- Features: список доступных функций с причинами disabled — ещё не выпущено, нет entitlement, отключено tenant, недостаточно actor permission/consent. Панель не продаёт/покупает возможности автоматически.
- Dashboards: выбор утверждённого template, default CLASSIC/MODERN в разрешённом scope, порядок/visibility виджетов и допустимые параметры. Без произвольного SQL, JS, CSS, денежных формул и HTML; один financial engine.
- Registration: методы и policies из [PLAN-TENANT-REG-001](TENANT_REGISTRATION_PLAN.md), invitation/approval queue и делегированное управление admin access. Видимость контактов минимальна и purpose-scoped; не возникает доступ к global identity profile, login secrets или другим tenant memberships.
- Audit/history: понятные кто/что/когда/до-после/reason, с redaction; preview/validate/save/publish/error/conflict и keyboard/mobile состояния.

## 4. Контракты состояния и публикации

**Предлагаемая модель:** draft → validated → published revision с явным active pointer. Согласовать с существующими `tenant_version`/`settings_version`, не дублировать несовместимый revision engine. Бренд, product config и dashboards имеют schema/catalog versions и документированные совместимости.

- Save/publish требует authenticated management capability, exact tenant, текущих role/policy versions, Origin/CSRF, session generation, expected revision и idempotency key. Direct object access и write scope проверяются сервером и БД; нельзя изменить tenant ID или расширить capability через payload.
- Публикация атомарно активирует согласованный snapshot либо оставляет предыдущий рабочий snapshot. Validation включает asset safety, contrast, legal URLs, dependency capabilities, allowlisted methods и template/widget compatibility. Несовместимая конфигурация не публикуется частично.
- Public brand projection и protected configuration разделены. Draft preview — scoped/короткоживущий, не публичный URL с доступом к клиентским данным. Опубликованные assets immutable/versioned; удаление не ломает используемую revision.
- После publish invalidate/version caches и consumer events; stale tab получает conflict/reload, без lost update. Изменение registration policy инвалидирует старые enroll attempts согласно registration contract. Очередь доставки не применяет отозванные настройки без recheck.
- Restore previous settings создаёт **новую** revision, повторно проверяя текущие platform/security limits. Оно не восстанавливает revoked entitlements, заблокированного tenant, старые grants, OTP или sessions. Audit evidence не удаляется.
- Предлагаемые lifecycle values draft/active/suspended/archived нужно сопоставить с текущими DB enums/constraints перед миграцией. Archive не означает удаление financial data. Suspend прекращает новый signup и применяет согласованный access policy к существующим сессиям; не запускает remote bank deletion, export или уничтожение данных. Точный effect и повторная активация фиксируются в A.

## 5. Capabilities, dashboards и authentication policy

Effective availability = implemented/released platform capability ∩ permitted tenant entitlement/config ∩ actor permission ∩ applicable purpose consent. Config editor и server consumer используют один проверяемый catalog. Unknown/deprecated keys fail closed; прежний `workspace_management` metadata не превращается в глобальный bypass.

Provider credentials, live banking, paid refresh/history, AI processing, lending и production activation не включаются feature checkbox. Разрешение метода login не настраивает OAuth app/SMTP/SMS provider. Панель показывает delivery mode/readiness как server-derived status; tenant-admin не переключает protected environment в mock/live и не видит тестовые verification codes.

Dashboard template выбирает допустимые данные через существующий scoped API. Preview содержит synthetic fixture, а не реальные цифры случайного клиента. Удалённый виджет не отменяет server authorization; скрытый widget URL также защищён. Template migration хранит совместимость user preferences, defaults и допустимый fallback. Если функций не хватает, UI показывает truthful unavailable/empty, без подстановки чужих/demo финансов в обычный режим.

### 5.1. Tenant analyst direction — maintainer amendment

General admin control dashboard и role-specific Statistics/Account/Transaction panels
отдельны; все используют общие authorized APIs/calculations, brand/style сохраняются
независимыми. Signed/accepted analysis agreement, staff scoped grants и source rights
пересекаются; не делать `tenant_admin => bypass` в старых financial policies. Admin
accounts+transactions default уже задан пользователем и повторного подтверждения
не требует. Agreement/legal/provider/field/lifecycle contracts — реальные technical
решения, не ещё одно согласование user intent. A–E access extension координируется
с Phase1 registration/privacy и Phase2 analytics, без auto batch или reopening.

### 5.2. Preferences и attention workflow — maintainer additions

- Pins/order и saved filters принадлежат оператору. Сохраняются условия, не customer/statistics results; применение перечитывает текущую authority. Lost access скрывает tenant и invalidates кэш, устаревшие filter fields не расширяют запрос молча.
- Assignment/work status общий для конкретного finding в разрешённом management scope; assignee только active eligible actor. Scoped assignee directory не становится global customer list. Назначение не создаёт grants, delegated financial access или внешние сообщения.
- Source finding, assignment/workflow и personal snooze — разные состояния. Только проверка причины подтверждает resolved; new/recurring finding не наследует старое закрытие. Snooze не убирает unresolved count и critical overview; priority escalation/changed finding проверяется заново.
- Snooze хранит absolute timestamp и display timezone; reminder job повторно проверяет actor/tenant/finding generation, права, cancel/resolved и срок, не воскрешает старое уведомление. Внутреннее возвращение в attention достаточно для baseline; email/SMS/Slack не включаются автоматически.
- Concurrent assign/work-status/snooze updates versioned/idempotent, с минимальным аудитом shared изменений. Уход assignee делает назначение недействительным/требующим переназначения, не даёт другим скрытого доступа. Retention personal preferences и finding history входит в privacy assessment.
- Проверить private actor A/B preference isolation, tenant A/B, revocation, concurrent updates, due/cancel/timezone, priority escalation и source-resolved/new-generation reminder races. Synthetic clock/harness допустим только в test scope.

Статистика OPD-22–25 — отдельная capability/purpose-scoped extension. User request разрешает подготовку конкретного плана, не меняет принятую consent/retention/security policy и provider rights; до actual customer collection выполнить S0 decisions.

## 6. Этапы и размещение в roadmap

Этапы A–F — предлагаемые work packages, не task IDs, batch или изменение manifest graph. Каждое исполнение — одно bounded assignment после актуального delta audit. Независимые текущие задачи продолжаются по advisory policy.

| Этап | Deliverable / owner | Место |
|---|---|---|
| A | Reconciliation actual roles/schema; scoped control-plane authority, bootstrap, lifecycle decisions, catalog и audit contract; identity/security + maintainer | Phase1 extension, до management writer |
| B | Additive tenant management APIs, scoped first-admin invitation, concurrency/RLS, minimum platform list/detail/lifecycle; backend/operator | Phase1, рядом с enrollment foundation |
| C | Brand draft/validate/publish/preview, safe assets/public projection и registration settings; UX/backend | Phase1, общие contracts с P1-20 и registration plan |
| D | Versioned capabilities и tenant settings, downgrade/disable behavior; backend/domain | Phase1, только реально реализованные capabilities |
| E | Dashboard/template catalog и tenant presets, Classic/Modern UI; UX/analytics | Phase2 shared dashboard wave, без ожидания всех charts |
| F | Integration/negative/security/restore evidence, runbooks и release handoff; QA/operations | P1-21/25/26, Phase2 integration; Phase7 production gates |

Pins/filters/attention workflow включаются как bounded Phase1 admin work после соответствующих contracts, без ожидания stats/privacy research. Registry aggregate baseline координируется с Phase1; account/activity статистика — со scoped Phase2 [S0–S3 plan](TENANT_STATISTICS_PLAN.md). Не вводить full task tracker или automatic external notifications из этих additions.

Нужный operational admin UI не откладывается полностью до Phase8. Полный commercial partner portal, enterprise SSO/domains, billing, white-label SDK, tenant signup для любых организаций и произвольный visual builder остаются отдельными предложениями. Наличие административного плана не меняет scope принятых P0/P1 tasks; no P1-27, новый denominator или автоматический phase blocker.

## 7. Безопасность, данные и эксплуатация

- Предусмотреть отдельные management capabilities, high-assurance reauth/step-up для назначения admin, entitlements, publish и suspension по risk policy. Существующий dev login не выдаётся за готовую production MFA; Mock proof не удовлетворяет production assurance.
- Первое management authority создаётся только явным проверяемым operator bootstrap на owned synthetic environment, с минимальным сроком/назначением. Нельзя открывать admin console первому зарегистрировавшемуся пользователю или доверять email domain. Bootstrap/recovery не расширяют финансовый доступ.
- Backend/DB least privilege: минимальные management writers и metadata projections, tenant-consistent constraints, без app superuser/BYPASSRLS, изменения financial policies или широкого direct DML. Разделить platform management transaction от financial transaction, со сбросом контекста в pool.
- Нужный management audit расширяется отдельным purpose-scoped contract. Существующий audit API «own actor events» не открывается всем администраторам. Ограничить before/after разрешёнными metadata, исключить credentials, OTP, private customer contacts, provider payload и финансовые записи. Аудит публикуется атомарно с действием либо через recoverable transactional mechanism.
- Safe upload: MIME/size/dimensions, SVG sanitation либо отказ от active SVG, immutable asset references, no remote fetch/SSRF. CSP/контраст/accessibility проверяются; preview не исполняет tenant input.
- Synthetic two-tenant test fixtures, default-off rollout и неизменность existing UUID/settings. Additive migration от текущего свободного head, clean/nonempty upgrade и rollback/forward-fix. Отключение UI не заменяет deny server writes; исправление не сбрасывает БД.
- Не менять VM/ingress/DNS/shared realm, не создавать публичных admin endpoints/deployment или платные сервисы из этого planning run. Monitoring использует redacted management events, а не customer finance.

## 8. Проверочные сценарии и готовность

| Case | Обязательное доказательство |
|---|---|
| TA-01 | Только явный management actor получает console; обычный новый пользователь/forged role/first signup denied |
| TA-02 | Platform list/detail минимальны и не возвращают financial/customer/private identity data |
| TA-03 | Tenant-admin A не читает/пишет/preview tenant B; mixed/guessed IDs и nested assets/catalog denied |
| TA-04 | Management actor/admin не получает financial API/workspace/export/job bypass; реальная non-bypass RLS |
| TA-05 | Tenant create + first-admin invitation idempotent; no default password/implicit financial workspace |
| TA-06 | Admin delegation/revocation/last-admin recovery ограничены authority; lost role и queued request не повышают права |
| TA-07 | Draft/save/validate/publish/restore versioned; concurrent saves, timeout и retry не теряют обновления |
| TA-08 | Invalid logo/HTML/JS/CSS/URL/SSRF/oversized asset отклонены; safe immutable asset не ломает старую revision |
| TA-09 | Public brand обновлён после publish; private draft/secret settings не публичны, preview synthetic и scoped |
| TA-10 | Feature catalog/defaults/unknown keys и platform entitlement bounds enforced backend, не только disabled button |
| TA-11 | Live/AI/paid provider/issuer/mock-mode нельзя активировать checkbox или forged API payload |
| TA-12 | Dashboard preset/widget/parameters соответствуют catalog; no arbitrary code/SQL/financial calculation fork |
| TA-13 | Classic/Modern preview и destination совпадают по Money/permissions; user preferences fallback безопасен |
| TA-14 | Open/invite/approval и method policy publish влияет на новые/stale signup attempts без admin elevation |
| TA-15 | Suspend/archive/reactivate сохраняют историю и financial grants semantics; нет remote destructive side effect |
| TA-16 | CSRF/Origin/session generation/replay, role expiry и stale tabs защищают mutations |
| TA-17 | Audit actor/action/revision/reason корректны, atomic/recoverable, tenant-scoped и redacted |
| TA-18 | Cache/event propagation/worker retries/restore не восстанавливают revoked capability или старую authority |
| TA-19 | Clean + nonempty migration, existing tenant UUID/settings/read API и current registration regressions сохранены |
| TA-20 | Keyboard/mobile/screen reader/contrast/error/conflict и source-bound operational receipts по фактическому runtime |

Acceptance: применимые A–F deliverables реализованы в согласованном scope, TA evidence привязана к source/schema/config, минимум два isolated tenant, отсутствие financial/admin bypass, опубликованный бренд и разрешённые функции видны в обычном UI. Для Phase1 slice dashboard management может быть явно отложен до E, но весь proposal тогда не объявляется completed.

Existing checks из актуального README/Makefile — verify, integration, security, browser плюс management-specific harness и реальная PostgreSQL. План не утверждает их запуск/успех. Independent phase acceptance и отдельная deployment/release authorization сохраняются.

## 9. Handoff и решения

До B принять mapping management capabilities, bootstrap/first admin, suspension effects и публикационную политику: кто может publish own brand/entitlements, где нужен отдельный reviewer. Предлагаемый baseline: platform ограничивает entitlement/catalog, tenant-admin публикует только делегированные own-tenant настройки; sensitive authority не self-approved. Product/security owners фиксируют конкретные исключения и step-up policy в A.

Согласовать P1-20 UI, P1-21 erasure/audit retention, P1-25/26 integration/phase handoff, Phase2 dashboard presets. [Регистрация](TENANT_REGISTRATION_PLAN.md) использует этот control plane для settings/invitations, но её isolated tests могут получать явные fixtures до UI. [Mock delivery plan](REGISTRATION_MOCK_DELIVERY_PLAN.md) позволяет разработку без SMTP/SMS provider, не включает их через tenant checkbox.

Обновлять при реализации tenant API/OpenAPI/client, role/access/threat contracts, asset/catalog schemas, operations runbook, audit/retention и Design System. Не резервировать migration/ADR ID из proposal. Следующий шаг — одно bounded A assignment; конкретный planning baseline ещё должен пройти независимый review. Чужие изменения и принятые завершения сохраняются.
