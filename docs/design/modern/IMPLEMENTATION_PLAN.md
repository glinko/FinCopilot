# MODERN — интеграция в план разработки Financial Copilot

**Proposal ID:** PLAN-UI-MODERN-001  
**Дата / версия:** 2026-12-07 / 0.1  
**Статус:** proposed; документационная интеграция выполнена по запросу maintainer. План требует независимой проверки при принятии будущего implementation baseline.  
**Область:** общий UI и дашборды CLASSIC/MODERN в Phase 2; последующие возможности в своих фазах. Реализация и публикация этим документом не заявляются.

## 1. Решение о последовательности

Запрос maintainer: включить предоставленный MODERN-дизайн в дальнейшую разработку примерно после или совместно с классическими UI-дашбордами.

**Рекомендация:** общие контракты и компоненты готовить вместе с CLASSIC; первый проверяемый CLASSIC vertical slice довести до рабочего результата; сразу после него добавить MODERN Present/Past на тех же компонентах и API в той же волне Phase 2. Не ждать окончания всех классических экранов, сложных прогнозов или AI. Дальше реализовывать общую возможность один раз и давать ей два представления.

Это последовательность работ, а не разрешение запускать несколько задач или агентов одновременно. Каждый run сохраняет действующий single-task scope. Новые работы выбираются только после утверждения соответствующего pack/задачи и актуальной проверки интерфейсов. Advisory dependencies не превращаются здесь в новые hard edges; реальные препятствия фиксируются для затронутого среза.

| Когда | Результат | Что можно делать совместно с CLASSIC |
|---|---|---|
| Подготовка P1-20 / Phase 2 reconciliation | Общие DTO/view models, форматирование Money, scope/freshness/state, серверные фильтры и review-контракты | Учесть обе композиции при проектировании; P1-20 сохраняет свой утверждённый scope, без автоматического добавления второго shell |
| Начало Phase 2, общий API и UI | Общие компоненты, один запрос/расчёт, совместимые маршруты и invalidation | Макеты и adapters для CLASSIC и MODERN; не два движка и не два хранилища |
| Первый проверенный CLASSIC Today + история | Достоверные суммы, счета, свежесть, переход к операциям | Это наблюдаемый контракт, на который опирается первый MODERN |
| Сразу после первого CLASSIC slice, до окончания всех CLASSIC dashboards | MODERN Present/Past, mobile navigation и безопасное переключение | Остальные Classic charts/review/business views развиваются на той же базе |
| Когда доступны общие Phase 2 commitments/calendar/review | Базовый MODERN Future и timeline-представление | Тот же календарь и ограничения планирования, что у CLASSIC Future |
| Phase 3 | Business-purpose review, документы и разрешённые экспорты в обоих UI | Одни evidence/review-компоненты; загрузка чеков зависит от защищённого storage lifecycle |
| Phase 4 | Расширенные горизонты, сценарии, модели дохода, прогнозы, runway | Общие domain results и assumptions; две композиции результата |
| Phase 5 и отдельно определённые расширения | Контекстный Copilot; позднее разрешённые OCR/voice/receivables/sharing | Общие scoped tools и confirmation UX; эти возможности не задерживают первый MODERN |

Никакая календарная дата или оценка трудозатрат не обещается: они определяются по фактическому состоянию первой CLASSIC-реализации и ресурсам команды.

## 2. Входные материалы и границы доказательств

