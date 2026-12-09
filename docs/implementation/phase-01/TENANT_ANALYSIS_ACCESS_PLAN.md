# Tenant analysis — роли, соглашение и отдельные рабочие панели

**Дата / версия:** 2026-12-09 / 0.2.  
**Product direction:** maintainer explicitly requested tenant-admin read access to all customers' accounts **and all transactions** in its tenant, delegation of specialized statistics/account/transaction roles, registration agreement for analysis and dedicated analyst dashboards. Это новая целевая модель, заменяющая прежнее продуктовое предположение «tenant-admin никогда не видит клиентские счета».  
**Technical baseline:** proposed; [ADR-021](../../decisions/ADR-021-tenant-analysis-access.md), source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`. Реальные source/RLS/consent contracts пока не изменены.  
**Parent:** [PLAN-TENANT-ADMIN-001](TENANT_ADMIN_PLAN.md). [Отчёт](reports/TENANT_ANALYSIS_ACCESS_REPORT.md).

## 1. Решение пользователя и scope

Maintainer уточнил:

> Администратор тенанта, может видеть все счета всех пользователей тенанта, он также может назначать отдельные роли коллегам, для сбора статистики, просмотра пользовательских счетов и отдельных транзакций.

Также задана обязательная фиксация соглашения пользователя при регистрации для анализа данных и отдельные dashboards для аналитических ролей. Это продуктовое указание, не утверждение, что текущий код или юридические/provider условия уже позволяют такую обработку.

Сохраняются: строго один выбранный tenant, read-only banking, immutable source facts/точный Money, legal ownership независимо от доступа, server authorization/RLS/least privilege, отсутствующие банковские credentials у сотрудников, отдельные источники/цели/согласия и запрет cross-tenant sharing. Platform operator получает прежний management overview; новая tenant-role сама по себе не даёт оператору всей платформы доступ к финансам всех организаций.

«Все счета» — все импортированные в этот tenant accounts клиентов, для которых есть действующее применимое analysis authorization/соглашение и права источника. Счета того же человека в другом tenant, не подключённые accounts, отсутствующие данные и история за пределами разрешённого scope не включаются. UI показывает coverage/исключённые источники честно. Ownership/grants клиента не переписываются на администратора.

**Дополнительное явное решение maintainer:** на вопрос о default transaction scope пользователь ответил: «Все счета и транзакции — по роли администратора». Поэтому Tenant Administrator включает accounts.read и transactions.read для всего разрешённого customer-data scope своего tenant по умолчанию. Повторное подтверждение этого продуктового решения не требуется. Данные по-прежнему проходят effective agreement/source/purpose/tenant checks; это не financial access ко всем tenant платформы.

## 2. Роли и capabilities — предлагаемый mapping

Это product role profiles, не существующие DB роли/permissions. Сейчас runtime знает `tenant_user`/`tenant_admin` и Owner-based source access. Выделить management и analysis capabilities, scoped role grants и явную customer authorization; не расширять старый enum одним permissive if.

| Роль / профиль | Dashboard и обязанности | Финансовый scope |
|---|---|---|
| Platform Operator | Тенанты, branding/capabilities, operations/configuration, accepted OPD views | Нет нового blanket raw access; при второй отдельной tenant role использовать явный tenant/purpose context |
| Tenant Administrator | Общее управление своей организацией, разрешённое делегирование, реестр всех разрешённых клиентских счетов и всех транзакций | Accounts read + transactions read по умолчанию в своём tenant под действующей analysis policy |
| Tenant Statistics Analyst | Отдельный статистический dashboard, approved cohorts/metrics/coverage, quality/privacy states | Только разрешённая aggregate projection; без автоматически раскрытых individual accounts/transactions |
| Tenant Account Reviewer | Реестр клиентов/счетов для разрешённой аналитической задачи, account detail и разрешённые balance/freshness fields | Identified account read; transaction feed не выдаётся без отдельного transaction permission |
| Tenant Transaction Analyst | Отдельная рабочая панель транзакций, фильтры/search/detail и разрешённые показатели | Read selected/all authorized transactions согласно scoped grant; минимальный account context для них, без blanket access вне scope |

Профили можно комбинировать через явные capabilities, не объединяя tenant или повышая сотрудника до administrator. Предлагаемые scopes: свой tenant целиком либо явно назначенные clients/accounts/transactions и approved period/field projection. Наличие UI tab не заменяет API/DB permission. Admin может делегировать только tenant-approved capabilities в пределах собственной grant authority; возможность назначать analyst-role не требует выдавать сотруднику настройку бренда/регистрации.

Специалисту не выдаются деньги movement, изменение bank facts, client impersonation, provider/refresh tokens, arbitrary SQL, global identity lookup или financial exports автоматически. Export, external AI и расширенная обработка — отдельные purposes/capabilities и будущие решения.

## 3. Соглашение и разрешение клиента

Registration/onboarding должен ясно объяснять, **какая организация и какие уполномоченные категории сотрудников** смогут видеть identified accounts/transactions, какие именно поля/цели, и как это отличается от aggregate statistics. Общая фраза «данные для анализа» не должна скрывать человеческий просмотр отдельных операций. Это proposed disclosure/contract requirement, не подготовленный юридический документ.

- Соглашение versioned, tenant-specific: policy/document ID и content digest, customer actor, tenant, version, принятие/подписание и timestamp, language и минимальное допустимое доказательство действия. Способ юридически значимого e-sign/provider не выбран этим планом; не собирать IP/device/PII без обоснования.
- Ввести отдельное analysis authorization, отделённое от login, tenant membership, банковского OAuth, текущего `financial_data` processing consent и marketing. При required service agreement без принятия analytical service/enrollment не активируется по принятому onboarding contract; отказ не считается согласием и не запускает bank import.
- Scope указывает approved existing/future accounts внутри выбранного tenant, разрешённые поля/accounts/transactions, purpose, effective/version state. Позднее подключение счета покрывается только если это явно входит в действующее соглашение и source/provider rights. Customer не может передать права на данные, которыми не уполномочен распоряжаться.
- Legacy users/старые consents не получают agreement acceptance через миграцию/role assignment. Нужны реальное подтверждение применимой версии или documented valid existing authority; нет backfill `accepted=true`.
- Withdrawal, source disconnect, membership loss, tenant suspension, document/version changes и deletion — разные события. До реализации определить applicable legal basis и последствия для service access/retention. Source reads/jobs/cache/session проверяют актуальную effective authorization; после утраты права новые чтения запрещены и stale data не возвращается через старые вкладки/exports.
- Соглашение не меняет Plaid/Quiltt/MX/Finicity/enrichment contracts автоматически. Provider/product data-use rights, notices, applicable privacy/legal review и production gates остаются prerequisites actual customer use. Не считать один checkbox универсальным разрешением на любые цели, third-party sharing или indefinite retention.

## 4. Authorization и RLS

Предлагаемый analysis read predicate:

`verified identity + active staff membership + selected tenant + current scoped analysis role grant + permitted resource/field/period + effective customer analysis authorization + valid source/provider/purpose rights + current policy generations`.

Source Owner path клиента сохраняется отдельно. Staff read не запускается через impersonation Owner, не передаёт broad Profile session browser token и не меняет source economic ownership. Техническое решение конкретных authorization records/RLS functions принимается при reconciliation ADR-021, с реальными positive/negative tests.

- Tenant-consistent FKs, non-bypass runtime и fixed reviewed predicates/readers. Не выдавать superuser, BYPASSRLS или global SELECT на source tables.
- Проверять каждый list/filter/detail/count/aggregate/search/job/cache/download. Aggregate privilege не превращается в raw permission; raw-authorized staff использует отдельный identified-data endpoint/dashboard, а не скрытый drill-down в protected operator chart.
- Применять policy/grant/authorization generations и locking/recheck на read/commit; role removal/соглашение/источник изменились — fail closed. Bulk queries bounded/paginated; поля минимизированы и masked где это соответствует роли.
- Audit financial reads, staff role grants/revocations и analysis authorization changes через protected tenant-specific ledger: actor, capability/purpose, target reference, policy/grant version, time/outcome и reason/task context при принятой policy. Без transaction bodies/amounts/credentials в logs; audit access отдельный.
- Privileged identified read требует согласованного reauth/step-up/session policy и detection abnormal bulk access. Текущее dev authentication не объявляется production MFA proof.

## 5. Отдельные дашборды и user stories

**Единая боковая навигация — подтверждённое указание maintainer:** отдельные role
workspaces находятся внутри общего shell с раскрывающимися role groups. Собственные
administrator dashboards первые, tenant admin видит все tenant role groups; narrow
specialists свои. Это уточняет выбор workspace, не меняет authorization или роли.
[Sidebar NAV contract](../../design/ROLE_BASED_SIDEBAR.md) фиксирует поведение; Platform
Operator group доступна только в соответствующем отдельно разрешённом scope.

| Контекст | Основные блоки | Что не смешивается |
|---|---|---|
| Operator | Cross-tenant management, readiness, workflow, accepted protected aggregate stats | Нет нового global customer banking browser |
| Tenant administrator | Own-tenant control, roles/agreement coverage, весь разрешённый account registry | Аналитическая работа оформляется отдельным role/purpose workspace, не добавлением всех tools на общий control screen |
| Statistics analyst | Clients/cohorts/onboarding/account designation/connectivity/freshness, privacy-safe filters | Нет individual data при aggregate-only grant |
| Account reviewer | Customer/account registry, permitted detail/balance/freshness/provenance | Transactions только при соответствующем capability |
| Transaction analyst | Authorized transactions, period/account/client filters, detail, source/quality and allowed analytical metrics | Нет редактирования source bank facts, payments или автоматического external processing |

Role/persona, tenant brand, CLASSIC/MODERN и financial workspace scope — разные оси. Один общий financial calculation/API engine; analyst view не считает деньги вторым JS engine и не агрегирует currencies без явной conversion provenance. Unknown/stale/partial и exact Money сохраняются. Не объявлять PROFESSIONAL реализованным или обязательным названием: это отдельный возможный style/profile decision.

[Tenant-admin stories](../../design/TENANT_ADMIN_USER_STORIES.md) уточнены под эту модель. [Analyst stories TAN-01–08](../../design/TENANT_ANALYST_USER_STORIES.md) — новый discussion draft, не автоматическое принятие всех деталей реализации.

## 6. Этапы реализации и handoff

| Срез | Scope / owner | Порядок |
|---|---|---|
| A | Role/data/purpose/field mapping с уже согласованным admin accounts+transactions default, agreement/legacy/provider/lifecycle contracts, ADR reconciliation; product/security/domain | Перед затронутым новым read path; synthetic models независимо |
| B | Versioned agreement/analysis grants, scoped staff delegation и additive role/RLS/API; backend/identity/privacy | Phase1 extension совместно с registration/privacy; Owner regression preserved |
| C | Admin account registry и Account Reviewer workspace, audit/read controls; backend/frontend | После проверенного B, изолированные synthetic records |
| D | Statistics и Transaction Analyst dashboards/readers, actor-specific projections; analytics/frontend | Phase2 shared API/views; отдельные assigned slices |
| E | Revocation/deletion/restore/negative/concurrency/browser и phased release; QA/operations | Current P1-21/25/26 и relevant Phase2/Phase7 gates |

Нет auto-reopen completed P0/P1 задач, новых manifest IDs/hard edges/denominator или разрешённого implementation batch. Accepted source behavior remains Owner-restricted до явно назначенной и проверенной адаптации. Продуктовый доступ согласован в указанном scope; конкретные material technical decisions не выдаются за уже accepted ADR. Independent phase acceptance и paid/live/deployment gates сохраняются, но не добавляется повторное approval уже заданного account access.

## 7. Минимальная тестовая матрица

| Case | Доказательство |
|---|---|
| TAA-01 | Tenant-admin видит все eligible accounts своего tenant под effective customer agreement/rights, не только свои Owner accounts |
| TAA-02 | Tenant A/B и один customer в двух tenant: никакого cross-tenant list/count/detail/cache/worker/identity matching |
| TAA-03 | Role grant без agreement/source purpose и agreement без role grant не дают staff read; legacy policy не backfilled |
| TAA-04 | Statistics Analyst aggregates не дают raw accounts/transactions; hidden fields/URL/payload/filters не обходят permission |
| TAA-05 | Account Reviewer видит permitted account fields; transactions denied без capability; Transaction Analyst ограничен выбранным scope/period |
| TAA-06 | Tenant Administrator по умолчанию читает все authorized accounts+transactions своего tenant, без отдельного transaction-role назначения; другие tenant и ineffective agreement/source denied |
| TAA-07 | Delegation не повышает authority, self-assignment/edited role payload и foreign grantee denied; revoke действует для старых вкладок |
| TAA-08 | Signed/accepted agreement привязано к actor/tenant/document/version; подмена, replay, legacy/new-account mismatch denied |
| TAA-09 | Concurrent agreement/role/source revocation через read/page/job/cache не раскрывает результат после утраты authority |
| TAA-10 | No impersonation/BYPASSRLS; real non-bypass PostgreSQL положительные и отрицательные staff reads плюс Owner regressions |
| TAA-11 | Read/access audit scoped/redacted и policy versioned; нет raw bank tokens/transaction bodies в telemetry/CI artifacts |
| TAA-12 | Dashboards различаются по role/purpose; Classic/Modern parity, exact currencies/provenance/freshness и bounded pagination |
| TAA-13 | Existing OPD aggregate suppression/100 criteria и accepted section digests не изменены; dedicated raw role не обход operator view contract |
| TAA-14 | Withdrawal/deletion/restore/role expiry/tenant suspension и version changes не воскрешают staff grants |
| TAA-15 | Synthetic/local/Mock versus actual customer/provider evidence разделены; действительные data rights не выводятся из подписанного fixture |
| TAA-16 | Clean/nonempty additive migration, original UUID/ownership/facts, old clients/default-deny и rollback/forward-fix сохраняются |

Фактические тесты здесь не выполнены. Реальный customer scope остаётся закрыт до принятого contract/rights и обязательных integration/security checks, а не до ещё одного подтверждения user intent.

## Источники и нерешённые вопросы

Проверены 2026-12-09: [FTC Start with Security](https://www.ftc.gov/business-guidance/resources/start-security-guide-business), [Protecting Personal Information](https://www.ftc.gov/business-guidance/resources/protecting-personal-information-guide-business). Guidance поддерживает job-based need-to-know access и минимизацию; она не является выводом о legal applicability, договоре конкретного tenant или достаточности формы согласия для всех обработок. Сам текст соглашения/e-sign, current provider rights и detailed lifecycle требуют конкретизации. Admin accounts+transactions default и остальные прямо заданные product roles уже определены пользователем и не ставятся на повторное согласование.
