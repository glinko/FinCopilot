# PLAN-TENANT-REG-001 — регистрация и вход у тенанта

**Accepted end-user scope, 2026-12-09:** [USR-01–04](../../design/END_USER_USER_STORIES.md)
describes branded entry, authentication, identified-data analysis agreement and
financial onboarding from the customer's perspective; USR-18–20 covers connection/
authorization/export/deletion lifecycle. All USR-01–20/60 criteria are [accepted_product](../../design/END_USER_REQUIREMENTS_ACCEPTANCE.md),
with U1–U6 handoff and no repeat approval for unchanged product behavior. This is not
a new runtime role/purpose contract, vendor test pass or provider activation. Staff
access disclosures follow the confirmed tenant-admin/analyst target; privacy is
cross-cutting from initial capture, and missing SMTP/SMS does not block mock-first slices.

## Maintainer analysis-agreement amendment — 2026-12-09

[Tenant analysis access](TENANT_ANALYSIS_ACCESS_PLAN.md) records the updated product
target: Tenant Administrator reads all authorized customer accounts+transactions in
its own tenant; delegated specialist roles use separate dashboards. Registration/
onboarding includes a versioned analysis agreement that clearly names identified
staff account/transaction access, organization, purpose, fields/scope and lifecycle.
It is not merely a promise of unnamed aggregate statistics.

Persist minimal customer/tenant/document/version/acceptance evidence; do not accept
for users, backfill legacy agreements or treat login/bank OAuth as this authorization.
Current/future imported sources are covered only by effective agreement and provider
rights; lost authority stops new staff reads and stale jobs/cache. Legal wording,
e-sign proof, notices, rights/retention and exact schema/purposes remain concrete
implementation decisions. Product intent is explicit; current consent code is unchanged.
Earlier admin-metadata-only statements below describe the preceding product baseline.
Mock/local flows must exercise the agreement/role lifecycle with synthetic data,
not mark real customer agreements accepted. See [ADR-021 Proposed](../../decisions/ADR-021-tenant-analysis-access.md).

