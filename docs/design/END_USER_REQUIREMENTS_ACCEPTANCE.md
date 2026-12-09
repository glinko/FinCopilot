# USR-01–20 — согласованные продуктовые требования

**Дата:** 2026-12-09.
**Решение:** accepted_product, explicit maintainer instruction.
**Canonical source:** [END_USER_USER_STORIES](END_USER_USER_STORIES.md), версия 0.2: 20 историй и 60 критериев.
**Область:** клиентский financial journey, tenant-branded registration/analysis agreement, data foundation, review/analytics и privacy lifecycle.

## 1. Основание и границы acceptance

После публикации USR-01–20 пользователь сообщил:

> В целом всё подходит. Зафиксируй user stories USR-01–20 и критерии приёмки как согласованные продуктовые требования в документации и roadmap, чтобы агент разработки мог реализовывать их поэтапно.

Это продуктовое решение maintainer, не implementer self-approval. Все три критерия каждой истории синхронизированы с последним согласованным chat draft; canonical goals/предложения сохраняют тот же смысл и существующие финансовые/security инварианты. UX-предложения задают направление; layout, имена классов и совместимые routine implementation choices не требуют нового продуктового решения.

Acceptance не утверждает готовый source/UI, test pass, independent phase acceptance, действительные legal/provider rights, actual customer data/paid usage или deployment. Внутренние contracts могут быть реализованы частично; их end-to-end evidence проверяется по отдельным task reports. Нет новых manifest task IDs/графа/denominator и автоматического implementation batch.

## 2. Зафиксированный scope

Для traceability критерии в каждой canonical section считаются сверху вниз как `USR-xx-AC1`, `AC2`, `AC3`. Их текст — в источнике, а content digest ниже фиксирует согласованную редакцию.

| Story | Продуктовый результат | Требования | End-to-end реализация |
|---|---|---|---|
| USR-01 | Узнаваемая организация/бренд на входе | accepted_product | Проверить по assigned slice evidence |
| USR-02 | Authentication, contact verification, linking и recovery | accepted_product | Проверить по assigned slice evidence |
| USR-03 | Осознанное versioned соглашение о tenant analysis | accepted_product | Проверить по assigned slice evidence |
| USR-04 | Own personal/household/business onboarding | accepted_product | Проверить по assigned slice evidence |
| USR-05 | Защищённое read-only bank connection | accepted_product | Проверить по assigned slice evidence |
| USR-06 | Выбор источников и независимое назначение счетов | accepted_product | Проверить по assigned slice evidence |
| USR-07 | Import/freshness/history coverage без ложных нулей | accepted_product | Проверить по assigned slice evidence |
| USR-08 | Достоверный финансовый overview | accepted_product | Проверить по assigned slice evidence |
| USR-09 | Разрешённые контексты и within-tenant Unified | accepted_product | Проверить по assigned slice evidence |
| USR-10 | Scoped history/search/filter/pagination | accepted_product | Проверить по assigned slice evidence |
| USR-11 | Source versus interpretation в transaction detail | accepted_product | Проверить по assigned slice evidence |
| USR-12 | Protected user-confirmed categories/review | accepted_product | Проверить по assigned slice evidence |
| USR-13 | Transfers/refunds/repayment без двойного учёта | accepted_product | Проверить по assigned slice evidence |
| USR-14 | Exact mixed personal/business allocation | accepted_product | Проверить по assigned slice evidence |
| USR-15 | Explainable deterministic income/expense analytics | accepted_product | Проверить по assigned slice evidence |
| USR-16 | Recurring obligations/calendar без ложного прогноза | accepted_product | Проверить по assigned slice evidence |
| USR-17 | Permitted CLASSIC/MODERN parity и личный выбор | accepted_product | Проверить по assigned slice evidence |
| USR-18 | Repair/disconnect/revoke с ясным scope | accepted_product | Проверить по assigned slice evidence |
| USR-19 | Понятные staff access/analysis permissions | accepted_product | Проверить по assigned slice evidence |
| USR-20 | Scoped export/deletion/restore lifecycle | accepted_product | Проверить по assigned slice evidence |

## 3. Поэтапная реализация

