# Боковая панель с раскрывающимися ролями

**Дата / версия:** 2026-12-09 / 0.1.
**Статус:** accepted_product_direction — прямое визуальное указание maintainer; группы и настройки реализованы на изолированном стенде в [P2-50](../operations/DASHBOARD_PRESETS.md). Обзор и три экрана ролей проходят [проверку P2-34](../implementation/phase-02/reports/P2-34_REPORT.md).
**Область:** общий navigation shell для own-tenant administrator/аналитических workspaces, с отдельным platform-operator context при наличии права.
**Связь:** [admin plan](../implementation/phase-02/TENANT_MANAGEMENT_PLAN.md), [analysis access](../implementation/phase-02/TENANT_ANALYSIS_ACCESS_PLAN.md), [TAD](TENANT_ADMIN_USER_STORIES.md), [TAN](TENANT_ANALYST_USER_STORIES.md).

## 1. Зафиксированное решение

Maintainer указал: слева — список всех ролей; administrator видит их раскрывающимися группами, по клику открывает доступные роли dashboards/tools; вверху — собственные dashboards администратора.

В tenant context это означает все **tenant role profiles**: Tenant Administrator, Statistics Analyst, Account Reviewer, Transaction Analyst. Platform Operator — отдельный platform scope, доступный только при отдельной назначенной platform authority; tenant administrator не становится оператором платформы из-за наличия navigation catalog. Все перечисленные роли поддерживаются общей схемой, но выводятся в разрешённом контексте.

Предыдущие product requirements о default read всех authorized accounts+transactions для Tenant Administrator сохраняются. Открытие analyst role group не требует назначать администратору себе ещё одну transaction-role. Недоступный/не реализованный instrument обозначается честно; role group не активирует новую capability, data purpose или provider.

## 2. Пример структуры tenant administrator

Названия пунктов ниже — предлагаемые labels, не новые существующие URL и не обещание готовой аналитики. Собственные administrator dashboards — первые пункты первой группы.

```text
[Логотип и название организации]
[Явно выбранный тенант]

▼ Администратор тенанта
    Дашборды
      Обзор организации
      Требует внимания
      Последние изменения
    Управление
      Клиенты и заявки
      Команда и роли
      Брендинг и публикации
      Функции и дашборды
      Регистрация и соглашения

▸ Аналитик статистики
    Дашборды
      Клиенты и активность
      Onboarding и подключения
      Назначение счетов
    Инструменты
      Разрешённые периоды и выборки
      Качество и актуальность данных

▸ Специалист по счетам
    Дашборды
      Обзор счетов
    Инструменты
      Реестр клиентских счетов
      Детали и состояние источника

▸ Аналитик транзакций
    Дашборды
      Обзор транзакций
    Инструменты
      Лента и поиск операций
      Детали транзакции
      Разрешённые аналитические представления
```

В platform context при отдельной authority поддерживается группа «Оператор платформы» с собственными dashboard links сверху: платформенный обзор, tenants, attention/changes и permitted management tools. Переход к tenant data требует явного выбранного tenant и applicable tenant role, не platform operator role alone.

## 3. Поведение

