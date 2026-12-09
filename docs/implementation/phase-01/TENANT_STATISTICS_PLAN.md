# PLAN-TENANT-ADMIN-001 / STATS — статистика организаций

## Separate identified-analysis authority — maintainer update 2026-12-09

[Analysis access plan](TENANT_ANALYSIS_ACCESS_PLAN.md) adds tenant-admin default read
of all authorized customer accounts+transactions and delegated account/transaction
analysts under a versioned customer analysis agreement. This does not change accepted
OPD-17–25 aggregate criteria/digests or make protected statistics a raw-data drill-down.
Statistics Analyst remains aggregate-only. Identified-read roles use separate scoped
workspaces/readers; their outputs are confidential identified data, not anonymous.
Old aggregate-only admin assumptions below remain historical where superseded;
current runtime is Owner-restricted until reconciled implementation. Source/purpose/
provider/legal/lifecycle and release conditions remain, with no cross-tenant access.

**Дата / версия:** 2026-12-09 / 0.2.  
**Статус:** продуктовые результаты OPD-22–25 и их критерии согласованы maintainer; metric/access/privacy технические контракты требуют reconciliation. Сбор customer data, новая processing purpose и legal/provider rights не утверждаются этим документом.  
**Связь:** [admin plan](TENANT_ADMIN_PLAN.md), [OPD-22–25](../../design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md), [отчёт](reports/OPERATOR_WORKFLOW_STATISTICS_REPORT.md).  
**Baseline:** `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`.

**Product acceptance:** [OPD-17–25 record](../../design/OPERATOR_STORIES_17_25_ACCEPTANCE.md)
делает клиентские counts, designation shares, оговорённые activity/onboarding/connect/
freshness показатели и privacy/quality states принятыми продуктовым scope. Не нужно
повторно согласовывать то же поведение. Конкретные source/purpose/rights/retention/
disclosure решения S0 остаются реальными prerequisites затронутой обработки;
необязательные метрики каталога вне OPD acceptance не принимаются автоматически.

## 1. Ответ на запрос и границы

Технически можно считать tenant-level client counts, account-designation shares и operational/product aggregates без показа индивидуальных записей. Называть их автоматически «анонимными» неправильно: маленькая группа, сопоставление нескольких срезов или внешняя информация могут позволить определить клиента. Tenant ID остаётся намеренным идентификатором организации; employee/sole-proprietor tenant metadata тоже может быть чувствительной. Рабочее название — **внутренняя агрегированная минимизированная аналитика**.

Сбор исходных customer events/account designations — самостоятельная обработка, даже если итоговый chart не содержит имени. До customer-data activation установить purpose, notices/права/consent где требуется, provider/tenant contract и retention; существующий bank access/financial_data grant не расширять молча. Это отдельная management aggregate projection, не новый financial SELECT для admin и не публичный отчёт.

Обязательные текущие границы: [ADR-014](../../decisions/ADR-014-tenancy.md), [classification](../../security/DATA_CLASSIFICATION.md), [consent](../../security/CONSENT_MODEL.md), [retention](../../security/DATA_RETENTION.md), [access](../../security/ACCESS_CONTROL.md). Они остаются действующими; proposed notes не активируют customer processing.

## 2. Предлагаемый каталог метрик

Все показатели tenant-scoped, с metric/version, window/as-of, population definition, quality/coverage и mode. `tenant_user` сам по себе не доказывает business meaning «клиент»; отличить staff/admin/test/pending/inactive по принятому contract. Если классификация отсутствует, показать unavailable/unknown, не выдумывать точный count.

