# OPD-17–25 — согласованные продуктовые требования

**Дата:** 2026-12-09.
**Решение:** accepted_product, maintainer.
**Область:** девять историй OPD-17–25, 36 критериев приёмки и согласованные предложения по поведению в [операторском документе](PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md), версия 0.3.
**Parent:** [PLAN-TENANT-ADMIN-001](../implementation/phase-02/TENANT_MANAGEMENT_PLAN.md).

## 1. Основание

Maintainer после публикации историй 17–25 с предложениями и критериями сообщил:

> В целом всё подходит. Зафиксируй user stories 17–25 и критерии приёмки как согласованные продуктовые требования в документации и roadmap, чтобы агент разработки мог реализовывать их поэтапно.

Это явное продуктовое решение пользователя. Оно не является implementer self-acceptance, independent phase acceptance, выполнением задач, разрешением реальных customer records/нового paid service или deployment. OPD-01–16 не получают этим решением отдельного согласования всех критериев; их ранее поддержанное общее направление сохранено.

## 2. Согласованный scope

| История | Продуктовый результат | Статус требований | Реализация |
|---|---|---|---|
| OPD-17 | Личные закрепления тенантов, порядок и безопасное исчезновение после потери доступа | accepted_product | [Проверка на изолированном стенде](../implementation/phase-02/reports/P2-48_REPORT.md) |
| OPD-18 | Личные именованные фильтры с актуальной проверкой доступа | accepted_product | [Проверка на изолированном стенде](../implementation/phase-02/reports/P2-48_REPORT.md) |
| OPD-19 | Eligible ответственный, «Взять себе», назначение/снятие и история | accepted_product | [Изолированная проверка](../implementation/phase-02/reports/P2-36_REPORT.md) |
| OPD-20 | «В работе» отдельно от фактического устранения причины | accepted_product | [Изолированная проверка](../implementation/phase-02/reports/P2-36_REPORT.md) |
| OPD-21 | Личное отложенное напоминание без сокрытия unresolved/critical finding | accepted_product | [Изолированная проверка](../implementation/phase-02/reports/P2-36_REPORT.md) |
| OPD-22 | Tenant client counts/growth с определениями и отдельной aggregate authority | accepted_product | [Синтетическая проверка](../implementation/phase-02/reports/P2-35_REPORT.md) |
| OPD-23 | Explicit account-designation shares, denominator/dedup и small-group защита | accepted_product | [Синтетическая проверка](../implementation/phase-02/reports/P2-35_REPORT.md) |
| OPD-24 | Activity/onboarding/connected-client/connect-outcome/freshness aggregates | accepted_product | [Синтетическая проверка](../implementation/phase-02/reports/P2-35_REPORT.md) |
| OPD-25 | Privacy/quality states, защищённый collector и понятный lifecycle | accepted_product | [Синтетическая проверка](../implementation/phase-02/reports/P2-35_REPORT.md) |

Критерии в canonical stories синхронизированы с последним согласованным chat draft, без удаления финансовых/access/privacy инвариантов. Предложения фиксируют UX-поведение; pixel layout, названия внутренних классов, storage schema и библиотека UI не замораживаются. Дополнительные метрики вне OPD-22–25, включая необязательный feature-adoption research, не становятся принятыми автоматически.

## 3. Поэтапный handoff для агента разработки

Срезы ниже — координационные work packages, **не** новые manifest task IDs и не authorization batch. Выбирать одно bounded assignment по текущему execution protocol, используя уже согласованные продуктовые требования.

| Срез | Истории | Что сделать / actual prerequisites |
|---|---|---|
| W1 Preferences | OPD-17/18 | Scoped storage/API/UI pins/filter conditions; проверить actor/tenant scope, generation/CSRF, revoked-access/cache и совместимость схемы |
| W2 Issue workflow | OPD-19/20 | Finding identity/revision, eligible assignment, work state/audit и реальная source verification; не давать новые grants |
| W3 Reminders | OPD-21 | Personal due/clock/timezone/cancel и recheck actor/finding generation; source-resolved/escalation/revocation races, no external notification default |
| W4 Registry statistics | OPD-22 + применимые OPD-25 | Customer/staff/test/lifecycle definition, allowed registry aggregate projection, privacy-safe periods и quality states; synthetic fixtures сначала |
| W5 Derived statistics | OPD-23/24/25 | Metric definitions, source/purpose/rights/retention, contributor/cohort/differencing controls, guarded collector и integration evidence |

