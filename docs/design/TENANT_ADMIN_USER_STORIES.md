# Администратор тенанта — user stories для обсуждения

**Версия / дата:** 0.3 / 2026-12-09.
**Статус:** maintainer поддержал role/access direction и явно задал sidebar с раскрывающимися ролями и admin dashboards сверху. TAD-01–17 детализируют требования; изменённые критерии — discussion draft, реализация отсутствует.
**Актор:** администратор конкретной организации с явно выданными delegated management capabilities. Это следующий блок обсуждения после историй оператора всей платформы.
**Связь:** [admin plan](../implementation/phase-02/TENANT_MANAGEMENT_PLAN.md), [Design System](DESIGN_SYSTEM.md), [registration plan](../implementation/phase-02/TENANT_REGISTRATION_PLAN.md).

Всё относится только к выбранной организации. По явному уточнению maintainer Tenant Administrator имеет read-only доступ ко всем разрешённым счетам **и всем транзакциям** клиентов своего tenant по роли, под действующим analysis agreement/source/purpose contract. Он не управляет всей платформой и не меняет protected mock/live delivery configuration. [Access plan](../implementation/phase-02/TENANT_ANALYSIS_ACCESS_PLAN.md) и [ADR-027 product amendment](../decisions/ADR-027-tenant-staff-analysis-access.md) фиксируют отличие от прежнего owner-only/admin-metadata baseline. Stories TAD — product IDs, не implementation tasks; [analyst TAN draft](TENANT_ANALYST_USER_STORIES.md) описывает отдельные рабочие панели. OPD acceptance не меняется.

## 1. Черновик историй

### TAD-01 — главный обзор организации

**История:** Как администратор тенанта, я хочу видеть состояние своей организации, чтобы понимать готовность сервиса и следующие действия.

**Предлагаю:** блоки «Готовность», «Требует внимания», «Последние изменения» и разрешённая статистика.

**Критерии приёмки:**

- Явно показаны организация, её статус и актуальность данных.
- В обзор попадают только разрешённые данные выбранного тенанта; недоступные блоки объясняют причину.
- Статус организации, публикация настроек и готовность регистрации показаны отдельно.

### TAD-02 — настроить бренд

**История:** Как администратор, я хочу настроить название, логотип и оформление, чтобы пользователи узнавали нашу организацию.

**Предлагаю:** редактор логотипа, утверждённых цветов, названия, support-контактов и ссылок на документы.

**Критерии приёмки:**

- Проверяются формат/размер безопасного логотипа, допустимые цвета, ссылки и читаемость.
- Сохранение создаёт черновик и не меняет опубликованное оформление автоматически.
- Arbitrary scripts/styles и настройки чужой организации недоступны.

### TAD-03 — проверить пользовательский вид

**История:** Как администратор, я хочу предварительно увидеть брендированные экраны, чтобы проверить оформление до публикации.

**Предлагаю:** desktop/mobile preview входа, регистрации, писем и стартового дашборда на синтетических данных.

**Критерии приёмки:**

- Предпросмотр использует выбранный черновик и явно отличается от опубликованной версии.
- Реальные клиентские данные и verification secrets в preview не используются.
- Внешний Google/Apple/Facebook экран сохраняет требования провайдера; полностью своё оформление там не обещается.

### TAD-04 — опубликовать и восстановить настройки

**История:** Как уполномоченный администратор, я хочу проверить и опубликовать изменения, чтобы контролировать, что увидят пользователи.

**Предлагаю:** сравнение «Сейчас / После публикации», validation и история версий.

**Критерии приёмки:**

- Публикуется только валидная текущая версия при наличии нужного права; конфликт не затирает чужое изменение.
- Ошибка публикации сохраняет предыдущую рабочую версию, результат операции можно восстановить после timeout.
- Восстановление создаёт новую проверенную версию и не возвращает отозванные права/функции.

### TAD-05 — выбрать доступные функции

**История:** Как администратор, я хочу выбирать разрешённые функции, чтобы настроить предложение нашей организации.

**Предлагаю:** каталог «Доступно», «Включено», «Недоступно» с понятными причинами.

**Критерии приёмки:**

- Изменяются только реализованные и предоставленные платформой tenant capabilities.
- Влияние отключения на пользовательские экраны понятно до сохранения; backend также проверяет ограничения.
- Checkbox не активирует платный provider, AI processing, live banking или новую обработку данных автоматически.

### TAD-06 — настроить пользовательские дашборды

**История:** Как администратор, я хочу выбрать шаблоны и виджеты, чтобы дать клиентам подходящий стартовый интерфейс.

**Предлагаю:** default CLASSIC/MODERN, разрешённые templates, порядок и видимость доступных widgets.

**Критерии приёмки:**

- Доступен только утверждённый каталог; общие финансовые расчёты и права пользователей не меняются.
- Есть synthetic preview; сохранение/публикация и fallback пользовательских настроек согласованы.
- Отсутствующая функция показывается честно, без чужих данных или выдачи mock за реальные финансы.

### TAD-07 — выбрать способы регистрации

