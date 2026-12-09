# FOLLOWUP-QUILTT-MULTI-01 — MX и Finicity через Quiltt: план Sandbox-поддержки

**Дата / версия:** 2026-12-08 / 0.1  
**Статус планирования:** proposed; подробный план подготовлен по прямому запросу maintainer. Независимое принятие implementation baseline ещё не записано.  
**Цель:** доказать отдельно для MX и Finicity полный путь через Quiltt: браузерное подключение синтетического банка → серверная проверка → привязка счетов → импорт в каноническую БД → чтение через API и UI → повторная синхронизация и безопасное завершение.  
**Область:** существующий Phase1 / owned Quiltt SANDBOX, только синтетические учреждения и минимальный продукт Account Balances & Transactions.

## 1. Что найдено в текущем плане

Полная поддержка MX/Finicity со сквозным доказательством **не была оформлена**. В ROADMAP есть общий FOLLOWUP-QUILTT-MULTI-01; [receipt от 2026-12-07](../../providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md) подтверждает настройки, но прямо оставляет app extension / actual synthetic-bank E2E открытыми. P1-05/11/12 и их отчёты не доказывают работающий MX/Finicity путь.

| Слой | Подтверждено на baseline | Пробел |
|---|---|---|
| Quiltt Dashboard | MX и Finicity Enabled в Sandbox; extended history включена; отдельный FinCopilot Multi-provider Sandbox Connector, только Balances & Transactions | Настройки требуется заново проверить перед внешним запуском; нет фактического bank-link/import proof по каждому upstream |
| Enrichment | FinGoal Enabled; MX Enrichment Disabled | Не включать MX Enrichment для проверки банковской связности; существующий FinGoal учитывать отдельно |
| Connector DTO | `ConnectorConnection.provider` и `ConnectorAccount.provider` в `providers/quiltt.py` принимают только `MOCK` | Проверенное ограниченное расширение и контроль upstream по защищённой конфигурации |
| Provider execution | Есть отдельные SandboxConnector / ProfileRegistry, `sync_runtime.py`, QuilttBankReader и inventory checks | Согласовать доступ нового upstream на полном пути; не предполагать, что смены DTO достаточно |
| Общий ProviderRegistry | В `gateway.py` разрешён локальный `mock/synthetic` | Это не весь Quiltt execution path. Не расширять registry вслепую: использовать существующий защищённый Sandbox reader lifecycle |
| Sync / identity / balances | Есть P1-06–14 канонические контракты, bounded jobs, history, reconciliation и наблюдения балансов | Требуется проверить их работу с фактическими MX/Finicity payload, статусами, страницами и ревизиями |
| Published runtime | Последняя квитанция: `8e9ca1c / p114_0022`, review/synthetic, без provider/worker activation | Наличие исходников и Dashboard-коннектора не означает включённый импорт в приложении |