- Один левый sidebar, role headers как disclosure/accordion buttons. Click header только expand/collapse; click leaf открывает нужный dashboard/tool в основной области.
- Tenant Administrator group идёт первой и раскрыта при первом входе. Внутри сначала собственные dashboards, затем management tools; analyst groups ниже. После восстановления разрешённой личной preference открыт тот же workspace/active path, без скрытого изменения tenant.
- Можно раскрыть несколько групп одновременно: single-open accordion не требуется. Own preferences хранятся по actor/tenant/navigation schema и не создают новые role grants.
- Навигация роли означает выбор представления, не impersonation и не mutation назначенных ролей. Role assignment/revoke остаются отдельными проверяемыми management flows.
- Administrator видит полный каталог tenant role groups и доступные им dashboards/tools. Реальный leaf access вычисляется по уже заданной admin authority, release/feature readiness и data/purpose rights. Unknown/unreleased/unavailable entries можно показывать disabled с объяснением, без выдачи данных или ложного «готово».
- Сотрудник с более узкими role grants видит только соответствующие profiles/допустимые пункты. Несколько назначенных профилей отображаются в одном sidebar; не нужно дублировать приложения или отдельно входить под каждой ролью.
- Main area и breadcrumb/title показывают tenant, role profile и текущий dashboard/tool. Active item/его ancestors видны; collapsed group имеет понятный active indicator и может быть раскрыта при переходе по разрешённой прямой ссылке.
- Разворачивание заголовка не запускает analytics job, bank refresh, export, money action или grant. Leaf API проверяет authorization независимо от того, откуда пользователь перешёл.
- Revocation/logout/tenant switch clears private content and stale nav results, invalidates context/generation и перепроверяет разрешённый catalog. Expand state не возвращает недоступные tenant labels/инструменты после утраты права.

## 4. Доступность и общий Design System

Поддержать keyboard Tab/Enter/Space, явные `aria-expanded`/`aria-controls`, focus/active state и screen-reader labels. Header button и leaf link — разные действия, не hover-only. На mobile sidebar переходит в accessible drawer/collapsible menu, не теряя tenant/context и приоритет собственных admin dashboards. Labels не обрезаются до неразличимых иконок без доступной подписи.

Tenant brand, CLASSIC/MODERN и role/workspace остаются независимыми. Sidebar использует общий role-navigation catalog и capability mapping; это не UI permission engine. Не закреплять ширину/URLs из текущей customer sidebar как обязательные для нового shell без actual layout review. Не объявлять PROFESSIONAL автоматически реализованным.

## 5. Проверочные сценарии

| Case | Наблюдаемое поведение |
|---|---|
| NAV-01 | При первом tenant-admin входе его группа первая/раскрыта, собственные dashboards выше остальных tools/roles |
| NAV-02 | Все tenant role groups раскрываются/сворачиваются кликом и keyboard независимо, несколько могут оставаться открыты |
| NAV-03 | Leaf открывает правильный authorized workspace, active/breadcrumb/tenant/profile согласованы; direct URL сохраняет проверки |
| NAV-04 | Narrow staff roles видят только допустимые profiles; tenant-admin default accounts+transactions не требует повторной self-role выдачи |
| NAV-05 | Tenant-admin без platform authority не получает Platform Operator tools; отдельная platform role не даёт raw tenant data |
| NAV-06 | Expansion не изменяет grants и не запускает provider/analytics writes; unavailable tools не выдают данные |
| NAV-07 | Personal expanded state, active path, tenant switch/logout/revocation/schema update не восстанавливают запрещённый content/catalog |
| NAV-08 | Mobile/keyboard/screen reader/focus/active state и длинные labels проверены; main content сохраняет понятный context |

## 6. Handoff

TAD-17 и уточнённый TAN-01 ссылаются на этот visual direction. При разработке согласовать конкретный typed navigation catalog, canonical route mapping, capability filter и preference persistence по существующим BFF/session/tenant contracts. General admin shell — P2-34; role-specific destinations — P2-34/50 using P2-15 and the authorization contract in P2-31/38. Меню само по себе не доказывает, что destinations реализованы.

Нет application code, schema migration, новых task IDs/graph/denominator или deployment в этой фиксации. Accepted OPD-17–25 criteria/digests и actual Owner-based source не меняются. [Report](../implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md) хранит baseline и документационные проверки.

## Phase2 reconciliation — 2026-12-09

Current implementation ownership and evidence: [Phase2 story/task map](../implementation/phase-02/USER_STORY_TASK_MAP.md). Earlier U/W labels and Phase1 placement are historical planning labels; Phase1 is accepted and is not reopened. Accepted product text remains unchanged. Task implementation and hosted-provider evidence are verified separately. ADR-025 preserves one principal-wide CLASSIC/MODERN preference.
