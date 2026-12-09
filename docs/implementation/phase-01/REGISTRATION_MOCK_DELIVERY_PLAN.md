# PLAN-TENANT-REG-001 / MOCK — разработка регистрации без email и SMS провайдеров

**Дата / версия:** 2026-12-08 / 0.1.  
**Статус:** proposed implementation extension по прямому запросу maintainer; mock adapters и inbox пока не реализованы.  
**Родитель:** [tenant registration plan](TENANT_REGISTRATION_PLAN.md); отдельный executable task ID не создаётся.  
**Цель:** полностью разрабатывать и проверять signup/verify/login/reset/invite/join UX без внешнего email сервера и SMS provider, сохраняя настоящий verification/enrollment/security path. [Отчёт](reports/TENANT_ADMIN_MOCK_PLANNING_REPORT.md).

## 1. Уровни разработки и граница evidence

| Уровень | Identity / delivery | Что доказывает |
|---|---|---|
| L0 unit/contract | In-memory delivery fake и controllable test clock, isolated DTO/verification fixtures | State machine, validation, retry/expiry/races; не hosted integration |
| L1 local/CI E2E | Реальный owned test Keycloak/BFF/PostgreSQL/Redis + mock email/SMS capture | Browser signup → verification → explicit tenant enrollment → own workspace/destination; реальная внутренняя интеграция без реальной доставки |
| L2 provider integration | Approved email sender/SMS provider и actual owned recipient; реальные Google/Apple/Facebook test apps | Доставка/hosted provider behavior в разрешённом test scope; отдельные receipts |
| L3 controlled release | Independently verified operational/security/privacy и production config | Release readiness только в принятом scope, не следствие L0/L1 |

**Работа начинается с L0/L1**, отсутствующие SMTP/SMS credentials не блокируют этот scope. Не называть capture «письмо доставлено» или synthetic verification подтверждением реального владельца контакта. Приложение и отчёты различают `mock`, approved test provider и live delivery. Полная реальная поддержка пяти методов остаётся отдельным критерием родительского плана.

## 2. Архитектура заглушек

- Выделить типизированный delivery port на **identity boundary**, с назначениями email verification/password recovery/invitation/contact change и phone challenge. Контракт ограничивает recipient/template/attempt/tenant/test-run refs, delivery result, retry/idempotency и mode; не передаёт financial payload. Это proposal интерфейса, не новый существующий API.
- Email mock и SMS mock принимают те же валидируемые запросы, что будущие real adapters, и записывают их в изолированный **test inbox/outbox**. Никаких сетевых отправок, внешнего SMTP/API, billable номера, email/SMS account или production credentials не требуется.
- Не заводить второй financial-app password/OTP engine ради mock. Email verification и reset завершаются штатным Keycloak action flow. В этапе A родительского плана выбрать совместимую точку capture: поддерживаемый identity-side sender adapter; если Keycloak требует SMTP, допустим отдельный owned local SMTP-protocol sink/bridge, который только захватывает сообщения и ничего не доставляет. Это test component, не внешний mail server; новый сервис/ресурс отдельно оценивается по infrastructure protocol, planning его не создаёт.
- Phone challenge использует тот же approved verifier/state machine, purpose, TTL, failure budgets и consume path при mock/real adapter. Mock меняет **доставку**, не выставляет произвольно `verified=true` и не принимает любой код. Пока phone verifier/extension не выбран, допустим L0 fake для UI, но L1 phone E2E не считается выполненным.
- Для L1 сохранить real issuer/signature/PKCE/state/nonce/callback/HttpOnly-session/RLS. Явные synthetic fixture users принадлежат изолированному test issuer/environment; production не доверяет test issuer/claims. Не добавлять общий dev login bypass, headers с user ID или unrestricted token minting в публичное приложение.
- L0 social provider stubs могут давать cancel/missing email/error/duplicate subject сценарии. При необходимости отдельный isolated test issuer покрывает broker contracts. Они не заменяют Google/Apple/Facebook hosted proof, не отображаются как работающие реальные провайдеры и не принимаются release trust config.