| Metric | Определение / знаменатель | Условия и предложение |
|---|---|---|
| TSM-01 Клиенты | Distinct accepted eligible customer memberships в tenant на конец snapshot; отдельно lifecycle states | Исключить staff/admin-only, приглашения и fixtures; один человек считается один раз внутри tenant. Exact registry count доступен только отдельной authorized management projection; не anonymous claim |
| TSM-02 Рост клиентов | First accepted customer join за период, exits отдельно; сравнение фиксированных comparable windows | Не подменять net growth числом новых глобальных identities и не объединять клиентов между tenant |
| TSM-03 Активность 7/30 дней | Distinct eligible customers с заранее определённым минимальным authenticated activity event за окно | Event purpose/retention согласовать; не записывать page contents, financial URLs, суммы или merchant. Login и product activity определить раздельно |
| TSM-04 Onboarding conversion | Доля одной signup/join cohort, достигшей согласованного milestone в observation window | Pending/incomplete/out-of-window/unknown различать, поздние события и retries не дублируют людей; milestones explicit, без выводов из отсутствия записи |
| TSM-05 Клиенты со счётом | Distinct eligible customers с >=1 eligible connected account / eligible customers данного snapshot | Не число аккаунтов / клиенты; требования financial-derived purpose и small-cohort защиты; несколько accounts одного клиента дают одного contributor |
| TSM-06 Назначение счетов | Counts/shares personal, household, business, mixed, unknown по latest valid explicit designation каждого eligible canonical account на as-of | Базовый запрошенный account chart, подробности ниже; account class не выводится из расходов, имени или bank account type |
| TSM-07 Banking connectivity | Success/error/cancel/unknown исходы bounded connect attempts, с attempt-level denominator | Retry/callback не создают новые attempts; real sandbox/mock/production раздельно. Не раскрывать institution/account identifiers или rare tenant-bank pairs |
| TSM-08 Freshness sync | Доли eligible sources/connections в принятых freshness buckets; denominator явно sources или connections | Provider outage/partial inventory/last_verified null не healthy. Не вызывать bank refresh ради dashboard и не собирать transaction payload |
| TSM-09 Feature adoption | Distinct eligible customers использовавших allowlisted released feature / согласованная eligible cohort | Опциональный следующий срез; минимум событий без контента, отдельные права/отказ где применимо, не внешний analytics SDK |
| TSM-10 Management readiness | Число unresolved findings по severity, assigned/in-progress/snoozed и config readiness | Управленческие metadata; snoozed/in-progress не resolved. Это не финансовое здоровье клиентов и не непрозрачный health score |

Сводка tenant может показывать разрешённые registry/readiness counts и безопасные charts; подробности — отдельный Statistics view по выбранной организации, без списка underlying users/accounts. Предлагаемые первые метрики: TSM-01/02/10, затем после purpose/privacy contracts TSM-03–08; TSM-09 — следующая итерация. Фактическая доступность всегда отражается в UI.

Вне baseline: суммы доходов/расходов, balances/net worth, merchants/categories, отдельные операции, адреса/возраст/география клиентов, customer identity lists, health/credit/tax scoring, public benchmarks, выгрузка row-level/pseudonymous records, продажа/внешняя передача аналитики.

## 3. Семантика распределения счетов

Фактический source `account_setup.py` определяет `Designation = personal / household / business / mixed / unknown`. Это пользовательское назначение, отдельное от legal ownership и provider checking/savings/credit type. Household — не business, mixed не делится автоматически на две категории, unknown включает отсутствие подтверждённой designation.

1. Зафиксировать snapshot и approved eligible population: например, active connected canonical accounts под действующими scope/purpose. Не смешивать stock на конец окна с новыми подключениями за окно.
2. Взять одну последнюю валидную designation на canonical account; joins к versions/workspaces/grants не увеличивают count. Reconnect/overlap dedup только по подтверждённой identity/reconciliation, без amount/name heuristics и cross-tenant matching.
3. Если невозможно доказать уникальность физических банковских счетов, метрику назвать «канонические подключения счетов» с limitation либо не показывать как число уникальных банковских счетов. Неполное покрытие обозначить явно.
4. Знаменатель включает все eligible categories, включая unknown; `% category = category count / same-population total`. Не смешивать доли счетов и клиентов. Technical Decimal/rational calculation и явное округление исключают случайные расхождения; privacy transformations применяются до разрешённого вывода.
5. Нескрытые исходные категории до округления покрывают denominator полностью. UI допускает объяснимые 99/101% после округления либо согласованную reconciliation policy; не присваивать остаток скрытой/редкой группе и не нормировать visible-only categories как будто они весь tenant.
6. Если раскрытие total/процента/других ячеек позволяет восстановить suppressed category, скрыть дополнительные ячейки/denominator/chart или укрупнить по утверждённой policy. Клиент не получает точный скрытый value в JSON/tooltip/download.