U1–U6 — work-package labels, не implementation task IDs или новый manifest. Выбирать одно реально назначенное bounded задание. Dependencies advisory, но конкретные interfaces/financial/access/rights условия обязательны. Не ждать всех далёких features для независимого in-scope slice.

| Срез | Истории | Область и actual readiness checks |
|---|---|---|
| U1 Entry / identity / agreement | USR-01–04 | Branded public projection, hosted auth/verification/recovery, versioned tenant analysis agreement и own onboarding; reuse current identity/session/workspace, mock-first email/SMS |
| U2 Bank / account / history coverage | USR-05–07/18 | Protected connector/discovery, source authorization/designation, idempotent imports/history/freshness/repair; actual upstream availability и Sandbox E2E отдельно, никакого paid/live auto-enable |
| U3 Context / history / review | USR-09–12/14 | Own scopes, pagination/detail, protected classifications и exact allocations по existing Phase1 contracts; проверить фактические API/DB/browser и gap перед назначением |
| U4 Dashboards / relationships / presentation | USR-08/13/15/17 | Phase2 common metrics/transfer relationships/Classic/Modern; первый verified Classic Today+history slice, затем Modern в той же волне по existing plan, не новый calculation engine |
| U5 Recurring planning | USR-16 | Phase2 deterministic recurrence/confirmed obligations/calendar и permitted notifications; Phase4 forecasts/Phase5 AI не включаются автоматически |
| U6 Privacy lifecycle — cross-cutting | USR-19/20, applicable USR-03/18 | С первого затронутого сбора/чтения: access transparency, consent boundaries, export/deletion/restore и queued work; отдельный финальный integration closure не откладывает privacy checks |

U6 **не** последний этап, после которого впервые внедряется приватность. Применимые критерии проверяются при U1–U5; export/delete интерфейсы можно исполнять отдельными срезами только без обхода обязательных data/lifecycle условий. [Registration mock plan](../implementation/phase-02/REGISTRATION_MOCK_DELIVERY_PLAN.md) позволяет независимые local/CI flows до внешнего SMTP/SMS. Реальные bank/delivery/provider claims требуют actual evidence.

Связь: закрытая Phase1 data/privacy и P1-20/21/25/26 — reuse evidence; Phase2 P2-38–51 — registration/analysis agreement, P2-15–27 — analytics/presentation/recurring consumers. Phase3 evidence/tax review, Phase4 advanced forecasts/scenarios (Phase2 baseline Safe to Spend — P2-12), Phase5 Copilot, Phase6 goals/Journey и дополнительные currency/crypto/budget capabilities за пределами этого acceptance, если не указаны отдельно.

## 4. Условия работы агента и Definition of Done

- Не запрашивать повторное согласование того же принятого продуктового поведения. Routine compatible choices автономны; обсуждать только реальный material departure/нерешённый technical/access/data-rights вопрос.
- До кода сверить actual source/branch/manifest/spec, dependency reports/interfaces и applicable ADR; reuse existing components, не дублировать identity, financial store или расчёты.
- Назначить/выбрать ровно один допустимый implementation task по существующему protocol. Product approval не переключает текущую задачу Phase2, не разрешает автоматическую цепочку или новую фазу.
- В отчёте трассировать каждый applicable `USR-xx-ACn` к actual implementation/test evidence. Partial coverage явно открыта и не закрывает всю историю автоматически.
- Выполнить обязательные unit/integration/real DB/RLS/concurrency/browser/financial/privacy проверки применимого scope, exact commands/exit codes/revisions. Synthetic/mock/actual vendor evidence разделены, unknown не pass.
- Сохранить source facts/Money, ownership versus usage/purpose/grants, within-tenant boundaries, confirmed classifications, no uncertain dedup и qualified freshness. Tenant staff access раскрыт и проверяется по действующим agreement/source/role conditions, без promise «только клиент видит данные».
- Поддержать actual docs/API/client/migration/runbook в assigned scope; accepted criteria не снижаются для demo. Применить [step completion policy](../implementation/STEP_ACCEPTANCE_POLICY.md): ordinary Phase1+ step можно закрыть после проверок без нового redundant review при отсутствии отклонений; phases требуют independent acceptance.
- Customer records, provider contracts, paid service, actual data processing, infrastructure/exposure и deployment сохраняют свои scoped prerequisites. Никаких новых полномочий/production claims из одной записи acceptance.