## 3. Тестовый inbox и ручная разработка

1. Запустить разрешённый synthetic-only local/CI профиль с явным `mock` delivery mode, test tenant A/B и принадлежащими run aliases. Конкретное имя config key определяется при реализации; не добавлять несовместимую `.env` схему из документа.
2. Открыть брендированную registration page, ввести synthetic email или fixture phone, отправить форму обычным способом.
3. В отдельном dev-only inbox получить сообщение **только своего test run/actor/tenant/recipient scope**. Открыть verification/reset/invite link или прочитать SMS-код; затем завершить обычный UI flow.
4. Проверить явное присоединение, получение собственной роли/workspace, destination и повторный login. Статусы «mock captured», «verified in test environment» и «membership active» различаются.
5. Выбрать simulate failure/delay/drop/duplicate для следующей доставки и повторить отрицательные сценарии. В браузере изменения существующих tenant policies осуществляются через разрешённый fixture/будущую админ-панель, не forged API grant.
6. Завершить run, удалить только его test inbox/fixture artifacts по journal. Не сбрасывать shared DB, не удалять соседние runs/реальные identity или чужие tenant.

Inbox — test harness, **не** вкладка production tenant-admin console. Обычный пользователь/tenant-admin не получает доступ к чужим кодам и письмам. Доступ через scoped harness capability/operator-authenticated local tool в approved isolated environment; loopback alone недостаточен при наличии других пользователей/containers. Не публиковать inbox в review ingress, preview deployment или production.

Содержимое challenge/link — секрет даже в тесте. В ephemeral inbox допускается только краткоживущее synthetic содержимое с bounded TTL/size; не логировать OTP/token/body, не писать в обычные application tables, telemetry, CI artifacts или screenshots. Сохранять opaque receipt/status для evidence; на диске нужен approved protected ephemeral storage и очистка. Production code не содержит route «получить последний код по email».

## 4. Конфигурация и поведение

| Ситуация | Требуемое поведение |
|---|---|
| Local/CI mock профиль | Явный opt-in, synthetic dataset/issuer, visible dev badge, outbound delivery denied |
| Real/test provider выбран, credentials отсутствуют | Unavailable/config error; без автоматического fallback в mock |
| Production/public release + mock adapter/inbox/test issuer | Startup/release validation rejects; не достаточно скрыть кнопку |
| Tenant пытается переключить mode | Denied: protected environment configuration, а не tenant branding/feature setting |
| Неверный/просроченный/replayed OTP/link | Те же deny/failure counters/TTL, что real mode; fixed universal code запрещён |
| Unknown delivery outcome/retry | Same attempt/idempotency semantics; не mint новый membership или бесконечные messages |
| Изменение clock/fixtures | Только isolated harness; browser/обычный API не меняет время или сценарий |
| Real identity/получатель/financial data в mock профиле | Refuse run/отправку, не сохранять payload как удобную debug fixture |

Runtime codes random и bounded; deterministic values допустимы лишь в isolated unit fixture, не как общий runtime `000000`/backdoor. Mock sender не обнуляет resend cooldown, global failure budget, per-contact/tenant/IP rate limits или test scope. Для автоматизации clock control изолирован от обычного приложения; не ожидать минуты wall-clock без необходимости.

Контактные aliases и test phone должны быть явно безопасны для **no-network capture**. Не предполагать, что любой выдуманный номер свободен. При переводе run в L2 allowlist/owned-recipient proof проверяется заново: прежний fake номер/адрес автоматически не становится разрешённым получателем.

## 5. Сценарии разработки и автоматизации

