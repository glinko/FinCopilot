# Специализированные роли тенанта — аналитические dashboards

**Дата / версия:** 2026-12-09 / 0.2.
**Статус:** product direction подтверждён maintainer; TAN-01–08 и детальные критерии ниже — discussion draft, ещё не отдельное согласование implementation baseline.
**Parent:** [tenant analysis access plan](../implementation/phase-02/TENANT_ANALYSIS_ACCESS_PLAN.md), [TAD](TENANT_ADMIN_USER_STORIES.md), [ADR-027 product amendment](../decisions/ADR-027-tenant-staff-analysis-access.md).

Администратор тенанта по явному решению пользователя имеет accounts+transactions read для всего разрешённого клиентского scope своей организации и делегирует коллегам более узкие роли. Аналитики работают в собственных role-specific panels; platform operator overview не получает нового cross-tenant финансового доступа. Разделение не отключает customer analysis agreement, source/purpose checks, read-only banking, точный Money и RLS.

## Роли и стартовые экраны

| Профиль | Стартовый экран | Область данных |
|---|---|---|
| Statistics Analyst | Клиенты/cohorts, usage designation, onboarding/connectivity/freshness, privacy/quality | Разрешённые агрегаты без individual detail |
| Account Reviewer | Клиенты и счета, account detail, разрешённые balance/source/freshness поля | Assigned tenant/client/account scope |
| Transaction Analyst | Лента и detail транзакций, client/account/period filters, источник и coverage | Assigned/all authorized transaction scope |

Это независимая persona от CLASSIC/MODERN. Совмещение ролей открывает несколько рабочих контекстов, но не даёт другим коллегам ту же комбинацию. Full admin control остаётся отдельным экраном; роль аналитика не должна открывать настройки бренда, делегирования или регистрации автоматически.

## Истории для обсуждения

### TAN-01 — открыть свой аналитический workspace

**История:** Как аналитик, я хочу попадать на панель своей роли, чтобы сразу работать с разрешёнными мне задачами.

**Визуальное решение maintainer:** [sidebar с раскрывающимися role groups](ROLE_BASED_SIDEBAR.md), внутри dashboards/tools. При нескольких ролях они находятся в одном sidebar; leaf выбирает workspace, header только expand/collapse. Tenant selection остаётся отдельным явным контекстом, без изменения назначенных ролей при навигации.

**Критерии приёмки:**

- Видны tenant, профиль, разрешённые инструменты и актуальность данных; недоступные роли не включаются через URL.
- Management functions не появляются без отдельной capability; смена профиля не расширяет data scope.
- После отзыва роли/истечения сессии старые результаты скрываются, API/jobs/cache также прекращают запрещённый доступ.

### TAN-02 — анализировать aggregate statistics

**История:** Как Statistics Analyst, я хочу видеть согласованные показатели клиентов и использования продукта, чтобы оценивать состояние своей организации.

**Предлагаю:** cohort/period charts с approved metrics и объяснением suppressed/partial/unknown состояний.

**Критерии приёмки:**

- Используется отдельная metric projection; aggregate-only роль не открывает raw accounts/transactions/customer identity list.
- Population/window, distinct contributors, designation/denominators и protection по малым группам/разности сохраняются.
- Mock, Sandbox и production разделены; отсутствие данных не выдаётся за нулевую активность.

### TAN-03 — просматривать разрешённые счета клиентов

**История:** Как Account Reviewer, я хочу находить клиентские счета в своём scope, чтобы анализировать доступные accounts и качество их данных.

**Предлагаю:** searchable/paginated реестр, client/account filters, detail с минимальными разрешёнными identity/source/balance fields.

**Критерии приёмки:**

- Каждый list/detail/count проверяет role grant, tenant, customer agreement и source rights; чужой tenant или excluded source отсутствуют.
- Legal ownership, account usage, currency, unavailable balances и freshness различаются; source facts не редактируются.
- Transaction feed отсутствует без transaction capability, а balance null не превращается в zero.

### TAN-04 — исследовать отдельные транзакции