## 5. Согласованная редакция

SHA256 каждой canonical section от `### USR-xx` до следующего heading, UTF-8, LF-normalized, outer whitespace trimmed плюс один завершающий LF. В digest входят goal/UX proposal/три критерия. Это hash другого документа, не вымышленный commit и не self-reference.

| Story | SHA256 accepted section |
|---|---|
| USR-01 | df6887f8c3ea36cc3a4c143d8c8a2c6fdf925aa194c43775947d9b0ba5983271 |
| USR-02 | e3ae1488c88efdb04a4018f9e85e7f855cce7c16aa80a5589138c24217589f99 |
| USR-03 | 326e7502b37a42314e90c7c64cca9314bee4e54eafc3350c391db3e9a89356a4 |
| USR-04 | a1bd92a9b8897bca89b13dfe2948556519d072fa662bb688009241df3cecb120 |
| USR-05 | 080870bafea1393b3e877742b246af18e1dd9b4d7eb199b8ca83a00ae0d60b2c |
| USR-06 | b758593195f24c51391feb9036219460f6ac852554c49b17eba1d701a36eb244 |
| USR-07 | b290956de9e0826d284a7035a10bd74686221051ee40c5d465daf7f5cbd41c35 |
| USR-08 | e90f1fd83799a4f541ce66c38df80b062bc1b1bcf4780bf41430d944654891d7 |
| USR-09 | a82d16b7a7ec8d32bbfbfc73427c0af740195b543971fe335f8eddfc821a00f3 |
| USR-10 | 8c69480c217930e2ffb3178b00c49e4dff4870084338f9693df18dd018e1e00e |
| USR-11 | f6dd78d407adaf35df840e7b5393e3a497ae31925e96f9bff6007658d2dcf25c |
| USR-12 | 639fe7d3f23ce1751ae3b811d808aa4aff77775c24deafc9d127200efe680b07 |
| USR-13 | c2bca6302423bfd8ac7e4174e42ff41ccdbd038d2412aeaa4c5d4fe270e55d3c |
| USR-14 | b5fdc1ad8094f9f5d4f1fbaa5fc973924e3f787ee5cc7a9e509ec03f6908280e |
| USR-15 | 032e9734746192b6d849002978e4b4ecf94414ee5ddcebe695e20607b77cc8fb |
| USR-16 | eb76f06b01c9805c4c80359104f5a10e9e09295a469cd0113d44d1d12926a9b3 |
| USR-17 | 2839fa785258ee6a558d16c32f3c55936fbfce031e2f240d04415bcd0bf4a583 |
| USR-18 | c3f469ff756f9b74bc575e602d1e3c4fbd9d1eb0bdc5361fb93d063a2cbb8074 |
| USR-19 | 83e3858578cc0d8000619c44c720fe77ed0fdc43a57a7a327b94cdd282632ef7 |
| USR-20 | 2e786ac1f92cb5bb853b85bfd9877e7a088b711e8fd7728ea8757d7b314652bd |

Изменение семантики/критериев требует traceable нового решения; acceptance этой редакции не переносится автоматически на будущие изменённые sections. Исторический [draft report](../implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md) сохраняется; [current acceptance report](../implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md) фиксирует проверки и handoff. Accepted OPD-17–25 и остальные role/navigation decisions не переписываются.

## Phase2 reconciliation — 2026-12-09

Current implementation ownership and evidence: [Phase2 story/task map](../implementation/phase-02/USER_STORY_TASK_MAP.md). Earlier U/W labels and Phase1 placement are historical planning labels; Phase1 is accepted and is not reopened. Accepted product text remains unchanged. Task implementation and hosted-provider evidence are verified separately. ADR-025 preserves one principal-wide CLASSIC/MODERN preference.

Historical local planning reports were not imported as current execution evidence. Their source checkout is retained; [source fingerprints](../implementation/phase-02/USER_STORY_SOURCE_INPUTS.json) and the linked Phase2 reconciliation report record this transfer. Earlier report-link labels refer to that reconciliation context, not to a claim that old Phase1 draft reports were new accepted task reports.