**История:** Как администратор, я хочу выбирать разрешённые способы входа, чтобы пользователи удобно подключались к нашей организации.

**Предлагаю:** email, телефон, Google, Apple и Facebook с раздельными признаками настройки и готовности.

**Критерии приёмки:**

- Можно включить только разрешённый платформой и действительно доступный для нужного окружения метод.
- Mock/internal testing и real provider verification различаются; тестовые коды администратору не раскрываются.
- Администратор не меняет protected issuer/credentials/delivery mode, а отключение не оставляет пользователя без согласованного пути доступа.

### TAD-08 — определить правила присоединения

**История:** Как администратор, я хочу задать правила вступления клиентов, чтобы управлять доступом к организации.

**Предлагаю:** закрытая регистрация, приглашения, одобрение заявки или открытая клиентская регистрация в пределах политики платформы.

**Критерии приёмки:**

- Политика явно опубликована и проверяется сервером; старый signup attempt не обходит новую политику.
- Присоединение требует необходимых подтверждений identity/contact и явного действия пользователя.
- Клиентская регистрация не выдаёт административную роль или доступ к финансам других клиентов.

### TAD-09 — работать с клиентами и заявками

**История:** Как уполномоченный администратор, я хочу рассматривать заявки и управлять членством клиентов своей организации.

**Предлагаю:** разделы «Заявки», «Участники», «Приглашения» с минимальными разрешёнными сведениями.

**Критерии приёмки:**

- Membership lists tenant-scoped и минимизированы; accounts/transactions открываются в отдельно разрешённом read-only customer-data разделе под analysis agreement, без global cross-tenant identity search.
- Одобрение, отказ, отзыв приглашения и изменение членства требуют прав, подтверждения и истории; повтор не создаёт дубликат.
- Приостановка членства не удаляет глобальный аккаунт, чужие memberships или банковскую историю; финансовые grants остаются отдельным контрактом.

### TAD-10 — управлять командой администраторов

**История:** Как администратор с правом делегирования, я хочу приглашать коллег и выдавать отдельные management/analysis полномочия.

**Предлагаю:** отдельные разрешения на бренд/регистрацию/дашборды и специализированные Statistics Analyst, Account Reviewer, Transaction Analyst profiles вместо выдачи коллегам полного administrator access.

**Критерии приёмки:**

- Нельзя делегировать больше прав, чем позволяет собственная authority и политика платформы.
- Приглашения одноразовые/ограниченные по времени, отзыв прав применяется к последующим действиям и старым вкладкам.
- Есть согласованный путь восстановления последнего администратора; role grants дают только явно разрешённый tenant/purpose scope. Tenant Administrator включает accounts+transactions read, узкие management/analyst роли не наследуют его целиком.

### TAD-11 — устранять проблемы организации

**История:** Как администратор, я хочу видеть доступные мне проблемы и следующие действия, чтобы поддерживать готовность организации.

**Предлагаю:** свой список внимания, eligible ответственный, «В работе» и личное «Напомнить позже» в делегированном scope.

**Критерии приёмки:**

- Видны только own-tenant findings и допустимые действия; где нужен оператор платформы, причина ограничения понятна.
- Assignment не даёт прав, а workflow/snooze не скрывает unresolved/critical finding и не означает исправление.
- История, повторная проверка, сроки и потеря доступа обрабатываются так же безопасно, как в согласованных операторских требованиях.

### TAD-12 — видеть статистику своей организации

**История:** Как уполномоченный администратор, я хочу видеть разрешённые агрегаты клиентов, активности и подключения счетов.

**Предлагаю:** отдельную вкладку «Статистика» с согласованным каталогом показателей, периодом и объяснением ограничений.

**Критерии приёмки:**

- Own-tenant statistics использует aggregate projection без скрытого raw drill-down; admin/другие identified-read роли открывают отдельный customer/account/transaction workspace с собственной authorization.
- Определения, unknown/partial/stale и защита малых групп сохраняются; нельзя восстановить скрытое значение через проценты/периоды.
- Purpose/rights/retention и privacy review выполнены до реальных customer data; mock/Sandbox/production не смешиваются.

### TAD-13 — видеть историю изменений

**История:** Как администратор, я хочу понимать, кто и что менял в организации, чтобы контролировать работу команды.

**Предлагаю:** история бренда, публикаций, функций, регистрации, дашбордов и административных прав с фильтрами.

**Критерии приёмки:**

- Видны разрешённые actor/action/time/outcome/revision без secrets и лишних клиентских контактов.
- Неуспешная попытка не изображается как завершённая операция; доступ к истории проверяется отдельно.
- Management history не раскрывает чужие tenant или transaction bodies и не редактируется как обычная настройка; protected financial-read audit — отдельная разрешённая проекция.

### TAD-14 — просматривать все счета и транзакции своего тенанта

**История:** Как Tenant Administrator, я хочу видеть все счета и все транзакции клиентов своей организации, чтобы осуществлять разрешённый контроль и анализ данных.

**Предлагаю:** отдельный customer/account registry и transaction workspace; общий административный dashboard остаётся экраном управления организацией.