**История:** Как Transaction Analyst, я хочу просматривать и фильтровать отдельные разрешённые транзакции, чтобы выполнять предусмотренную соглашением аналитическую задачу.

**Предлагаю:** transaction list/detail с period/client/account/status/category filters в пределах принятого contract.

**Критерии приёмки:**

- Scope/fields/period применяются сервером ко всем поискам/страницам/detail; минимальный account context не даёт доступ к другим счетам.
- Exact Money/currency, source versus enrichment, pending/posted/correction/removal, provenance и uncertainty остаются достоверными.
- Нет source editing, payment actions, implicit exports или отправки данных во внешние AI/analytics tools.

### TAN-05 — переходить между аналитическими представлениями

**История:** Как специалист с несколькими разрешениями, я хочу переходить от клиента/счёта к его транзакциям, чтобы сохранять контекст анализа.

**Предлагаю:** contextual links, фильтры и возврат к прежнему списку без сохранения запрещённых результатов.

**Критерии приёмки:**

- Target проверяется независимо; raw detail доступен только при соответствующей capability и действующем agreement/source scope.
- Aggregate-only chart не получает скрытый обход suppression; отдельный identified workspace явно обозначает свой уровень доступа.
- Back/forward, saved filters и переподключение браузера не возвращают данные после утраты роли/согласия.

### TAN-06 — понимать основание доступа

**История:** Как специалист, я хочу видеть цель и границы своего анализа, чтобы работать с данными только в разрешённом scope.

**Предлагаю:** краткую scope/purpose подсказку и reason/task context там, где этого требует принятая access policy.

**Критерии приёмки:**

- Видны только необходимые policy/version/scope metadata, без чужих подписей/документов/credentials.
- Missing/expired authorization показывает понятный отказ, а не возможность оформить согласие за клиента.
- Нельзя увеличить поля/period/customer scope вводом reason или переключением фильтра.

### TAN-07 — продолжать работу при частичных данных

**История:** Как аналитик, я хочу понимать coverage, freshness и ошибки источников, чтобы не делать выводы из неполной информации.

**Предлагаю:** блоки ready/partial/stale/unavailable с as-of и объяснением неохваченных источников.

**Критерии приёмки:**

- Ошибка/unknown не заменяется нулём; неполный период не называется полной историей.
- Падение провайдера не стирает разрешённую локальную историю, но stale/ограниченная coverage видна.
- Dashboard не инициирует новые bank/paid refresh calls и не выдаёт broad provider token ради обновления charts.

### TAN-08 — работать с проверяемым доступом и результатами

**История:** Как уполномоченный специалист, я хочу, чтобы аналитические чтения и полномочия были прослеживаемыми, сохраняя confidentiality.

**Предлагаю:** protected read audit и отдельные, по умолчанию отсутствующие export/AI capabilities.

**Критерии приёмки:**

- Audit хранит actor/tenant/purpose/target reference/version/time/outcome без transaction body в application logs.
- Role/consent/source revoke, queued jobs и restore не воскрешают старую authority или ранее подготовленный результат.
- Возможность смотреть данные не означает возможность скачать их, поделиться наружу или запустить стороннюю AI обработку.

## Handoff

TAN stories развивают подтверждённое разделение труда; конкретные UX/criteria обсуждаются отдельно. Current source Owner-only path не изменён. Actual customer/provider/legal rights, версия соглашения и role/grant/RLS contract подготавливаются по A–E plan до затронутых новых reads. Assigned bounded step и independent phase/release gates сохраняются.

[Отчёт изменения](../implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md) хранит baseline и documentation checks. OPD-17–25 accepted criteria/digests не меняются: новый authorized identified-data workspace не является обходом их aggregate-output contract.

## Phase2 reconciliation — 2026-12-09

Current implementation ownership and evidence: [Phase2 story/task map](../implementation/phase-02/USER_STORY_TASK_MAP.md). Earlier U/W labels and Phase1 placement are historical planning labels; Phase1 is accepted and is not reopened. Accepted product text remains unchanged. Task implementation and hosted-provider evidence are verified separately. ADR-025 preserves one principal-wide CLASSIC/MODERN preference.