W1–W3 и независимые synthetic W4/W5 не требуют SMTP/SMS provider или завершения Phase2 dashboards. Registry foundation — P2-48, workflow — P2-36, protected statistics — P2-35; account/activity analytics — Phase2 по [statistics plan](../implementation/phase-02/TENANT_STATISTICS_PLAN.md). Advisory dependencies допускают технически независимые срезы, а не обход concrete access/data conditions.

Рутинные совместимые implementation choices агент делает автономно. **Повторное продуктовое согласование этого же поведения не требуется.** Уточнять только реальные нерешённые вопросы/материальные отклонения: например, новая source authority, rights/consent/retention contract, неподтверждённый lifecycle или внешний paid/production scope. Не просить ещё одно одобрение лишь из-за критичности темы. Ordinary Phase1+ steps закрываются после обязательных проверок по [step policy](../implementation/STEP_ACCEPTANCE_POLICY.md); independent phase acceptance остаётся обязательной.

## 4. Definition of Done для каждого среза

- Выполнены все применимые согласованные критерии; частичное покрытие явно отражено в отчёте, не объявлено завершением всей истории.
- Тесты соответствуют actual changed interfaces: реальные DB/RLS/negative/concurrency/browser случаи где нужны; evidence привязана к source/schema/config, без выдуманного pass.
- Требования OPD-25 проверяются вместе с применимой метрикой, а не откладываются после публикации статистики.
- Updated API/client/contracts/UX/privacy documentation в scope и source-bound implementation report; historical evidence сохранено.
- Customer data, provider/paid service, инфраструктура и production activation требуют своих существующих прав/условий. Synthetic evidence не является actual provider/privacy certification.
- Manifest task transitions отражают только выполненную назначенную работу; само это продуктовое решение не меняет task status/denominator или текущее назначенное задание Phase2.

## 5. Идентификация согласованной редакции

Для каждого OPD ниже записывается SHA256 UTF-8 canonical section от его `### OPD-xx` до следующего заголовка. LF-normalized, outer whitespace trimmed, один завершающий LF; includes goal, согласованное UX-предложение и четыре критерия. Это digest содержимого другого документа, не вымышленный commit или self-referential hash.

| Story | SHA256 accepted section |
|---|---|
| OPD-17 | cb6ea045a4ab344650ff2af2b2cf047167dea794fe3b0afcc41b433129f03e15 |
| OPD-18 | 6e32a98d866ba92032b8d0c3d52175d8d21510c0982ee609aa22536204937525 |
| OPD-19 | 81b7b244de5a5d48bc6dda7f9fafa8035caeccf463450d7058964c3ad6fddb73 |
| OPD-20 | 049780192c1cfed0540ec6d7fb3f46cc2667fa42f81eb28e7992ebe4d662e9e9 |
| OPD-21 | 54fa3b0fed6cb0d36db954a089d376af916b2bc00ebdeb434e9e39b45330a031 |
| OPD-22 | e5da7cb533ceda286a823be7bb646078ba0d24606308b0b31030ac53e087b082 |
| OPD-23 | 3cc0cabe7f8ab2bc9e2e2d502f78e055fbc51261ef74cba2d859be41d323d590 |
| OPD-24 | 60cc2ff8eb719d40030779cd3ab0c44c3c396275a1a2b00fdff12e8fa64389af |
| OPD-25 | 197987261d79916e38a84bbaab6e98432ee2a1c19ceef723fa9d0e25a5cdd8be |

Изменять принятую семантику/критерии следует по новому явному решению; согласование этой редакции не переносится автоматически на будущие изменённые sections. [Отчёт фиксации и tenant draft](../implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md) хранит текущие проверки. Исторические draft reports не переписываются.

## Phase2 reconciliation — 2026-12-09

Current implementation ownership and evidence: [Phase2 story/task map](../implementation/phase-02/USER_STORY_TASK_MAP.md). Earlier U/W labels and Phase1 placement are historical planning labels; Phase1 is accepted and is not reopened. Accepted product text remains unchanged. Task implementation and hosted-provider evidence are verified separately. ADR-025 preserves one principal-wide CLASSIC/MODERN preference.

Historical local planning reports were not imported as current execution evidence. Their source checkout is retained; [source fingerprints](../implementation/phase-02/USER_STORY_SOURCE_INPUTS.json) and the linked Phase2 reconciliation report record this transfer. Earlier report-link labels refer to that reconciliation context, not to a claim that old Phase1 draft reports were new accepted task reports.