Отдельный график банковских типов возможен только как отдельная метрика с собственным mapping/rights review; запрошенные personal/business percentages он не заменяет.

## 4. Privacy model и доступ

- Platform actor получает отдельную metric capability на конкретный tenant/set, tenant-admin — только own-tenant projection при принятом scope. Ни доступ к management list, ни entitlement checkbox не создают права на financial-derived metrics. Нужны purpose-scoped collector и server-verified projections, не admin passthrough к source tables.
- Registry operations могут обоснованно требовать точные client counts в private management context. Это restricted operational data, не анонимный публичный dataset; cohort policy/disclosure review учитывают такие counts как дополнительную информацию при защите account/activity charts.
- Для financial-derived/behavioral групп оценивать минимум **независимых клиентов**, не число счетов/events. Один клиент со ста счетами не делает выборку большой. Кандидат для synthetic tests: `k = 10` distinct customers в отображаемой группе; это обсуждаемая настройка, **не закон, не универсальный порог и не гарантия анонимности**.
- Проверять редкие категории, secondary/complementary disclosure, intersections, смежные периоды и differences. Ограничить catalog dimensions/windows, saved filters, повторные запросы/exports и data releases; не выдавать arbitrary SQL/free-form cohort API. Простое округление или удаление имени не достаточно.
- Public/cross-tenant benchmarks и formal anonymous release не входят в scope. Если понадобятся, отдельно оценить disclosure risk, contribution bounds/differential privacy и privacy budget; один k-threshold не доказывает выполнение такой цели.
- Без имён, emails, phone, customer/account/provider IDs и raw event rows в stats output. Внутренний dedup key или hashed UUID остаётся linkable/pseudonymous: хранить минимально и отдельно от operator projection, без обещания «hash = anonymous».
- Collector rechecks tenant/source/purpose/generation при acquisition и commit, использует узкие approved поля/functions и non-bypass roles. Background job не получает universal user impersonation или DB superuser. Unknown rights/consent исключают запрещённую обработку; coverage limitation отображается.
- Не отправлять events/aggregates во внешние AI/analytics services, не помещать tenant/user metric labels в общий Prometheus/логи. Изоляция scoped aggregate store в существующей архитектуре предпочтительна; второй financial warehouse не вводится из этого плана.

## 5. Источник, хранение и lifecycle

Предлагаемый flow: approved registry/source/allowlisted activity → purpose-scoped minimized collector → protected dedup/contribution state → reviewed aggregation/disclosure controls → tenant-scoped snapshot/API → operator statistics. Повторные jobs идемпотентны; metric version/population/mode/window и coverage сохраняются. Raw bank payload и денежные поля для этих метрик не нужны.

Потребность dedup MAU/onboarding и удаления может требовать временную linkable contribution state. Это не anonymous dataset. До реализации утвердить отдельно retention raw/minimized events, contributor links, snapshots, audit, queues/cache/exports/backups; не выбирать универсальный срок из этого planning run. Event collection минимизировать до booleans/state transitions, не произвольного clickstream.

Withdrawal/deletion/purpose loss немедленно ограничивают дальнейший сбор/доступ по применимому contract. Recompute/delete/tombstone snapshots и contribution state определяются actual reversibility и accepted lifecycle; не обещать, что «обезличили — можно хранить навсегда». При restore применить suppression/revocation ledger перед повторным выводом. Если truly irreversible anonymization когда-либо доказана и разрешена, её правила оформить отдельно, не путать с текущими restricted tenant aggregates.

UI: as-of/window, eligible population, coverage, metric version и privacy-safe flags. Suppressed/insufficient cohort/not permitted/unknown/partial/stale — разные результаты; missing не zero. Mode synthetic/mock, real sandbox и production не агрегируются в один показатель. Перед показом recheck actor/tenant и release-policy version; кэш не возвращает старые более подробные значения после отзыва.

## 6. Последовательность и решения