**Локальный baseline:** `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, ветка `codex/p1-16-financial-taxonomy`. P1-16 completed; P1-17 следующий только при новой continuation. Действующие task states не меняются этим планом. [Planning report](reports/QUILTT_MX_FINICITY_SANDBOX_PLANNING_REPORT.md) фиксирует инспекцию и проверку документации.

## 2. Границы и порядок включения в разработку

Переиспользуется существующий FOLLOWUP-QUILTT-MULTI-01, а не создаётся параллельное предложение или вымышленный P1-27. Этапы A–F ниже — planning work packages, не исполняемые task IDs и не разрешённый batch. Pack owner должен разложить их на ограниченные задания после review фактического baseline; каждый run выполняет одну назначенную задачу.

Приоритет — **высокий для новой upstream-поддержки Phase1**. Технические contracts/reader changes готовятся до использования MX/Finicity в приложении; общий account/history/status UI координируется с P1-20. Доказательства передаются P1-25 и P1-26. Не требуется ждать Phase2 аналитических дашбордов: достаточно существующего shell, разрешённых Accounts/history views и canonical API.

Это не новый безусловный hard dependency для независимых P1-17/18/19 и не автоматическое переоткрытие принятых P1-03–16. Их completion относится к принятому scoped revision. При принятии расширения обновляются его scope и traceability; незавершённость нового upstream не скрывается под старым Mock acceptance.

Полноту MX/Finicity Sandbox Ready можно заявлять только после соответствующих доказательств. Если расширение не включено в принятый phase baseline, closure явно ограничивается принятым scope с видимым follow-up; этот план самостоятельно не расширяет обязательный denominator и не принимает фазу.

### Вне текущего scope

- Production/live banks/customer records, paid products, direct MX/Finicity SDK или direct Plaid.
- MX Enrichment, сравнение качества обогатителей, новые внешние AI/OCR-процессы.
- Смена существующих банковских подключений, автоматический cheapest-provider routing, бесшовный перенос авторизации между агрегаторами.
- Новые VM/ingress/публичные endpoints, активация shared workers/webhook subscriptions или публикация приложения без отдельного разрешённого operational step.
- Обещание фактических 24 месяцев истории или production coverage на основании Sandbox fixture.

## 3. Этап A — контракт upstream и подготовка доказательств

**Owner:** provider/domain + security; согласование границы — maintainer. **Вход:** текущие accepted ADR-016/018/019, receipt и существующие защищённые Sandbox keys/configuration. Никаких новых секретов в отчётах.

1. Зафиксировать source/schema/runtime и фактическую конфигурацию owned SANDBOX. Независимо проверить соответствие API key → Environment; строка `environment=sandbox` сама по себе не доказательство.
2. Проверить enabled providers, required products, Connector eligibility и текущую документацию. Для детерминированного теста каждого upstream выбрать документированный test institution/route; если multi-provider flow не позволяет доказать оба, предложить отдельно разрешённые provider-pinned Sandbox Connectors. Не менять общую конфигурацию в ходе планирования.
3. На принадлежащих тесту Profiles установить фактические GraphQL/API provider values, nullable fields, account kinds/currencies, money/date/status semantics, API version и mutation/cleanup поведение. Собрать минимальные синтетические fixtures, без произвольного сохранения raw payload.
4. Определить protected allowlist конкретного configuration/Connector: сначала `MOCK`, добавление MX/Finicity только по явному разрешению. Не включать автоматически PLAID/AKOYA/неизвестные aliases. Возможные различия `FINICITY`/другого wire value подтверждаются на используемой API surface, а не угадываются по маркетинговому названию Mastercard.
5. Уточнить необходимость scoped ADR/consent/config amendment. Сохранить ADR-018 fresh-empty/exclusive Profile и ADR-019 bounded repair; новая обработка не расширяет старые grants молча. Не менять принятые ADR задним числом.

**Выход:** reuse/gap и rights/field matrix, точные allowlisted capabilities, тестовая матрица по обоим upstream, перечень material decisions. Неизвестный контракт блокирует затронутый внешний шаг, но не независимое offline-проектирование.

## 4. Этап B — ограниченное расширение Quiltt adapter / config / persistence

**Owner:** backend/provider. **Переиспользование:** P1-03/04/05/08, `providers/quiltt.py`, `sandbox_connector.py`, `providers/sync_runtime.py`, `providers/sync_pages.py`, существующие source mappings и vault.

- Разделить parseable provider metadata и разрешение конкретного upstream. Даже известный `MX` не допускается вне подтверждённого Sandbox configuration. Unknown provider/смешанная inventory/несоответствие Connector должны fail closed до выдачи browser capability или записи фактов.
- Сохранить legacy configuration как Mock-only: отсутствие новой разрешённой capability не включает MX/Finicity. Версионировать расширение protected config и проверить старые descriptors/clients; не использовать глобальный permissive default.
- Сохранить различие: транспорт `quiltt`, origin `MX`/`FINICITY`/`MOCK`, environment, configuration, external Profile/Connection/Account refs и канонические UUID. Не переименовывать старые Mock namespaces и не создавать другой financial ledger.
- Проследить ограничения всего execution path: DTO, configured reader/session issuance, snapshot validation, SQL helpers, discovery, namespace writers, lifecycle и sync claims. Общий локальный ProviderRegistry не является поводом регистрировать любой внешний adapter глобально.
- Сохранять whole-inventory proof и source authorization перед каждой страницей/commit. Новый upstream не делает Profile-wide token безопасным для subset/shared scope.
- Если нужен schema change, добавить следующую свободную миграцию от актуального head, с immutable applied history, tenant-consistent FKs/RLS и совместимостью старого Mock клиента. Не резервировать номер из этого документа.

**Выход:** default-off opt-in contracts для MX/Finicity, offline HTTP/DTO/DB negative evidence, отсутствие regression Mock/FinGoal. Одна замена `Literal["MOCK"]` на широкий enum не является выполнением этапа.

## 5. Этап C — browser connect, discovery и lifecycle

**Owner:** frontend/backend, координация P1-05/06/07/20. До второго этапа не выдавать токены нового upstream пользователю приложения.

1. Authenticated BFF → явные tenant/workspace и per-attempt Sandbox consent → fresh owned empty Profile → ограниченная transient session → фактический hosted Quiltt Connector.
2. После SDK callback backend повторно читает expected Profile и проверяет Connection, origin upstream и весь набор Accounts. Callback success не считается импортом или доказательством coverage.
3. Явно подтвердить выбор разрешённых счетов/usage. Legal ownership, account usage и business attribution остаются независимыми. Исключить появление объектов соседнего Profile/tenant и доступ через неподтверждённый source.
4. Связать проверенный source со штатным initial-sync intent; UI раздельно показывает authorization / connection / import / enrichment readiness. При неизвестном исходе POST восстанавливать receipt/state, а не создавать повторные Profiles/connections.
5. Проверить cancel, expiry, logout/scope switch и существующий repair. Repair не выдаётся за смену upstream; замена внешних IDs требует явной continuity evidence, не сходства названия/последних цифр/сумм.

**Выход:** реальный SDK + наш backend, backend-verified source/discovery и ожидаемый запуск импорта отдельно для MX и Finicity. Формы и сообщения не раскрывают vendor payload/tokens/private IDs.

## 6. Этап D — initial/history/incremental sync и локальное чтение

**Owner:** sync/domain + QA. **Переиспользование:** P1-09–16, initial/history executor, protected cursor/runtime registry, webhook inbox, bank readers, P1-19/21/22 contracts по готовности.

- Провести фактический путь нового источника через normalization → канонические immutable source versions → balances/transactions → authorized API. Decimal/minor-unit Money, unknown currency/amount/time, pending/posted/correction/removal и точные allocations сохраняются.
- Первоначальный импорт и backfill имеют отдельные checkpoints и coverage. Ограниченный page/time budget не означает «история полностью загружена»; остановка сохраняет resume state, повтор не дублирует записи. Extended history setting не доказывает наличие полного периода в fixture.
- Для incremental delivery использовать существующий проверяемый webhook/inbox/worker lifecycle. Требуются текущие подпись/replay checks, bounded retries/Retry-After, stale-generation и before-write consent checks; notification не является банковским фактом или доказательством удаления.
- Для первоначального contract run допустим явно назначенный owned executor. Такой run не заменяет полный browser-to-import E2E или проверку webhook delivery. Если нет разрешённого доступного callback receiver, записать prerequisite и запросить scoped operational решение перед его созданием; не открывать ingress автоматически.
- Чтение API/Accounts/history идёт из нашей БД. Отказ Quiltt/агрегатора останавливает обновление и показывает stale/partial, а не подменяет сохранённые данные demo/нулём. Не добавлять browser offline store финансовых данных.
- FinGoal остаётся независимым enrichment: использовать уже полученное `remoteData` один раз, соблюдать selected fields/ADR-020, не перезаписывать подтверждения. Pending/unsupported enrichment не останавливает запись bank facts; MX Enrichment остаётся off.
- Проверить privacy/export/deletion/restore и generation races для новых source refs. Local disconnect, upstream revoke, remote Profile deletion и удаление истории — разные действия с отдельными результатами.

**Выход:** подтверждённые факты и snapshots в реальной PostgreSQL, чтение через существующий API/UI, повторные sync/resume без дублей, traceable provenance и честная coverage по каждому upstream.

## 7. Этап E — реальные owned Sandbox-проверки и изоляция

Использовать только официальные синтетические учреждения, отдельные test Profiles и существующие разрешённые isolated resources. Secret/capability файлы остаются в approved storage. Тесты с fixtures и реальные vendor-hosted проверки фиксируются раздельно.

| Evidence case | Обязательное доказательство | Где проверяется |
|---|---|---|
| QMF-01 | Фактический key/Environment/Connector соответствует owned SANDBOX; PROD, unknown и незапрошенный upstream отклонены | Оба upstream + offline negatives |
| QMF-02 | SDK завершён; backend независимо подтвердил Profile/Connection/Accounts именно нужного origin | MX и Finicity отдельно, реальный hosted flow |
| QMF-03 | Discovery/выбор счетов → source bindings → initial import → canonical API | MX и Finicity отдельно, backend + PostgreSQL |
| QMF-04 | Balance current/available/credit/null и Transaction Money/date/currency/provenance соответствуют разрешённым observations | Оба upstream; сравнение внутри защищённого теста |
| QMF-05 | Pagination/backfill/resume и видимая coverage; нет преждевременного complete и придуманного 24-month результата | Оба upstream; объём/диапазон fixture записан |
| QMF-06 | Повтор callback/job/page/webhook, crash recovery и неизвестный исход мутации не создают дубли | Real DB/broker и доступные реальные Sandbox events |
| QMF-07 | Pending→posted, correction/removal/reversal не ломают identity, классификацию и allocations; отсутствие в странице не удаление | Upstream-supported cases + отдельно помеченные deterministic fixtures |
| QMF-08 | Другой actor/tenant/Profile/subset/source; admin без financial grant; stale callback/response и consent loss отклонены | Non-bypass runtime RLS/API/browser + owned remote A/B profiles |
| QMF-09 | Expiry/cancel/repair/disconnect/revoke корректны; старые факты не исчезают; новый origin не подменяет прежний | По каждому поддержанному live Sandbox действию; fixture-only не live pass |
| QMF-10 | Падение провайдера и enrichment error: разрешённая локальная история читается, freshness ограничивает выводы | Isolated API/UI; без остановки shared сервисов |
| QMF-11 | Подтверждённая категория защищена ADR-020; FinGoal не создаёт повторный bank import и не требует MX Enrichment | Общий pipeline + фактическое доступное enrichment отдельно |
| QMF-12 | Same-account overlap нового origin не суммирует дубли; continuity не выводится из amount/date/name | Real DB identity/reconciliation; remote evidence если fixture поддерживает |
| QMF-13 | Браузер: вход → connect → выбор счетов → импорт → отображение status/history/баланса из нашего API → повторный вход | Реальный SDK и backend, MX/Finicity отдельно |
| QMF-14 | Webhook signature/replay → inbox → worker → повторная сверка sources; queued work от revoked scope не публикует результат | Real broker/DB + actual Sandbox notification при разрешённом receiver |
| QMF-15 | Изолированные source/config keys, data minimization, отсутствие секретов/payload в logs/traces/screenshots/reports | Source review и действующий scanner; sanitized evidence |
| QMF-16 | Mock path, старый клиент, миграция с непустой БД, RLS и protected restore сохраняют UUID/Money/history | Реальная PostgreSQL и существующие regressions |
| QMF-17 | Multi-provider fallback внутри нового connect attempt: actual attempted/successful origin; не автоматический перенос готового подключения | Отдельный fallback proof, если synthetic institution даёт допустимый сценарий |
| QMF-18 | Owned cleanup: sessions revoked/expired, созданные тестовые Profiles/Connections обработаны по журналу; unknown cleanup явно открыт | По каждому реальному тестовому запуску; чужие записи не трогать |

Негативные редкие provider events можно покрывать собственными deterministic fixtures, но это не доказывает их фактическую доставку агрегатором. В receipt отмечается точный уровень каждого случая; недоступные обязательные реальные сценарии остаются not_run/blocked, а не pass.

Fallback QMF-17 — отдельная характеристика: базовый MX link/import не доказывает её и успешный MX не доказывает Finicity. Если безопасно воспроизвести fallback в owned Sandbox нельзя, передать limitation и запрос к Quiltt; не ломать shared Connector, не выдавать fixture за hosted proof. Core readiness и fallback readiness записываются раздельно.

## 8. Этап F — интеграция, критерии готовности и передача

**Owner:** integration/UI + P1-25; phase acceptance — независимый reviewer P1-26. Выполнять relevant checks из актуальных README/Makefile: `make verify`, `make test-integration`, `make test-security`, `make test-browser` либо реальные platform-specific equivalents из существующих harnesses. Перед run установить точные команды, ресурсы и baseline; этот план не утверждает, что команды уже запускались или прошли.

### Per-upstream receipt

| Upstream | Configuration | Adapter/source authorization | Hosted connect | Canonical import + API/UI | Incremental/lifecycle | Cleanup | Published runtime |
|---|---|---|---|---|---|---|---|
| MX | Receipt 2026-12-07; recheck required | Planned | Not verified | Not verified | Not verified | Нет нового run | Не активирован по последней квитанции |
| Finicity | Receipt 2026-12-07; recheck required | Planned | Not verified | Not verified | Not verified | Нет нового run | Не активирован по последней квитанции |

При выполнении заполнить source SHA, applied schema, flags/config version без секретов, даты, команды/exit codes, upstream/fixture scope, числа объектов/страниц, фактический coverage range и protected evidence reference. Сырые remote IDs, ключи и payload не публиковать. UI success, наличие локальных строк и вывод contract test — три разных доказательства.

- [ ] Для **обоих** upstream выполнен реальный browser→backend→PostgreSQL→API/UI путь QMF-01–05/13 с корректной точной арифметикой и provenance.
- [ ] Обязательные security/financial/recovery cases выполнены; ограничения реальных provider events отделены от fixture evidence и явно рассмотрены до соответствующей readiness claim.
- [ ] Sync, lifecycle, privacy и cleanup подтверждены по затронутому scope; не осталось скрытого unknown token/write outcome.
- [ ] Ни один runtime source не может выйти за allowlisted owned SANDBOX; Mock regression и старый client сохранены.
- [ ] Для provider outage доступна разрешённая сохранённая история с честной freshness; enrichment не подменяет bank facts.
- [ ] Fallback отмечен отдельным результатом, не подразумевается из двух успешных одиночных тестов.
- [ ] Обновлены contract/runbook/readiness matrix, source-bound reports и handoff P1-20/25/26; прежние acceptance reports сохранены.
- [ ] Возможная публикация/активация оформлена отдельным разрешённым operational шагом с текущим recovery proof. Локальное completion не означает deployment или Production Ready.

## 9. Связь с существующими задачами и документацией

| Контракт / задача | Переиспользование / новая проверка |
|---|---|
| P1-03/04/05/06/07/08 | Typed Quiltt transport, session/Profile boundaries, connect/repair/discovery, scoped storage |
| P1-09/10/11/12/13/14 | Normalization, inbox/worker, initial/history/incremental, identity и balance observations |
| P1-15/16/17 | Embedded FinGoal, protected taxonomy, exact attribution; отдельного обогатителя не добавлять |
| P1-18/19/21/22 | Event delivery, readiness, privacy и usage/cost control — по фактической готовности интерфейсов |
| P1-20 | Общий Accounts/history/connect/status UI; полная Phase2 аналитика не prerequisite этого E2E |
| P1-25/26 | Интеграционная matrix и честная per-provider phase handoff; не новый безусловный hard edge без принятия scope |
| PLAN-P1-HISTORY-001 | Reuse HIST-01/02/03/06/07: range/budget/local reads/privacy/cost; не дублировать sync engine и не считать history flag доказательством coverage |

Обновить по реализации [Quiltt contract](../../providers/QUILTT_INTEGRATION.md), [Sandbox matrix](../../providers/QUILTT_SANDBOX_MATRIX.md), [Connector runbook](../../operations/CONNECTOR_RUNBOOK.md), relevant API/consent/provider-storage docs и их actual tests. Полная mapping исходных F1 obligations остаётся в [TRACEABILITY](TRACEABILITY.md); QMF cases дополняют, а не заменяют F1-001–040.

## 10. Риски, решения и handoff

| Риск / вопрос | Действие / owner / момент |
|---|---|
| Нет способа гарантированно получить оба upstream в одном Connector | Provider owner определяет official test institutions или scoped single-provider test configs до actual run |
| Новые metadata/status/nullable поля не совпали с Mock | Сохранить unknown, добавить минимальные fixture/contracts; provider/domain до writer changes |
| Profile-wide token и дополнительные счета | Сохранить exclusive inventory proof; security до browser enablement |
| Материальное расширение Mock-only config/consent/storage scope | Maintainer принимает конкретный amendment до затронутой реализации; существующие ADR не переписывать |
| Нет разрешённого receiver/worker environment | Использовать существующее isolated окружение; infrastructure/operations decision до нового exposure/activation |
| Sandbox не генерирует pending/correction/fallback/24-month историю | Документировать границу evidence, использовать fixtures только как fixtures; QA/provider перед readiness claim |
| Premium history, enrichment или refresh оказались billable | Остановить затронутый внешний шаг до проверки прав/стоимости; не менять платный план из теста |
| Provider origin меняется при relink | Новые scoped refs и P1-13 evidence, history не копировать/не сливать эвристически |

**Следующее действие:** provider/pack owner читает этот план, текущие отчёты и конфигурационные receipts и формирует одно bounded assignment для этапа A с точными ограничениями. Самостоятельные offline-части следующих этапов могут выбираться по advisory policy после проверки интерфейсов. Полный task pack/порядок уточняется при актуальном review; подготовка плана не является разрешением начать все этапы, выдать токены или активировать runtime. Независимые текущие задачи продолжают действовать по maintainer advisory dependency policy.

## Официальные источники

Проверены 2026-12-08; перед реализацией сверить с pinned API и фактическими owned contracts:

- [Quiltt MX](https://www.quiltt.dev/integrations/connectivity/mx): Sandbox test institutions, production licensing отдельно, extended-history capability/потенциальная доплата.
- [Quiltt Finicity](https://www.quiltt.dev/integrations/connectivity/finicity): synthetic test institution и extended history.
- [Provider Fallback](https://www.quiltt.dev/connector/provider-fallback): fallback внутри connect attempt; automatic/prompted paths зависят от момента ошибки и eligibility.
- [Provider routing](https://support.quiltt.io/articles/6379768564-how-quiltt-routes-connections-across-data-providers): repair сохраняет origin, новый connect запускает routing заново.
- [Production guide](https://www.quiltt.dev/guides/go-to-production): production setup и rights не следуют из Sandbox enablement.
- [Billing](https://www.quiltt.dev/get-started/billing): актуальные units/условия подтверждаются Order Form, а не наличием checkbox.