- [Оригинальная спецификация EN](reference/FinCopilot_Modern_Design_EN.md) — 44 истории, исходные M0–M4, acceptance criteria и proposed API.
- [Галерея](reference/DASHBOARDS_EN.md) — шесть просмотренных иллюстраций: Present, Past, Future, mobile, lifecycle, architecture.
- [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) — SHA-256 архива и каждого исходного файла. Оригиналы сохранены byte-for-byte; корректировки находятся в этом плане и DESIGN_SYSTEM, а не внесены задним числом в источник.
- [DESIGN_SYSTEM](../DESIGN_SYSTEM.md#modern) — действующий каталог представлений; CLASSIC сохранён.
- [Отчёт интеграции](INTEGRATION_REPORT.md) — baseline, изменения, проверки и открытые решения.

Все изображения — wireframes с синтетическими данными, не снимки реализованного приложения. В частности, видимые Copilot, импорт, сценарии и ручное добавление наблюдения не означают готовые функции первого релиза. Иллюстративный teal не заменяет автоматически существующий brand/token contract. Dark theme обозначена в пакете как цель и требует отдельного дизайна и проверки; она не является обязательным условием первого полезного MODERN.

Источник использует GitHub snapshot `291fdfdef6643f6ba5b854ea160721ce204d3207`. Текущий локальный baseline анализа — `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, ветка `codex/p1-16-financial-taxonomy`. Source, применённая схема и runtime по-прежнему различаются.

## 3. Сверка с текущим проектом

| Входное предложение | Обнаруженная база / различие | Принятое в этом плане направление |
|---|---|---|
| CLASSIC и MODERN используют одну систему | Уже есть BFF, scope, exact Money, источники, классификации, allocations и общий API | Reuse; новый ledger, `/modern-api` и отдельная provider integration не нужны |
| P1-16 ещё pending; D3 про category precedence открыт | P1-16 completed в manifest; [таксономия](../../architecture/FINANCIAL_TAXONOMY.md) реализована внутренне, HTTP/UI ещё не добавлены | Использовать существующую таксономию; доставку через API согласовать в соответствующей UI-задаче |
| Возможный accountant-first priority | [ADR-020](../../decisions/ADR-020-category-confirmation-precedence.md) принят: подтверждения защищены, конфликт явно разрешает Owner | Действует ADR-020; не открывать это решение заново из-за старого текста пакета и не вводить accountant-role |
| Past: полные фильтры, поиск и хронология | Текущий transactions endpoint ограничен pagination; полный server search/date ordering — задача развития P1-20 / Phase 2 API | Общее расширение для обоих UI; сортировка одной загруженной страницы не считается историей в правильном порядке |
| Financial Event model, lifecycle и matching | Phase 2 уже описывает recurring series, commitments, occurrence ID/status, source revisions и settlement relationship | Сначала совместить определения; не создавать параллельную универсальную таблицу событий ради редизайна |
| M2/M3 содержат manual/CSV, recurrence и historical analysis | Часть уже запланирована раньше: P1-23, Phase 2 analytics/recurrence | Подключать по готовности владельца capability, не откладывать её только из-за номера M-релиза |
| M4 объединяет receipts, business UI, AI и runway | В проекте эти возможности принадлежат разным фазам | Receipts/business purpose — Phase 3; runway/scenarios — Phase 4; Copilot — Phase 5; прочие расширения отдельно |
| Полные assets/net worth и credit/debt summary | Cash summary не является net worth; присутствие account DTO не гарантирует полный debt/valuation aggregate | Первый Present показывает только поддержанные показатели; остальное — insufficient data/unavailable до контрактов |
| P0/P1/P2 и M0–M4 внутри архива | Это приоритеты/релизы источника, не номера фаз и не задания manifest | Использовать таблицу соответствия ниже; не создавать фазу Modern M1 поверх Phase 1 |

P1-17/18/19/20/21/22 остаются pending на baseline анализа; P1-23 — отдельно выбираемая optional-задача. Их конкретный эффект проверяется по источникам и report перед реализацией. Существующая shell/demo не считается готовым финансовым дашбордом.

## 4. Срезы для детализации implementation pack

Названия ниже — planning slices, **не новые task IDs**, не запись в manifest и не multi-task execution batch. При подготовке Phase 2 pack их нужно встроить в существующие задачи или выделить ограниченные отдельные шаги, сохранив единственного владельца общих контрактов.

### 4.1. Общая база вместе с CLASSIC

Координация с P1-20 и предложенными P2-15–P2-20. Собрать переиспользуемые Money, DataFreshness/Coverage, Unknown/Partial/Error, AccountSummary, transaction detail/list, classification/allocation forms и evidence links. Возвращаемые UUID, ревизии, суммы и фильтры едины; форма классификации учитывает ADR-020 и не подтверждает purpose/tax state побочно.

Зафиксировать canonical navigation context и очистку при actor/tenant/session/workspace change. UI-состояние mode не является access grant. Общий view model допустим; отдельная authoritative financial calculation в frontend — нет.

**Выход:** первый CLASSIC slice показывает разрешённые счета/суммы и историю, раскрывает источники, корректно обрабатывает неполноту/ошибки; shared contracts готовы к второй композиции. Никаких требований сначала реализовать все CLASSIC экраны.

### 4.2. Переключение и shell MODERN

Present — обычная стартовая перспектива после явного выбора MODERN. Deep link, refresh, Back/Forward сохраняют запрошенный разрешённый экран. Onboarding и отсутствие доступа имеют приоритет. Кандидаты маршрутов из пакета: `/modern/present`, `/modern/past`, `/modern/future`; окончательные routes согласуются с текущей Next shell без поломки CLASSIC URLs.

Desktop: Past / Present / Future в верхней навигации; workspace, tenant, settings/privacy/help и переключатель доступны постоянно. Mobile: нижняя навигация, safe areas, карточки вместо широких таблиц. Swipe необязателен. Кнопка/панель Copilot до готовности AI явно недоступна либо не выводится как активная возможность; основная работа не зависит от AI.

Предпочитаемое предложение из архива: server-side `interface_mode`, user + tenant, expected revision, синхронизация desktop/mobile; существующим пользователям CLASSIC. Это **проектный вариант**, а не уже принятый persistence/API/retention contract. Перед разработкой выбрать точную схему и endpoint, поведение сохранения/ошибки, default для новых пользователей и fallback при выключении MODERN. Запрет на неявное localStorage из текущего каталога сохраняется до решения.

Переключение сохраняет поддержанные фильтры/выбранный объект; несохранённая форма предлагает save/discard/cancel. После утраты доступа сохранённая ссылка/настройка не восстанавливает запрещённые данные. Выключение возможности возвращает CLASSIC с безопасной точкой входа, без уничтожения данных и без повторного импорта истории.

**Выход:** desktop/mobile switch, default/deep-link/navigation/error сценарии и Classic regression проверены; персональная настройка не подменяет consent или финансовые разрешения.

### 4.3. Первый полезный MODERN: Present + Past

**Present:** per-currency/ownership cash summary, разрешённые счета и известные balance observations, current/available отдельно, `as_of`, missing/stale/partial, понятный следующий шаг. Debt/credit — отдельно и только из поддержанного контракта. No data не превращается в $0; predicted income не входит в actual cash.

**Past:** server-side фильтры/пагинация/хронология, история и canonical detail, эффективная категория с provenance, category-only confirmation/conflict и allocation по готовности общего writer. Подтверждение появляется в обоих представлениях после invalidation. Автокатегории, массовые действия и правила включаются только с соответствующими server contracts.

Обычное чтение идёт из авторизованной локальной истории. Отказ провайдера отделён от доступности сохранённых данных; условия удержания/отзыва доступа сохраняются. Не создавать browser offline-cache финансовых данных для выполнения этой истории.

**Граница первого среза:** Future честно показывает unavailable до общего planning capability; AI, full net worth, voice, универсальная Event schema и invoices не входят в его обязательную готовность. Базовый review одной операции нужен; mixed-use allocation можно выделить в ближайший отдельный шаг, если общий контракт ещё не готов. Это явное деление исходного source M1, где PAST-07 обозначен P0; результат без него называется Present/Past vertical slice, а не полным source M1.

**Выход:** реальные API → Present → Past → проверка/исправление категории → CLASSIC с тем же canonical ID/суммой/новым решением; mobile и отрицательные access/currency/null/revision сценарии. Полный первоначальный milestone включает PAST-07 после готовности attribution, не скрывая отложенную часть.

### 4.4. Базовый Future вместе с CLASSIC calendar/planning

Координация с предложенными P2-10/11/12/19/20 и решением P2-01 о границе планирования. Показать общий календарь/список обязательств, ручные подтверждённые occurrences, origin/state, expected income/reserves и объяснение расчёта. Если estimator отложен, показать только поддержанные commitments и planning inputs.

Первый horizon — действующий согласованный Phase 2 baseline (в draft до 30 дней), а не автоматическое обязательство поддержать 30/60/90 из макета. Basic matching согласуется с существующим settlement handling: источник предлагает one occurrence → one posted transaction с явным подтверждением. Поведение pending, corrections и removal должно сохранить инварианты Phase 2/P1-13; неоднозначные/частичные оплаты остаются видимыми без auto-match.

Financial Event — сначала общий product/view contract для fact / plan / prediction / scenario. Нужна reuse/gap-матрица по commitment/recurrence/source/domain event перед выбором schema. P1-18 outbox не заменяет продуктовый lifecycle, а P1-13 canonical identity не заменяет plan-to-actual link. Confirmation плана не двигает баланс; связывание не создаёт вторую транзакцию. Истечение срока не доказывает неисполнение.

**Выход:** будущий план → подтверждение → поступивший факт → проверенный link; exact Money, revision/uniqueness, no-double-counting, correction/revocation и deletion/restore проверены. Возможное расширение lifecycle/model проходит собственное решение, не вносится как CSS-задача.

### 4.5. Расширения по существующим фазам

- **Phase 2:** historical comparisons, детерминированные insight/recurrence, review и business/unified cash analytics предоставляются обоим UI по общей готовности. Номер M3/M4 источника не задерживает уже предусмотренную аналитику.
- **Phase 3:** receipts/business purpose/evidence, подтверждённые расходы, accountant-ready exports. OCR отделён от загрузки файлов и не обязателен для раннего evidence flow.
- **Phase 4:** 60/90 дней и другие расширенные горизонты, assumptions/scenarios, прогнозы нерегулярного дохода, оценка ошибок, liquidity/runway. Бюджеты/цели требуют согласования собственных моделей и не меняют actual balance.
- **Phase 5:** contextual Copilot Past/Present/Future, observe → explain → propose → confirm → execute только через scoped deterministic tools, purpose-specific consent и действующие data rights. Нет money movement.
- **Отдельные решения:** invoices/receivables/partial payments, accountant source-sharing/roles, произвольные assets/FX/net worth, внешние voice/OCR. Не активируются автоматически ни MODERN, ни названием PROFESSIONAL.

## 5. Сопоставление всех 44 историй источника

Ниже IDs — ссылки на исходные истории, не новые задания репозитория. Слова «общий контракт» означают, что возможность строится для обоих UI. Сопоставление переопределяет календарную очередность M0–M4 источника, сохраняя смысл и отмеченные ограничения.

| Story IDs | Когда / владелец capability | Реализация в плане |
|---|---|---|
| MOD-01, MOD-02, MOD-03, MOD-04 | Phase 2, shell/shared UI | Switch, Present entry, shared context/data, invalidation; §4.2–4.3 |
| ACC-01 | Existing workspace flows / P1-20, reuse в первом MODERN | Shared context без новых прав |
| ACC-02 | Existing provider readiness / P1-20 | Тот же connector/repair/disconnect; редизайн не включает новый provider |
| ACC-03, ACC-04 | Optional P1-23 после отдельного выбора | Statement/manual input не gate первого MODERN; controls unavailable до готовности |
| NOW-01, NOW-02, NOW-04 | Phase 2 initial Present | Observed balances, coverage, cash/debt/credit, §4.3 |
| NOW-03 | Valuation/FX/asset contract, после initial Present | Net worth unavailable/partial до надёжных моделей |
| PAST-01, PAST-03 | P1-20 / Phase 2 shared API, initial Past | Server history, effective category и explicit correction |
| PAST-02 | P1-16 taxonomy + P1-20 exposure / Phase 2 review | Provider suggestions отдельно от защищённых подтверждений |
| PAST-04 | Phase 2 или отдельно согласованный scope | Rules/bulk после server preview/conflicts; не новое массовое подтверждение налогов |
| PAST-05 | P1-13 facts + Phase 2 relationship review | Кандидат, а не удаление совпавших покупок |
| PAST-06 | Phase 2 analytics | Сопоставимые периоды и drill-down, не отложено до advanced forecasts |
| PAST-07 | P1-17/20 attribution + Phase 2 shared form | Ближайший отдельный шаг при неготовности общего writer; обязателен для полного source M1 |
| PAST-08 | Phase 3 secure evidence; OCR отдельно | Чеки не ждут запуска Copilot |
| FUT-01, FUT-03, FUT-07 | Phase 2 commitments/review; модель уточняется до schema | Manual plan, fact distinction, reviewed matching; §4.4 |
| FUT-02 | Phase 2 baseline recurrence, Phase 4 evaluated models | Подтверждённые серии и evidence; одно включение occurrence |
| FUT-04, FUT-05 | Phase 2 только утверждённый короткий baseline; расширение Phase 4 | Cutoff/minimum balance/coverage; 60/90 и advanced risk позднее |
| FUT-06 | Phase 4 | Отдельная ветка предположений; actual ledger неизменен |
| FUT-08 | Goals/reserves/budgets при reconciliation Phase 2/4 | Лимит бюджета не cash; planned contribution не actual progress |
| AI-01, AI-02, AI-03, AI-04, AI-05 | Phase 5 | Контекст, sources, opt-in briefings, suggestions, confirmed tools |
| MOB-01 | Первый MODERN, Phase 2 | 320/390/768px, touch/keyboard, focus, safe areas |
| MOB-02 | Phase 5 | Copilot sheet/full-screen после AI readiness |
| INP-01 | Manual provenance readiness / отдельно разрешённый voice parsing | Draft/confirm; никаких bank facts из распознавания |
| BIZ-01 | Phase 2 cash analytics; richer accounting отдельное решение | Cash-based result, не неподтверждённый P&L |
| BIZ-02 | Phase 2/3 spending/attribution; budgets после модели | Общая бизнес-аналитика не задерживается до M3 источника |
| BIZ-03 | Отдельный receivables/partial matching contract | Не часть первого UI-редизайна |
| BIZ-04 | Отдельный role/source-sharing contract | Export специалисту не равен постоянному доступу; admin не bypass |
| BIZ-05 | Phase 4 | Burn/cash base/uncertainty; нулевой burn не выдуманный runway |
| GOV-01 | P1-19/21 и все срезы | Revoke/delete/export/restore охватывают новые preference/derived objects |
| OPS-01, OPS-02 | Первый MODERN и каждый прирост | Classic fallback, source/schema/runtime разделены; local history при provider outage |

## 6. Решения, которые нужно закрыть до затронутого среза

| Вопрос | Рекомендация / ограничение | Владелец и момент |
|---|---|---|
| Route/switch/default/persistence | Existing users → CLASSIC; MODERN entry → Present; server user+tenant preference — предложенный вариант | Maintainer + frontend/backend, до switch implementation |
| Scope начального MODERN и allocation | Выделить Present/Past slice; честно отделить от полного source M1 | Maintainer + pack owner, до Phase 2 pack approval |
| Категории | ADR-020 уже действует; source D3 не новое открытое решение | Domain/UI owner, при API/form exposure |
| Events/occurrences/lifecycle | Reuse Phase 2 commitments; схему выбирать после сравнительной матрицы | Domain owner, до persistence/matching |
| Cutoff/reserve/short horizon | Общий Phase 2 контракт; неполная опора удерживает estimate | Domain/QA, до Future estimator |
| Retention/delete/export/recovery | Новые objects включить в действующую privacy model, без придуманного срока | Privacy/security owner до новых storage migrations |
| Theme и wireframe details | Teal иллюстративен; system fonts, tenant tokens; light first, dark отдельно | UX/maintainer до visual implementation |
| Performance budgets | Пакет предлагает list p95 ≤800ms / Present ≤2.5s / warm switch ≤300ms на 100k synthetic rows | Сначала baseline device/network/cache/sample; значения не измерены и не приняты как SLO |

Решения по AI/receivables/roles/FX не блокируют независимый Present/Past. Необходимые privacy/access/financial controls затронутого среза остаются обязательными.

## 7. Проверки для задач реализации

1. **Parity:** одинаковые UUID, Money, source/classification revisions и права в CLASSIC/MODERN; исправление в одном UI обновляет другое.
2. **Навигация:** ordinary Modern entry → Present; deep link/refresh/Back/Forward; shared filters; unsaved form; неуспешное сохранение preference; disable flag → CLASSIC.
3. **Data honesty:** null/unknown timestamps/partial/stale, currencies, cash/debt/credit; планы и кредитный лимит не увеличивают actual cash.
4. **Privacy:** negative tenant/source/consent, revoked job/cache/detail, late responses и logout; никакого расширения доступа через scenario/event/link.
5. **Past:** полный server-filtered result set, stable chronology/page boundaries, revision conflicts, category-only writes, allocation conservation.
6. **Future по готовности:** source cutoff, pending/posted, duplicate occurrence, fulfilled plan, correction/removal/unlink, expired not proof of failure; один план не создаёт вторую транзакцию.
7. **Responsive/accessibility:** 320/390/768px и desktop, 200% zoom, клавиатура, screen reader, non-color states, safe areas и focus return; dark отдельно при реализации.
8. **Runtime/recovery:** actual PostgreSQL RLS, additive migration/upgrade/protected restore при storage changes; shared build/generated client/browser checks; Classic rollback без destructive downgrade.
9. **Измерение:** source-revision-bound evidence, latency/volume profile и approved aggregate UX metrics без merchants/amounts/private IDs. Performance/forecast quality не объявляются проверенными по макетам.

Эти проверки — требования к будущим задачам. В ходе интеграции документации выполнены только проверки, записанные в INTEGRATION_REPORT.