**Версия / дата:** 0.2 / 2026-12-08.  
**Статус:** proposed implementation baseline; подготовка и добавление плана прямо поручены maintainer. Независимое принятие конкретной planning revision и разрешение реализации ещё не записаны.  
**Цель:** пользователь открывает брендированную страницу организации, регистрируется по email или телефону либо входит через Google, Apple или Facebook и безопасно получает собственный разрешённый контекст внутри этой организации.  
**Baseline:** `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, `codex/p1-16-financial-taxonomy`; [planning report](reports/TENANT_REGISTRATION_PLANNING_REPORT.md).

**Дополнение по последующему запросу maintainer:** [mock delivery plan](REGISTRATION_MOCK_DELIVERY_PLAN.md)
задаёт local/CI регистрацию без внешних email/SMS сервисов; [admin console plan](TENANT_ADMIN_PLAN.md)
задаёт управление tenant, branding, capabilities и dashboard presets. Новая проверка/impact
фиксируется в [отчёте дополнения](reports/TENANT_ADMIN_MOCK_PLANNING_REPORT.md), исходный planning report остаётся историческим evidence.

## 1. Что означает тенант

Тенант — организация, действующая на общей платформе под собственным брендом, и одновременно договорная и техническая граница изоляции. Первый FinCopilot — такой же явный first-party tenant. Для каждого зарегистрировавшегося клиента отдельный tenant автоматически не создаётся. Внутри tenant находятся пользователи с явным членством, их финансовые workspaces и отдельно проверяемые grants/consents. Организация-тенант и business workspace клиента — разные сущности.

| Слой настройки | Содержание | Ограничение |
|---|---|---|
| Brand profile | Display name, утверждённый логотип, цвета, типографические варианты, публичные контакты и ссылки на документы | Валидируемые tokens/asset references, без произвольного HTML/JS/CSS и удалённой загрузки логотипов |
| Product configuration | Доступные функции, способы входа, навигация, default dashboard и разрешённые варианты CLASSIC/MODERN | Только реализованные и разрешённые платформой capabilities; это отдельная настройка, не право из брендбука |
| Dashboard configuration | Выбор/порядок утверждённых виджетов, templates и defaults для пользовательских финансов | Общий server-side financial engine; никакого tenant-supplied executable code/SQL или новой формулы Money |
| Enrollment policy | Открытая регистрация клиентов, приглашения либо одобрение заявки | Правила проверяет сервер; staff/admin роли через публичную регистрацию не выдаются |
| Authorization / consent | Конкретные workspaces, accounts, sources, exports и обработка данных | Membership, бренд и admin role не предоставляют финансовый доступ |

В этом плане «свои дашборды тенанта» означает настроенную организацией оболочку **для отображения разрешённых пользователю данных**. Обзор финансов всех клиентов, межтенантные отчёты и доступ сотрудников к клиентским счетам не подразумеваются. Отдельно выданный scoped financial grant должен проходить существующие проверки. Один человек может состоять в нескольких tenant; переключение не объединяет финансовые данные и не переносит bank authorization автоматически.

Основа: [ADR-014](../../decisions/ADR-014-tenancy.md), [multi-tenant architecture](../../architecture/MULTI_TENANT_ARCHITECTURE.md), [tenant API](../../api/TENANTS.md), [Design System](../../design/DESIGN_SYSTEM.md).

## 2. Сверка с фактической реализацией

| Компонент | Есть | Требуется |
|---|---|---|
| `/login`, `/register`, AuthShell | Общий development экран FinCopilot | Брендированная entry page, доступные методы и состояния регистрации |
| Keycloak / BFF | Hosted register/login; code + PKCE/state/nonce, issuer/audience validation, HttpOnly sessions | Проверенная конфигурация production-like test flows, lifecycle/recovery и social broker |
| Локальная identity | UUID по immutable issuer+subject; verified email optional | Сохранить mapping; phone-only и external login не обязаны возвращать email |
| Email | Dev username/email/password; hosted registration проверялась | Доставка, подтверждение адреса, email login, reset/change и защита от enumeration |
| Phone | Подключённый SMS flow не найден | Проверка номера, регистрация/вход, смена/восстановление и delivery provider |
| Google / Apple / Facebook | Настроенные интеграции и real flow evidence не найдены | Отдельная настройка, проверка contracts и реальный разрешённый тест каждого |
| Tenant branding | Защищённые metadata и минимальные built-in theme tokens после входа | Отдельная явно публичная brand projection до входа; безопасный brand context на IdP странице |
| Membership | Проверяемый chooser; новая identity имеет zero memberships | Явная enroll operation, invitations/approval, idempotence и роли |
| Session / financial isolation | Tenant selection, scope generation, RLS, отдельные grants | Сохранить инварианты при enrollment/linking/recovery и новых публичных endpoints |

Исходники для будущего delta audit: `auth_routes.py`, `oidc.py`, `identity.py`, `sessions.py`, `tenant_routes.py`, `tenancy.py`, `browser_tenants.py`, `AuthShell`, `TenantProvider`, `scripts/configure-oidc.py` и hosted identity harness. Текущая dev-конфигурация включает регистрацию отдельным managed configure step, но отключает password reset; [runbook](../../development/IDENTITY.md) прямо описывает отсутствие email delivery и unverified registration email. Старый realm JSON сам по себе не описывает итоговое managed состояние.

Это инспекция source и прежних отчётов, не новый live вход или проверка доставки. Исторические отчёты сохраняются; ни один новый метод этим документом не объявляется работающим.

## 3. Размещение в roadmap и границы

**Приоритет:** высокий до открытого onboarding клиентов и tenant-branded beta. Identity/enrollment foundation — предлагаемый отдельный bounded extension Phase1, рядом с P1-20 и с handoff в P1-21/25/26. Не ждать Phase6 монетизации или Phase8 commercial white label. Поддержка брендированных финансовых dashboard templates координируется с Phase2 / PLAN-UI-MODERN-001 и не должна задерживать базовую регистрацию.

Базовые email/brand/enrollment строятся сначала; phone и три social метода — следующие отдельные проверяемые срезы. Частичный релиз честно показывает только готовые разрешённые методы. Полная поддержка этого запроса означает готовность **всех пяти** методов, восстановления/привязки и enrollment; частичный срез не закрывает весь proposal.

Production delivery, реальные финансовые данные, публичное включение и эксплуатационные требования передаются Phase7/release review. Это не делает основной enrollment задачей только Phase7. У плана нет новых manifest task IDs, hard edges или изменения denominator; P1-17 остаётся текущим continuation. P1-03–16 не переоткрываются автоматически, и независимая работа не блокируется наличием предложения.

Вне текущей реализации-предложения: enterprise SAML/partner-managed issuers, создание организаций любым посетителем, полный partner admin portal, billing, маркетинговые SMS, произвольный dashboard builder/code plugins, cross-tenant transfer, live banking. Custom domains и tenant-owned Google/Apple/Meta app registrations — отдельное расширение после доказательства domain ownership и operating model; начальный сценарий работает на контролируемом платформой origin с tenant path. Выбор delivery vendor, оплачиваемые SMS, DNS/ingress, изменение shared realm или публикация не разрешены одним планированием.

### 3.1. Mock-first разработка без внешней доставки

По явному запросу maintainer L0 unit/contract и L1 real internal integration с mock email/SMS delivery — первый рабочий этап. Отсутствие SMTP/email sender или SMS provider не блокирует UI, verification, recovery, invitation/enrollment и owned browser E2E. [Mock plan](REGISTRATION_MOCK_DELIVERY_PLAN.md) определяет typed adapters, защищённый test inbox, 18 MR cases и переход L0/L1 → L2 actual delivery → L3 release.

Mock подменяет transport доставки, а не verification/authorization: настоящий verifier проверяет одноразовый код/link, TTL, purpose, rate limits и tenant context. Captured messages доступны только scoped synthetic test harness; их нет в обычной админ-панели. Production/release configuration запрещает mock adapters, test issuer и inbox; real provider errors не переключаются автоматически на mock. Редкие social outcomes допускают отдельно помеченные offline stubs, не реальную готовность Google/Apple/Facebook.

До provider setup можно закрывать проверенные **mock/internal-integration срезы** с явным scope. Полная реальная поддержка пяти методов и исходные TR obligations остаются непроверенными до соответствующего L2 evidence. Никакого обхода verification, общих фиксированных кодов или финансовых security gates это дополнение не разрешает.

## 4. Предлагаемый путь пользователя

1. Открывает, например, `/t/{public_slug}/login` на контролируемом платформой origin. Это иллюстрация маршрута, не обещание готового endpoint. Сервер находит только опубликованный активный brand profile, показывает организацию, privacy/terms/support и доступные методы.
2. Выбирает email, телефон, Google, Apple или Facebook. Сервер создаёт короткоживущий browser-bound attempt с tenant ID, policy/brand version, purpose, фиксированным redirect и разрешённым методом. Slug, Host, `tenant_id`, email domain и внешний claim не являются grant.
3. Завершает hosted authentication/verification. Email path: адрес + пароль, подтверждение адреса; email magic link не требуется для baseline. Phone path: номер + одноразовый SMS-код для регистрации и повторного входа. Коды и пароли обрабатываются в утверждённом identity boundary, не финансовым API/логами.
4. Для существующего пользователя предлагает вход/явную безопасную привязку вместо автоматического слияния по email/телефону. Социальный аккаунт может не предоставить email; запрос дополнительного контакта оправдывается конкретной функцией, без обязательного сбора обоих контактов.
5. Показывает организацию, применимые документы и явное действие «Присоединиться». Сервер повторно проверяет актуальные registration policy, identity assurance, invitation/approval, tenant lifecycle и выбранный scope.
6. Атомарно создаёт минимальное разрешённое членство либо заявку. После accepted enrollment отдельно выбирает/подтверждает active tenant через существующий session-generation protocol; при timeout восстанавливает результат, не повторяет слепо запись.
7. В новом tenant onboarding идемпотентно создаёт только собственный разрешённый workspace/Owner-grant по существующему контракту. Затем показывает tenant template и пользовательские данные из scoped API. Банковское подключение и consent — отдельный добровольный этап; регистрация сама не вызывает Plaid/Quiltt.

Reject/closed/pending/cancel/expired/provider outage имеют понятные отдельные состояния. Возврат из IdP в другой tenant или устаревшая вкладка не меняют членство молча. Отказ присоединиться не удаляет глобальную identity. Предлагаемый open enrollment разрешает клиентскую роль только при явно опубликованной политике tenant; invite-only — безопасный default до такого разрешения.

## 5. Этап A — решения, контракты и mapping

**Owner:** identity/security + product/tenant owner; material decisions — maintainer.

- Зафиксировать текущие source/schema, deployed identity version, managed realm/client/config и поддерживаемые upstream contracts. Существующий isolated harness pin `Keycloak 26.8.2` не доказывает версию shared runtime и не даёт право на upgrade.
- Подготовить scoped ADR amendment/новый ADR на свободном ID: public brand publication, enrollment role mapping, identity lifecycle, email/phone delivery, social application ownership и per-tenant method allowlists. Не переписывать ADR-014 или прежнюю identity evidence. ADR-008 сейчас Proposed; не объявлять его accepted задним числом.
- Рекомендуемый baseline: сохранить единый доверенный Keycloak issuer/BFF и стабильный local subject; upstream identity broker связывает social credentials с существующим subject при доказанной привязке. Не создавать realm на каждый tenant или новый issuer по входному query. Google/Facebook support проверять на pinned версии; готовность Apple и SMS не предполагать встроенной: проверить совместимый поддерживаемый extension/broker, поддержку, лицензирование и security maintenance до выбора.
- Определить явное соответствие customer membership существующим roles. Если текущая модель не позволяет отделить customer от staff/tenant-admin, подготовить additive model/API proposal с least privilege до первого enroll writer.
- Выбрать approved email/SMS delivery boundary, страны/номера, test credentials/recipients, abuse quotas, ожидаемую стоимость и recovery/step-up policy. Рекомендация: US-first phone rollout; расширение по странам отдельно. Не покупать сервис/номер и не отправлять SMS сейчас.

**Выход:** reconciled reuse/gaps, identity/role/purpose matrix, конкретные решения и отдельные bounded assignments. Неопределённость Apple/SMS блокирует затронутый method, а не независимый email/brand draft.

## 6. Этап B — публичный brand entry и безопасный auth context

**Owner:** tenant/backend/frontend/UX.

- Ввести отдельную versioned **public** projection: только опубликованные display name/asset/tokens/support/legal links и безопасные method descriptors. Не делать существующий authenticated `/settings` публичным; membership list, внутренние IDs/config, clients/secrets, billing и частные feature settings не выдавать.
- Разрешать только утверждённые локальные/платформенные assets, MIME/size/SVG sanitation и безопасные URL. Branding tokens не допускают CSS/JS injection; темы остаются accessible, mobile и keyboard compatible. Не добавлять tracking pixels автоматически.
- Tenant context подписан/хранится server-side, связан с browser transaction и TTL, проверяется на callback и final enrollment; одноразовые nonce/state/PKCE и точные redirects сохраняются. Клиент не выбирает issuer, broker alias, credentials, template path или произвольный return URL.
- Подтвердить бренд на всех наших login/register/verify/reset/pending/error страницах и поддерживаемых hosted IdP themes. Google/Apple/Meta могут показывать собственный UI и approved app identity; не обещать полностью tenant-branded vendor screen. Shared-platform app name показывать прозрачно, без имитации tenant-owned app.
- Suspend/unpublish/policy update инвалидируют новые enroll attempts. Public cache не содержит user-specific состояния; protected pages no-store, sensitive query/callback redacted, referrer policy исключает утечку кодов/приглашений. Cold/deleted slug возвращает нейтральный результат без частных metadata.

## 7. Этап C — enrollment, invitations и изоляция

**Owner:** backend/domain/security; reuse tenant/workspace/session contracts.

Поддержать policies `closed`, `invite_only`, `approval_required`, `open_customer` как предлагаемые значения с явной публикацией/аудитом. Общее включение регистрации в Keycloak не включает open enrollment всех tenant.

- Enroll writer требует authenticated verified identity, текущий tenant/policy, явное согласие, Origin/CSRF и browser-bound attempt. Проверки server-side, RLS и least-privilege writer/FKs обязательны; не открывать общий membership CRUD посетителю.
- Invite — scoped, случайный, короткоживущий, одноразовый bearer artifact, в хранилище hash; привязан к tenant, назначению и allowlisted минимальной роли. Если адресный, принять только после проверки конкретного контакта. Пересылка не даёт произвольной смены адресата, роли или tenant. Секрет не отправлять в analytics/referrers/logs. Эмитент имеет только enrollment permissions, без financial admin bypass.
- Approval создаёт pending request; reviewer не может расширить собственные grant powers. Чёткие approve/reject/revoke, reason codes, timestamps и redacted audit trail, ограничение очереди/notification spam. Issuer/subject нельзя редактировать из заявки.
- Уникальность `(tenant,user)`, concurrent acceptance, consumed invite и повторный POST проверяются атомарно. Enrollment, request, workspace provisioning и notification имеют отдельные идемпотентные состояния/outbox; частичный отказ не оставляет избыточных прав.
- Terms/privacy версии и принятие записывать с минимальными данными; marketing opt-in и financial-data consent независимы. Изменение policy во время callback не разрешает старую открытую регистрацию.
- Existing membership/revoked/suspended повторно проверяется. Новая self-registration не обходит прежнюю блокировку и не повышает роль. Logout, active-tenant switch и revocation обновляют поколения/кэши; old requests/queued enrollment не восстанавливают доступ.

Lifecycle: уйти из организации, suspend membership, удалить tenant-scoped данные и удалить глобальную identity — разные действия. Действие tenant-admin не удаляет аккаунт/контакты и memberships в других tenant. Восстановление global identity не снимает tenant bans и не восстанавливает отозванные grants. Банковские связи и история между tenant не копируются.

## 8. Этап D — email, телефон и восстановление

**Owner:** identity/backend + delivery/operations/security.

Начать с mock delivery adapters и test inbox по [L0/L1 plan](REGISTRATION_MOCK_DELIVERY_PLAN.md), без внешнего SMTP/SMS account. Реальные sender/provider подключаются следующим отдельно проверяемым срезом через тот же contract. При отсутствии inject point в pinned Keycloak согласовать identity-side capture/локальный protocol sink, а не второй custom password engine.

### Email

- Hosted email+password registration/login с подтверждением адреса до enrollment, если этот контакт является основанием допуска. Для всех email signups требовать verification; не считать введённый адрес проверенным. Existing username-only dev accounts сохраняют UUID и согласованный совместимый путь.
- Пароли, policies и hashing в identity provider. Без кастомной password table в financial app. Email normalization документирована; не объединять адреса по Gmail dots/plus, display name или domain.
- Одноразовые verify/reset/change links с purpose/audience/browser constraints где применимо, TTL, атомарным consume и одинаковыми публичными ответами для неизвестного/известного адреса. Scanner-prefetch GET не потребляет авторизацию на изменение без подтверждающего действия.
- Настроить approved outbound sender, DNS authentication/deliverability и tenant-branded templates. Reset и email change требуют lifecycle/reauth policy, оповещают прежний verified канал и не изменяют memberships. Повтор отправки ограничен, bounce/outage показаны честно.

### Phone

- E.164 normalization без номера как immutable identity; первичное доказательство владения SMS-кодом, а не вводом строки. Phone-only signup/login должен работать без придуманного email и без общего номера-идентификатора для разных пользователей.
- Предлагаемый challenge baseline: минимум 6 случайных цифр, TTL не более 5 минут, максимум 5 проверок на challenge, resend cooldown не менее 60 секунд; итоговые caps утверждаются в A и versioned config. Reissue инвалидирует прежний код и не сбрасывает общий failure budget.
- Rate limits на account/contact hash, IP/device, tenant и глобальный бюджет, защита SMS pumping, concurrency/replay и enumeration. Дешёвое введение кода не означает bypass защиты. Значения OTP не логируются; сохраняется только ограниченный verifier, не plaintext/долговечный hash низкоэнтропийного кода без ключа.
- SIM swap, porting и recycled/shared numbers учитываются. Смена/добавление номера и recovery требуют доказательства существующего аккаунта и независимого recovery/step-up policy; один новый SMS не даёт takeover чужой identity. Недоступный номер не заставляет удалять аккаунт; предусмотрены заранее настроенные альтернативные способы.
- Для phone-only identity до подключения финансовых источников настроить независимый recovery/step-up method, например passkey либо TOTP с recovery codes, без обязательного email. При рискованном новом устройстве/смене SIM/номера требовать этот дополнительный proof; не обещать, что проверка SMS сама устраняет риск повторной выдачи номера.
- SMS-only вход не считается phishing-resistant MFA или достаточным подтверждением для staff/admin, смены authenticator и чувствительных действий. Определить проверенный passkey/TOTP/recovery-factor step-up для таких операций; отсутствие нужного assurance блокирует их. Phone и email не являются KYC или банковской авторизацией.

Delivery vendor получает минимальные recipient/template данные, без балансов/транзакций. Verification/recovery не используются для маркетинга. Отдельно определить retention/contact encryption, masked UI и удаление из delivery logs/backups по утверждённой политике.

## 9. Этап E — Google, Apple и Facebook; безопасная привязка

**Owner:** identity/provider + security; владельцы приложений/ключей — platform operator.

| Метод | Обязательный срез | Особая проверка |
|---|---|---|
| Google | Approved app/client, exact callback, минимальные login scopes, broker signature/issuer/audience/nonce validation | `sub` — external identity; email/`hd` не grant организации; denied consent и unavailable email |
| Apple | Проверенный совместимый broker/extension, Services ID/domain/return URL, ключи и rotation, supported callback/cookie semantics | Private relay, отсутствие name/email на повторном входе, signing key expiry/revocation; нельзя парсить relay как реальный адрес |
| Facebook | Approved app configuration, pinned supported API/broker, minimal login permissions и token validation через соответствующий protocol | Cancel/partial permissions/missing email, app-scoped identity, expired/revoked credential, test-role versus published availability |

Не навязывать единый OIDC wire contract Facebook и Apple: upstream особенности завершаются внутри проверенного broker; приложение продолжает доверять только своему issuer. Не сохранять social access/refresh tokens в financial DB или browser storage и не запрашивать friends/posts/contacts/advertising permissions. Provider buttons скрыты/disabled до фактической конфигурации tenant и проверки метода. Не имитировать social login локальным email input.

Account linking — отдельный flow: текущая identity reauth + доказательство нового authenticator, transaction-bound nonce, конфликт/unique external subject и атомарная привязка на стороне identity boundary. Совпадающий verified email из social provider **не** разрешает auto-link/merge, tenant enrollment или импорт финансов. Существующий UUID/issuer/subject приложения сохраняется; два занятых аккаунта требуют отдельной reviewed recovery procedure, без автоматического объединения данных.

Unlink нельзя оставлять без проверенного рабочего authenticator/recovery method; смена провайдера не теряет tenant memberships и историю. Revocation/смена ключа не означают локальное удаление финансов. Public logout и sensitive linking/recovery invalidation имеют явно документированные пределы; не обещать моментальную глобальную ревокацию, пока она не реализована/проверена.

## 10. Этап F — onboarding и tenant dashboard configuration

**Owner:** UX/frontend/domain; shared P1-20 и Phase2 handoff.

- Вход, registration, verify, consent/join, pending approval, invite/error/recovery и first-run screens используют общие доступные компоненты CLASSIC/MODERN; стиль не меняет разрешения или смысл сумм.
- Результат enrollment и own-workspace provisioning отображается достоверно. Accounts/balances/history приходят из существующего authorized API; empty state не подставляет demo/чужие финансовые записи.
- Tenant выбирает утверждённые dashboard templates и доступные capabilities. Эффективная доступность = platform release ∩ tenant entitlement/config ∩ actor permission/consent; server enforcement. Пользовательские layout preferences ограничены разрешённым набором и не раскрывают скрытый виджет через URL/API.
- Phase2 может предложить composable widgets/presets и tenant defaults без fork frontend или финансового движка. Полный визуальный редактор, tenant-authored calculations и Professional persona не включаются автоматически. Dashboard configuration не обязательна для закрытия базового email enrollment slice, но brand-aware destination входит в end-to-end acceptance.

## 11. Этап G — проверка, эксплуатация и критерии готовности

**Owner:** QA/integration/security; независимая phase/release acceptance сохраняется.

Тестовые уровни раздельны: L0 offline fixtures; L1 реальный Keycloak/BFF/non-bypass PostgreSQL/Redis с mock capture; L2 реальная разрешённая email/SMS delivery и hosted upstream; L3 release. Отсутствие provider credentials/test entitlement/доступного approved callback означает `not_run/blocked` только для затронутой реальной L2 проверки, не pass и не запрет независимой L0/L1 разработки. Использовать собственные test accounts/номера с явным разрешением; не создавать аккаунты Google/Apple/Meta и не отправлять сообщения третьим лицам из planning run. TR-03/04/21 имеют отдельные mock/internal и actual delivery receipts; MR-01–18 не заменяют исходные real obligations.

| Case | Проверяемое поведение |
|---|---|
| TR-01 | Два опубликованных tenant: правильные logo/tokens/legal/methods до входа; unknown/closed/suspended tenant |
| TR-02 | Public projection не раскрывает private settings/members/users; injection/unsafe asset/Host/redirect отрицательные |
| TR-03 | Email signup → actual verification → explicit join → own workspace → branded empty dashboard → повторный login |
| TR-04 | Phone signup/login с actual approved delivery, E.164, phone-only identity и повторным UUID |
| TR-05 | Google actual hosted login → тот же canonical pipeline → join → authorized destination |
| TR-06 | Apple actual hosted login, relay/missing repeated claims, redirect/cookie handling и key lifecycle |
| TR-07 | Facebook actual hosted login; missing email/denial/revocation отдельно от supported fixture-only cases |
| TR-08 | Все enrollment policies; explicit consent, approve/reject/revoke, default customer без staff/admin повышения |
| TR-09 | Invite wrong actor/tenant/contact/role, expired/reused/revoked token; prefetch не принимает приглашение |
| TR-10 | Concurrent enroll/callback/retry/crash: одно membership/workspace, восстановимый receipt и отсутствие extra grants |
| TR-11 | Policy/tenant lifecycle/actor changes между begin/callback/join: stale attempts не дают доступ |
| TR-12 | Account linking/unlinking, одинаковый email разных subjects, чужой social account и last-method protection |
| TR-13 | OTP guess/replay/resend/expiry, global failure budget, SMS pumping и rate limits; нет обхода concurrent requests |
| TR-14 | Password/contact recovery/change, номер у другого человека, lost methods, step-up, session invalidation и notices |
| TR-15 | Tenant A/B и admin без financial grant: RLS/API/browser/cache/export/job isolation, stale-tab clearing |
| TR-16 | Membership leave/suspend, scoped erasure и global deletion не затрагивают чужой tenant/банк; queued work не воскрешает доступ |
| TR-17 | Delivery/IdP outage, denied consent, closed enrollment и partial provisioning: понятный retry без fail-open/demo fallback |
| TR-18 | Mobile/keyboard/screen reader, locale/errors, two-brand contrast и выбранный Classic/Modern destination |
| TR-19 | Migration clean/upgrade nonempty DB, preserved legacy UUID/subjects/memberships, dev username login regression |
| TR-20 | Secrets/OTP/tokens/invite URLs/contact PII отсутствуют в logs/analytics/screenshots; минимизация metadata у vendors |
| TR-21 | Notification sender/relay delivery, quota/bounce/cost caps, key rotation и recovery runbook по методам |
| TR-22 | Per-tenant methods и dashboard/capability restrictions проверяются сервером, hidden button не единственная защита |
| TR-23 | Accepted tenant membership не даёт банковского consent/KYC/MFA; exact Money и исходные финансовые права сохранены |
| TR-24 | Отдельная activation/release evidence; отключение enrollment/метода останавливает новый signup без удаления existing users |

### Матрица готовности по методам

| Метод | Development evidence на baseline | Real provider/delivery + enrollment/UI | Recovery/linking/lifecycle | Полная готовность |
|---|---|---|---|---|
| Email | Hosted dev registration есть, доставка/verification не подтверждены | Not verified | Not verified | Нет |
| Phone | Connected flow не найден | Not verified | Not verified | Нет |
| Google | Config/actual run не найдены | Not verified | Not verified | Нет |
| Apple | Supported broker/config/run ещё проверить | Not verified | Not verified | Нет |
| Facebook | Config/actual run не найдены | Not verified | Not verified | Нет |

**Exit criteria:** A decisions актуальны; B–G evidence соответствует source/schema/config revision; все пять методов реально пройдены по своим обязательным cases; enrollment/RLS/recovery/security checks обязательны, ограничения fixture events явно рассмотрены; privacy/terms/delivery rights и runbooks актуальны; документация и generated contracts обновлены по фактическим изменениям. Ни local tests, ни email slice, ни пять нарисованных кнопок не означают полное completion.

Для future run выбрать существующие точные команды после baseline audit: `make verify`, `make test-integration`, `make test-security`, `make test-browser` и hosted identity harness либо актуальные equivalents. Зафиксировать команды/exit codes, source SHA/schema/runtime, tenant/method scope, sandbox vs actual delivery, timestamps, counts и protected sanitized receipt без секретов. Общий scanner debt не скрывать. Production activation и независимая phase acceptance остаются отдельными доказательствами.

## 12. Данные, миграции, документация и handoff

До реализации согласовать минимальную модель public brand versions, enrollment policies/requests/invites, policy/terms acceptance, delivery attempts и identity-link audit. Названия не навязывают новые таблицы поверх совместимых существующих. Credentials и OTP verifier остаются у утверждённого identity/delivery boundary. Contacts, claims и logs имеют purpose/retention; не собирать legal ID/DOB/SSN или финансовые записи для регистрации.

Следующая свободная additive migration от реального head, без edits applied history, сброса БД или массового membership backfill по email/domain. Проверить tenant-consistent FKs/RLS, уникальность и races на непустой synthetic БД. Rollout default-off; rollback отключает новые enroll/method flows и сохраняет identities/memberships/history. Для несовместимого schema change — forward-fix/approved restore, не обещание безопасного downgrade.

| Передача | Что обновить при реализации |
|---|---|
| Identity / tenant owners | ADR, threat model, [identity runbook](../../development/IDENTITY.md), [tenant API](../../api/TENANTS.md), public projection contract и enrollment permissions |
| Mock / admin owners | [Mock delivery](REGISTRATION_MOCK_DELIVERY_PLAN.md): сначала L0/L1; [admin console](TENANT_ADMIN_PLAN.md): отдельные management capabilities, опубликованные policies и server-enforced settings |
| P1-20 | Login/register/join/recovery UX, canonical onboarding, session generations и generated API/client |
| P1-21 | Scoped deletion, identity/contact lifecycle, delivery audit retention и другие tenant memberships |
| P1-25 / P1-26 | TR matrix + отдельные real receipts; scope reconciliation до readiness claim/phase closure |
| Phase2 / Design System | Brand versus style versus entitlement; tenant dashboard presets, только authorized shared metrics |
| Phase7 / operations | Delivery and social app ownership, keys/quota monitoring, abuse response, production/legal/privacy and release gates |

**Следующее безопасное действие:** pack/identity owner формирует одно bounded assignment этапа A с актуальным delta audit и конкретными решениями. Не создавать P1-27 или несовместимую manifest schema из этого proposal. Независимый review planning baseline и отдельно разрешённый execution сохраняются; этот документ не запускает код, provider app setup, SMS, DNS или deployment.

## Официальные источники и граница уверенности

Проверены 2026-12-08. Latest guides не доказывают возможности pinned Keycloak runtime; перед выбором extension/SDK сверить конкретную версию и actual contract.

- [Keycloak Server Administration](https://www.keycloak.org/docs/latest/server_admin/): hosted registration, identity brokering и проверяемое связывание существующего аккаунта; automatic linking требует особой осторожности. Наличие Apple/SMS в текущем runtime этим источником не установлено.
- [Google OIDC](https://developers.google.com/identity/openid-connect/openid-connect): stable `sub`, validation; email не immutable identity и не tenant grant.
- [Apple configuration](https://developer.apple.com/documentation/signinwithapple/configuring-your-environment-for-sign-in-with-apple), [identity token](https://developer.apple.com/documentation/signinwithapple/receiving-a-users-identity-token), [relay configuration](https://developer.apple.com/help/account/capabilities/configure-private-email-relay-service): Services ID/ключи, identity и доставка при hidden email.
- [Facebook Web Login](https://developers.facebook.com/documentation/facebook-login/web), [permissions](https://developers.facebook.com/documentation/development/permissions): настройка приложения и минимальные разрешения; фактические review/access requirements проверить для выбранного продукта перед release.
- [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html): SMS/PSTN ограничения, single-use/rate limits и authenticator lifecycle. Используется как engineering reference; соответствие NIST/AAL не заявляется. Email verification не называется MFA.