**Критерии приёмки:**

- Роль администратора включает accounts.read + transactions.read по умолчанию для всего authorized customer scope выбранного tenant, без назначения себе дополнительной transaction-role.
- Доступ пересекается с effective customer analysis agreement/source/purpose rights, не меняет ownership и не затрагивает accounts того же человека в другом tenant.
- Только чтение, bounded API/RLS, provenance/freshness и protected read audit; после role/agreement/source revoke старые вкладки/jobs/cache не продолжают запрещённый доступ.

### TAD-15 — делегировать специализированные аналитические роли

**История:** Как администратор, я хочу дать коллеге именно нужный вид анализа, чтобы он работал без полного административного доступа.

**Предлагаю:** отдельные Statistics Analyst, Account Reviewer и Transaction Analyst с role-specific dashboards и tenant/client/account/period scopes.

**Критерии приёмки:**

- Delegation доступна только уполномоченному admin в рамках approved tenant capability catalog; нельзя выдать platform/cross-tenant или неразрешённые поля/цели.
- Aggregate-only роль не открывает individual data, Account Reviewer не видит transactions без capability, а Transaction Analyst не получает management settings автоматически.
- Grant/revoke versioned и аудируется, assignee получает только свой scope; export/AI/действия с деньгами не включаются вслед за read permission.

### TAD-16 — контролировать покрытие соглашениями

**История:** Как администратор, я хочу понимать, какие клиентские источники доступны для анализа по действующей версии соглашения, чтобы не работать вне разрешённого scope.

**Предлагаю:** coverage/policy-version states и понятные причины исключения источника; acceptance подписывается самим пользователем в registration/onboarding.

**Критерии приёмки:**

- Соглашение связывает customer/tenant/document/version/purpose/принятие; раскрывает identified staff account/transaction read, не только unnamed statistics.
- Нет admin acceptance за клиента и legacy auto-backfill; отсутствующее/отозванное/несовместимое основание закрывает соответствующий staff read.
- Состояния source authorization, agreement, role и bank connection различаются; соглашение не заменяет provider rights или применимые data/privacy требования.

### TAD-17 — работать через боковую панель ролей

**История:** Как администратор тенанта, я хочу видеть собственные dashboards вверху боковой панели, а ниже раскрывать роли и их инструменты, чтобы быстро переходить между управлением и аналитикой.

**Предлагаю:** [единый role-based sidebar](ROLE_BASED_SIDEBAR.md): первая группа Tenant Administrator раскрыта, внутри сначала собственные dashboards; затем Statistics Analyst, Account Reviewer и Transaction Analyst, у каждой dashboards/tools. Несколько групп могут быть раскрыты одновременно.

**Критерии приёмки:**

- Administrator group и её dashboards идут первыми; все tenant role groups раскрываются кликом/клавиатурой, leaf открывает правильный main workspace с active indicator и явным tenant/profile.
- Администратор видит полный tenant role catalog, narrow staff — только назначенные profiles; header expand не меняет grants. Platform Operator section требует отдельной platform authority, а admin default accounts+transactions read не требует дополнительной self-role.
- Unavailable entries объясняют состояние; personal expand preference, mobile/keyboard и role revoke/logout/tenant switch не возвращают запрещённые данные. API/DB authorization остаётся независимой от меню.

## 2. Границы и следующие решения

Новая продуктовая роль с accounts+transactions read, узкие analyst profiles и agreement flow прямо заданы maintainer. Конкретный technical role/grant/consent/RLS contract ещё не реализован; [ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md): product amendment approved, technical implementation pending. Customer data/privacy/provider/legal rights, lifecycle и minimal fields требуют актуальной reconciliation; billing/custom domains/enterprise SSO не добавляются этим решением. TAD-12 не наследует platform operator authority и не снимает aggregate privacy controls.

При обсуждении можно ответить по TAD IDs; уже заданные admin accounts+transactions scope, разделение ролей и sidebar visual direction повторного подтверждения не требуют. Остальные уточнённые TAD-01–17 acceptance details — draft_for_discussion до отдельного решения по текстам. Поиск, API/migrations, exact role mappings и тесты готовятся после bounded contract reconciliation.

Предлагаемая delivery связь: overview/brand/registration/administrators — Phase1 admin extension; dashboard presets — Phase2; actual data/delivery/security/release — существующие scoped gates. Это не новый task graph или batch.

[Отчёт подготовки](../implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md) хранит source baseline и документационные проверки. OPD acceptance находится отдельно в [product record](OPERATOR_STORIES_17_25_ACCEPTANCE.md).

## Phase2 reconciliation — 2026-12-09

Current implementation ownership and evidence: [Phase2 story/task map](../implementation/phase-02/USER_STORY_TASK_MAP.md). Earlier U/W labels and Phase1 placement are historical planning labels; Phase1 is accepted and is not reopened. Accepted product text remains unchanged. Task implementation and hosted-provider evidence are verified separately. ADR-025 preserves one principal-wide CLASSIC/MODERN preference.