| Этап | Deliverable / owner | Размещение |
|---|---|---|
| S0 | Metric purpose, contributor/customer semantics, source/rights mapping, role/retention и disclosure threat model; product/privacy/security/provider | До customer-data collector; synthetic research не блокируется |
| S1 | Scoped registry/readiness stats и synthetic metric fixtures, operator workflow/preferences, protected projections; backend/QA | Phase1 admin extension, P1-20/21/22/25/26 handoff |
| S2 | Account-designation/activity/onboarding aggregates с accepted collection/suppression contracts; domain/analytics/security | Phase2 planning wave; независимые admin read-only slices раньше |
| S3 | Privacy/financial/security/recovery/access regressions, lifecycle и actual release evidence; QA/operations | Relevant integration и Phase7 controlled activation |

Обязательные решения до затронутой реализации: что считается клиентом/active event, кто получает exact registry count/derived metric, какие cohorts допустимы, реальная необходимость/условия consent, provider/tenant contractual rights, retention/recompute и small-group/time-difference policy. Подготовка этого предложения прямо поручена; юридическая применимость и новые права не считаются решёнными пользовательским согласием с UI.

Никаких новых P1 task IDs, schema/graph/denominator changes, accepted-task reopening или implementation batch. Первый bounded S0/S1 synthetic assignment выбирается через текущий protocol, а не запускается автоматически. Результат исследования может сузить отдельную метрику, не блокируя pins/filters/attention workflows.

## 7. Проверки

| Case | Обязательное доказательство |
|---|---|
| TST-01 | Customer versus staff/admin/test/pending, unique membership и lifecycle definitions; нет global cross-tenant identity matching |
| TST-02 | Exact registry metadata authority отдельно от financial raw access; platform actor/tenant A/B, revocation и non-bypass RLS |
| TST-03 | Designation latest revision, household/mixed/unknown, physical type/ownership отдельны; correct denominator и rounding |
| TST-04 | Joins/retries/reconnect/partial inventory не удваивают accounts/contributors; uncertain physical uniqueness qualified |
| TST-05 | Малый tenant/редкая категория/один клиент с множеством accounts: suppression по distinct people, никакого hidden exact value |
| TST-06 | Complement/totals/percentages, neighboring windows, saved filters и repeated queries не позволяют обойти release policy |
| TST-07 | MAU/funnel cohort/late events/retries и collection disabled/partial не создают ложный conversion/zero |
| TST-08 | Active purpose/source scope проверены acquisition/commit; выключенный consent/feature не разрешает обработку через cache/job |
| TST-09 | Withdrawal/deletion/restore, contribution links и derived snapshots проходят принятый lifecycle без resurrection |
| TST-10 | No raw PII/financial payload во внешних services, metric labels, logs, tooltips, browser JSON/export/analytics |
| TST-11 | Mock/synthetic/sandbox/production и metric versions/windows/coverage разделены; unknown/privacy flags достоверны |
| TST-12 | Scoped additive storage/clean+nonempty migration, idempotent snapshots, stale policy/cache, existing financial negatives сохранены |

План не заявляет реальный сбор, выполненные тесты или anonymous/privacy certification. Итоговое техническое и legal/provider review необходимо до реальных customer records; сейчас допустимы только явно synthetic fixtures.

## Источники и граница вывода

Проверены 2026-12-09:

- [NIST SP 800-188](https://csrc.nist.gov/pubs/sp/800/188/final) и [полный текст](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf): privacy risk требует выбора модели доступа, контроля косвенных identifiers, оценивания повторных releases и disclosure controls. Используется engineering guidance, не заявление применимости государственного стандарта к проекту.
- [FTC Privacy Report, 2012](https://www.ftc.gov/sites/default/files/documents/reports/federal-trade-commission-report-protecting-consumer-privacy-era-rapid-change-recommendations/120326privacyreport.pdf): исторические рекомендации рассматривают технические меры, обязательство не re-identify и ограничения downstream recipients вместе. Это не актуальное универсальное разрешение на сбор финансовой аналитики.

Ни источник, ни наличие агрегата не устанавливают автоматически legal basis, права из Plaid/Quiltt/enrichment договора или право обработки конкретных customer records. Эти контракты и применимые требования проверяются отдельно в S0.