| Case | Сценарий / ожидаемый результат |
|---|---|
| MR-01 | Email signup → capture verify link → штатная verification → explicit join → own empty dashboard |
| MR-02 | Phone signup/login → capture SMS → правильный код → stable identity и правильный tenant |
| MR-03 | До verification enrollment запрещён; ввод адреса/номера и наличие capture receipt не подтверждают контакт |
| MR-04 | Wrong/expired/reused OTP/link и altered purpose/browser/tenant отклонены |
| MR-05 | Resend инвалидирует старый challenge где предусмотрено контрактом; counters/cooldown не сброшены |
| MR-06 | Delivery delay/drop/failure/rate limit/unknown outcome: понятные UX/retry без fail-open или real send |
| MR-07 | Password reset + email/phone change + независимый recovery/step-up policy проходят тем же verifier |
| MR-08 | Invite/approval/closed/open и wrong recipient; prefetch GET не принимает приглашение |
| MR-09 | Tenant A/B, actor/run A/B: inbox, capture lookup, API и memberships изолированы |
| MR-10 | Concurrent callback/verify/join/retry/crash не создают duplicate users/membership/workspace |
| MR-11 | Rate-limit guessing/SMS pumping simulated; один новый challenge не сбрасывает budgets |
| MR-12 | Synthetic exact Money/financial negative cases после enrollment сохраняют RLS, source consent и admin denial |
| MR-13 | Social stubs: cancel, missing email, same-email/different-subject, forbidden auto-link; claims не дают membership |
| MR-14 | No-network test доказывает отсутствие внешней отправки, DNS/SMTP/API вызова и billing dependency |
| MR-15 | Bad mixed mock/live config, missing real secrets, test issuer или inbox в release configuration отклонены |
| MR-16 | QA code/token capture не попадает в logs/artifacts/screenshots; protected TTL/cleanup не затрагивает соседний run |
| MR-17 | Один и тот же adapter contract suite для mock и real; реальные transport/delivery semantics проверяются отдельно |
| MR-18 | Переключение на разрешённый real adapter сохраняет UUID/enrollment/verification rules, unknown/denied outcomes и source-bound readiness |

L1 acceptance: обычный browser + real owned Keycloak/BFF/DB проходят MR применимого scope, а actual delivery явно отмечена **не проверенной**. L0-only сценарий сохраняет свой label. MR-14 проверяет внешние send boundaries отдельно от необходимых внутренних Keycloak/DB/Redis вызовов: запрет egress не ломает эти реальные внутренние services.

## 6. Последовательность, переход к providers и handoff

| Срез | Deliverable / owner |
|---|---|
| M0 | Найти approved capture points, определить mode/trust guards и typed contract; identity/security |
| M1 | Mock ports + isolated inbox, сценарии/clock/fixtures/cleanup; identity + QA |
| M2 | Email/phone/enrollment browser E2E с настоящими внутренними сервисами и false-positive guards; QA/frontend/backend |
| M3 | Real email/SMS adapter, actual owned delivery/recovery/provider failure tests по той же matrix; provider/operations |
| M4 | Google/Apple/Facebook реальные flows отдельно; release config excludes mocks; security/integration |

M0/M1 предшествуют внешнему provider setup; M2 не требует M3. Social UI/offline contracts могут готовиться независимо от hosted apps. Отсутствие SMS provider/SMTP server не блокирует offline work. Реальный SMS delivery и production readiness по-прежнему не доказаны M0–M2.

Это часть предлагаемого Phase1 registration extension, рядом с [admin console plan](TENANT_ADMIN_PLAN.md), P1-20/21/25/26. Создание cloud services, paid usage, новых VM/ingress/SMTP infra и shared realm changes требует своего scoped operational шага; план не делает их автоматически. Не менять accepted tasks/manifest/denominator.

Handoff: добавить actual config/run instructions в identity runbook/README, точные commands/exit codes/source/schema/fixture versions, mock versus real evidence и redact/cleanup receipts. Согласовать data-retention/threat delta. Следующий bounded assignment M0 можно выбрать без внешних credentials после review конкретного scope; простое отсутствие provider не является blocker всей registration разработки.
