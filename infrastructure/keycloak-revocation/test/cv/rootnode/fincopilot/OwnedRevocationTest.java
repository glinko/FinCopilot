package cv.rootnode.fincopilot;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.keycloak.Config;
import org.keycloak.events.Details;
import org.keycloak.events.Event;
import org.keycloak.events.EventType;
import org.keycloak.events.admin.AdminEvent;
import org.keycloak.events.admin.OperationType;
import org.keycloak.events.admin.ResourceType;
import org.keycloak.models.KeycloakContext;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakTransaction;
import org.keycloak.models.KeycloakTransactionManager;
import org.keycloak.models.RealmModel;
import org.keycloak.models.UserModel;
import org.keycloak.models.UserProvider;
import org.keycloak.models.UserSessionModel;
import org.keycloak.models.UserSessionProvider;
import org.keycloak.sessions.AuthenticationSessionProvider;
import org.keycloak.sessions.AuthenticationSessionModel;
import org.keycloak.services.managers.AuthenticationManager;

/** Dependency-free contract checks against the actual pinned issuer interfaces.
 * Runs during the compiler stage; does not start an issuer or claim native race proof.
 */
public final class OwnedRevocationTest {
    private static final String NONCE = "1234567890abcdef1234567890abcdef";
    private static final String REALM = "fc-" + NONCE;
    private static int assertions;

    private static void check(boolean value) {
        assertions++;
        if (!value) throw new AssertionError("Owned revocation contract failed");
    }

    private static <T> T proxy(Class<T> type, InvocationHandler handler) {
        return type.cast(Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] {type}, handler));
    }

    private static final class Transaction implements KeycloakTransactionManager {
        boolean active = true;
        boolean rollback;
        boolean rejectEnlist;
        boolean completed;
        Runnable nativePrepare = () -> {};
        final List<KeycloakTransaction> prepared = new ArrayList<>();
        @Override public void begin() { active = true; }
        @Override public void commit() {
            completed = true;
            nativePrepare.run();
            for (var item : prepared) item.commit();
        }
        @Override public void rollback() { rollback = true; }
        @Override public void setRollbackOnly() { rollback = true; }
        @Override public boolean getRollbackOnly() { return rollback; }
        @Override public boolean isActive() { return active; }
        @Override public JTAPolicy getJTAPolicy() { return JTAPolicy.REQUIRES_NEW; }
        @Override public void setJTAPolicy(JTAPolicy policy) {}
        @Override public void enlist(KeycloakTransaction value) { throw new AssertionError("Wrong phase"); }
        @Override public void enlistAfterCompletion(KeycloakTransaction value) {
            throw new AssertionError("Revocation cannot be an after-completion notification");
        }
        @Override public void enlistPrepare(KeycloakTransaction value) {
            if (completed || rejectEnlist) throw new IllegalStateException("private-marker");
            value.begin();
            prepared.add(value);
        }
    }

    private static final class Fixture {
        String realmId = REALM;
        String realmName = "fincopilot-dev";
        String instance = NONCE;
        String subject = "owned-subject";
        String offlineTarget;
        String fault;
        String fail = "";
        int rootsRemoved;
        int flushedRemovals;
        boolean sessionsInitialized;
        boolean authenticationInitialized;
        UserSessionModel current;
        AuthenticationSessionModel currentAuthentication;
        final Map<String, String> authNotes = new HashMap<>();
        final List<String> removedIds = new ArrayList<>();
        final Transaction transaction = new Transaction();
        final List<UserSessionModel> online = new ArrayList<>();
        final List<UserSessionModel> offline = new ArrayList<>();
        final List<UserSessionModel> pendingOnline = new ArrayList<>();
        final List<UserSessionModel> pendingOffline = new ArrayList<>();
        final RealmModel realm = proxy(RealmModel.class, (p, m, a) -> switch (m.getName()) {
            case "getId" -> realmId;
            case "getName" -> realmName;
            case "getAttribute" -> "fincopilot.capture.instance".equals(a[0]) ? instance
                    : "fincopilot.capture.offlineSubject".equals(a[0]) ? offlineTarget
                    : OwnedRevocationFactory.FAULT_ATTRIBUTE.equals(a[0]) ? fault : null;
            default -> throw new AssertionError("Unexpected realm operation");
        });
        final UserModel user = proxy(UserModel.class, (p, m, a) -> {
            if (m.getName().equals("getId")) return subject;
            throw new AssertionError("No contact/credential access");
        });
        final KeycloakContext context = proxy(KeycloakContext.class, (p, m, a) -> switch (m.getName()) {
            case "getRealm" -> realm;
            case "getUserSession" -> current;
            case "getAuthenticationSession" -> currentAuthentication;
            default -> throw new AssertionError("Unexpected context operation");
        });
        final UserProvider users = proxy(UserProvider.class, (p, m, a) -> {
            if (m.getName().equals("getUserById")) {
                if (fail.equals("lookup")) throw new IllegalStateException("private-marker");
                check(a[0] == realm && "owned-subject".equals(a[1]));
                return user;
            }
            throw new AssertionError("Unexpected user operation");
        });
        final UserSessionProvider sessions = proxy(UserSessionProvider.class, (p, m, a) -> {
            if (fail.equals(m.getName())) throw new AssertionError("private-marker");
            return switch (m.getName()) {
                case "getUserSession" -> {
                    check(a[0] == realm && "current".equals(a[1]));
                    yield current;
                }
                case "createOfflineUserSession" -> {
                    check(a[0] == current && offline.isEmpty());
                    UserSessionModel created = userSession(current.getId(), true);
                    offline.add(created);
                    yield created;
                }
                case "getUserSessionsStream" -> new ArrayList<>(online).stream();
                case "getOfflineUserSessionsStream" -> new ArrayList<>(offline).stream();
                case "removeUserSession" -> {
                    check(a[0] == realm);
                    removedIds.add(((UserSessionModel) a[1]).getId());
                    pendingOnline.add((UserSessionModel) a[1]); yield null;
                }
                case "removeOfflineUserSession" -> {
                    check(a[0] == realm);
                    removedIds.add(((UserSessionModel) a[1]).getId());
                    pendingOffline.add((UserSessionModel) a[1]); yield null;
                }
                default -> throw new AssertionError("Unexpected session operation");
            };
        });
        final AuthenticationSessionProvider authentication = proxy(AuthenticationSessionProvider.class,
                (p, m, a) -> {
                    if (m.getName().equals("removeRootAuthenticationSessionsByAuthenticatedUser")) {
                        if (fail.equals("roots")) throw new IllegalStateException("private-marker");
                        check(a[0] == realm && a[1] == user && a[2] == null);
                        rootsRemoved++;
                        return null;
                    }
                    throw new AssertionError("Unexpected authentication operation");
                });
        final KeycloakSession session = proxy(KeycloakSession.class, (p, m, a) -> switch (m.getName()) {
            case "getContext" -> context;
            case "getTransactionManager" -> transaction;
            case "users" -> users;
            case "sessions" -> {
                if (transaction.completed && !sessionsInitialized) throw new IllegalStateException("Late session provider");
                sessionsInitialized = true; yield sessions;
            }
            case "authenticationSessions" -> {
                if (transaction.completed && !authenticationInitialized) throw new IllegalStateException("Late auth provider");
                authenticationInitialized = true; yield authentication;
            }
            default -> throw new AssertionError("Unexpected issuer operation");
        });
        final OwnedRevocationListener listener = new OwnedRevocationListener(session, REALM, NONCE,
                new OwnedRevocationFactory.FaultCounters());

        Fixture() {
            online.add(userSession("current"));
            online.add(userSession("other-browser"));
            offline.add(userSession("offline"));
            current = online.get(0);
            currentAuthentication = authSession(realm, user);
            // Model the native prepare registered before the listener callback.
            // It drains queued changes once, never flushing later-added tasks.
            transaction.nativePrepare = () -> {
                check(sessionsInitialized && authenticationInitialized);
                flushedRemovals = pendingOnline.size() + pendingOffline.size();
                online.removeAll(pendingOnline);
                offline.removeAll(pendingOffline);
                pendingOnline.clear(); pendingOffline.clear();
            };
        }
        AuthenticationSessionModel authSession(RealmModel ownerRealm, UserModel owner) {
            return proxy(AuthenticationSessionModel.class, (p, m, a) -> switch (m.getName()) {
                case "getRealm" -> ownerRealm;
                case "getAuthenticatedUser" -> owner;
                case "setAuthNote" -> {
                    if (fail.equals("authNote")) throw new IllegalStateException("private-marker");
                    check(!transaction.completed && AuthenticationManager.END_AFTER_REQUIRED_ACTIONS.equals(a[0]) && "true".equals(a[1]));
                    authNotes.put((String) a[0], (String) a[1]); yield null;
                }
                default -> throw new AssertionError("Unexpected auth-session operation");
            });
        }
        UserSessionModel userSession(String id) {
            return userSession(id, "offline".equals(id));
        }
        UserSessionModel userSession(String id, boolean isOffline) {
            return proxy(UserSessionModel.class, (p, m, a) -> switch (m.getName()) {
                case "getUser" -> user;
                case "getRealm" -> realm;
                case "getId" -> id;
                case "isOffline" -> isOffline;
                case "equals" -> p == a[0];
                case "hashCode" -> System.identityHashCode(p);
                default -> throw new AssertionError("Unexpected session field");
            });
        }
        Event event(EventType type) {
            Event value = new Event();
            value.setType(type);
            value.setRealmId(realmId);
            value.setUserId("owned-subject");
            value.setDetails(Map.of("credential_type", "password"));
            return value;
        }
        AdminEvent admin(OperationType operation, String path) {
            AdminEvent value = new AdminEvent() {
                @Override public String getRepresentation() { throw new AssertionError("No PII access"); }
            };
            value.setRealmId(realmId);
            value.setResourceType(ResourceType.USER);
            value.setOperationType(operation);
            value.setResourcePath(path);
            return value;
        }
        void rejected(Runnable action) {
            try { action.run(); throw new AssertionError("Expected denial"); }
            catch (IllegalStateException error) {
                check("Owned credential revocation unavailable".equals(error.getMessage()));
                check(error.getCause() == null && error.getSuppressed().length == 0);
                check(transaction.rollback);
            }
        }
        void removed() { check(online.isEmpty() && offline.isEmpty() && rootsRemoved == 1); }
    }

    private static void nativeEvents() {
        for (EventType type : new EventType[] {
                EventType.UPDATE_CREDENTIAL, EventType.UPDATE_PASSWORD, EventType.UPDATE_EMAIL}) {
            Fixture f = new Fixture();
            f.listener.onEvent(f.event(type));
            check(f.transaction.prepared.size() == 1 && f.online.size() == 2 && f.rootsRemoved == 0);
            check(f.pendingOnline.size() == 2 && f.pendingOffline.size() == 1);
            check("true".equals(f.authNotes.get(AuthenticationManager.END_AFTER_REQUIRED_ACTIONS)));
            f.transaction.commit();
            f.removed();
            check(f.flushedRemovals == 3 && f.pendingOnline.isEmpty() && f.pendingOffline.isEmpty());
        }
        Fixture f = new Fixture();
        f.listener.onEvent(f.event(EventType.UPDATE_CREDENTIAL));
        f.listener.onEvent(f.event(EventType.UPDATE_PASSWORD));
        check(f.transaction.prepared.size() == 1);
        f.transaction.commit();
        f.removed();
        Fixture staged = new Fixture();
        staged.current = staged.userSession("staged-current");
        staged.listener.onEvent(staged.event(EventType.UPDATE_PASSWORD));
        staged.transaction.commit();
        staged.removed();
        check(staged.removedIds.contains("staged-current") && staged.removedIds.size() == 4);
        check(staged.flushedRemovals == 4);
        Fixture stagedOffline = new Fixture();
        stagedOffline.current = stagedOffline.userSession("staged-offline", true);
        stagedOffline.listener.onEvent(stagedOffline.event(EventType.UPDATE_EMAIL));
        stagedOffline.transaction.commit(); stagedOffline.removed();
        check(stagedOffline.flushedRemovals == 4 && stagedOffline.removedIds.contains("staged-offline"));
        Fixture noAuthentication = new Fixture();
        noAuthentication.currentAuthentication = null;
        noAuthentication.listener.onEvent(noAuthentication.event(EventType.UPDATE_PASSWORD));
        noAuthentication.transaction.commit(); noAuthentication.removed();
        check(noAuthentication.authNotes.isEmpty());
        f = new Fixture();
        Event nonPassword = f.event(EventType.UPDATE_CREDENTIAL);
        nonPassword.setDetails(Map.of("credential_type", "otp"));
        f.listener.onEvent(nonPassword);
        f.listener.onEvent(f.event(EventType.SEND_VERIFY_EMAIL));
        Event failure = f.event(EventType.UPDATE_PASSWORD);
        failure.setError("private-marker");
        f.listener.onEvent(failure);
        check(f.transaction.prepared.isEmpty() && !f.transaction.rollback);
        check(f.removedIds.isEmpty() && f.authNotes.isEmpty());
    }

    private static void matchingAuthenticationAndLatePolicy() {
        Fixture foreignAuth = new Fixture();
        RealmModel otherRealm = proxy(RealmModel.class, (p, m, a) -> "foreign-realm");
        foreignAuth.currentAuthentication = foreignAuth.authSession(otherRealm, foreignAuth.user);
        foreignAuth.rejected(() -> foreignAuth.listener.onEvent(foreignAuth.event(EventType.UPDATE_PASSWORD)));
        check(foreignAuth.removedIds.isEmpty() && foreignAuth.authNotes.isEmpty());
        Fixture anotherUser = new Fixture();
        UserModel otherUser = proxy(UserModel.class, (p, m, a) -> "other-subject");
        anotherUser.currentAuthentication = anotherUser.authSession(anotherUser.realm, otherUser);
        anotherUser.listener.onEvent(anotherUser.event(EventType.UPDATE_PASSWORD));
        anotherUser.transaction.commit(); anotherUser.removed();
        check(anotherUser.authNotes.isEmpty());
        for (String phase : List.of(NONCE + ":before_remove", NONCE + ":after_remove", "malformed")) {
            Fixture changed = new Fixture();
            OwnedRevocationFactory factory = factory();
            factory.create(changed.session).onEvent(changed.event(EventType.UPDATE_PASSWORD));
            check(changed.pendingOnline.size() == 2 && changed.pendingOffline.size() == 1);
            changed.fault = phase;
            changed.rejected(changed.transaction::commit);
            check(changed.rootsRemoved == 0);
            check("0".equals(factory.getOperationalInfo().get("before_remove_faults")));
            check("0".equals(factory.getOperationalInfo().get("after_remove_faults")));
        }
    }

    private static void realmAndTransactionFences() {
        Fixture foreign = new Fixture();
        foreign.realmId = "other-realm";
        foreign.realmName = "master";
        foreign.listener.onEvent(foreign.event(EventType.UPDATE_EMAIL));
        check(foreign.transaction.prepared.isEmpty() && !foreign.transaction.rollback);
        Fixture wrongRealm = new Fixture();
        wrongRealm.realmId = "wrong-owned-realm";
        wrongRealm.rejected(() -> wrongRealm.listener.onEvent(wrongRealm.event(EventType.UPDATE_EMAIL)));
        Fixture wrongNonce = new Fixture();
        wrongNonce.instance = "00000000000000000000000000000000";
        wrongNonce.rejected(() -> wrongNonce.listener.onEvent(wrongNonce.event(EventType.UPDATE_EMAIL)));
        Fixture inactive = new Fixture();
        inactive.transaction.active = false;
        inactive.rejected(() -> inactive.listener.onEvent(inactive.event(EventType.UPDATE_PASSWORD)));
        Fixture malformed = new Fixture();
        Event event = malformed.event(EventType.UPDATE_PASSWORD);
        event.setUserId("../other-subject");
        malformed.rejected(() -> malformed.listener.onEvent(event));
        Fixture crossed = new Fixture();
        Event crossedEvent = crossed.event(EventType.UPDATE_EMAIL);
        crossedEvent.setRealmId("foreign");
        crossed.rejected(() -> crossed.listener.onEvent(crossedEvent));
    }

    private static void boundedFailures() {
        for (String stage : List.of("lookup", "getUserSessionsStream", "getOfflineUserSessionsStream",
                "removeUserSession", "removeOfflineUserSession", "roots", "enlist", "authNote")) {
            Fixture f = new Fixture();
            f.fail = stage;
            f.transaction.rejectEnlist = stage.equals("enlist");
            f.rejected(() -> {
                f.listener.onEvent(f.event(EventType.UPDATE_PASSWORD));
                f.transaction.commit();
            });
        }
        Fixture f = new Fixture();
        while (f.offline.size() < 65) f.offline.add(f.userSession("bounded"));
        f.rejected(() -> f.listener.onEvent(f.event(EventType.UPDATE_EMAIL)));
        check(f.online.size() == 2 && f.offline.size() == 65 && f.rootsRemoved == 0);
        check(f.removedIds.isEmpty() && f.authNotes.isEmpty());
        Fixture changed = new Fixture();
        changed.listener.onEvent(changed.event(EventType.UPDATE_EMAIL));
        changed.instance = "changed";
        changed.rejected(changed.transaction::commit);
        check(changed.rootsRemoved == 0 && changed.transaction.rollback);
        Fixture crossed = new Fixture();
        UserModel foreign = proxy(UserModel.class, (p, m, a) -> "foreign-subject");
        crossed.offline.add(proxy(UserSessionModel.class, (p, m, a) -> switch (m.getName()) {
            case "getUser" -> foreign;
            case "getRealm" -> crossed.realm;
            default -> throw new AssertionError("Unexpected field");
        }));
        crossed.rejected(() -> crossed.listener.onEvent(crossed.event(EventType.UPDATE_EMAIL)));
        check(crossed.online.size() == 2 && crossed.rootsRemoved == 0);
        check(crossed.removedIds.isEmpty());
    }

    private static void administrativeEvents() {
        for (var entry : Map.of(
                "users/owned-subject", OperationType.UPDATE,
                "users/owned-subject/reset-password", OperationType.ACTION,
                "users/owned-subject/credentials/credential-id", OperationType.DELETE).entrySet()) {
            Fixture f = new Fixture();
            f.listener.onEvent(f.admin(entry.getValue(), entry.getKey()), true);
            check(f.transaction.prepared.size() == 1);
            f.transaction.commit();
            f.removed();
        }
        Fixture f = new Fixture();
        f.listener.onEvent(f.admin(OperationType.ACTION, "users/owned-subject/execute-actions-email"), true);
        f.listener.onEvent(f.admin(OperationType.CREATE, "users/owned-subject"), true);
        AdminEvent failed = f.admin(OperationType.UPDATE, "users/owned-subject");
        failed.setError("private-marker");
        f.listener.onEvent(failed, true);
        check(f.transaction.prepared.isEmpty());
    }

    private static Config.Scope configuration(Map<String, String> values) {
        return proxy(Config.Scope.class, (p, m, a) -> {
            if (m.getName().equals("get") && a.length == 1) return values.get(a[0]);
            throw new AssertionError("Unexpected configuration operation");
        });
    }

    private static void factoryConfiguration() {
        // Pinned RealmEntity.ID is VARCHAR(36); ownership retains all 32 nonce hex digits.
        check(REALM.length() == 35 && REALM.length() <= 36);
        Map<String, String> valid = Map.of("instance-id", NONCE, "realm-id", REALM,
                "environment", "synthetic-owned");
        var factory = new OwnedRevocationFactory();
        factory.init(configuration(valid));
        check(factory.isGlobal() && OwnedRevocationFactory.ID.equals(factory.getId()));
        check(factory.create(new Fixture().session) != null);
        for (String invalidRealm : List.of("fincopilot-owned-" + NONCE,
                REALM + "0", REALM + "00", "fc-00000000000000000000000000000000")) {
            var invalid = new HashMap<>(valid);
            invalid.put("realm-id", invalidRealm);
            try {
                new OwnedRevocationFactory().init(configuration(invalid));
                throw new AssertionError("Overflow or foreign ownership accepted");
            } catch (IllegalStateException expected) {
                check("Owned revocation configuration unavailable".equals(expected.getMessage()));
                check(expected.getCause() == null);
            }
        }
        for (String field : valid.keySet()) {
            var invalid = new HashMap<>(valid);
            invalid.remove(field);
            try {
                new OwnedRevocationFactory().init(configuration(invalid));
                throw new AssertionError("Missing configuration accepted");
            } catch (IllegalStateException expected) {
                check("Owned revocation configuration unavailable".equals(expected.getMessage()));
            }
        }
        var production = new HashMap<>(valid);
        production.put("environment", "production");
        try {
            new OwnedRevocationFactory().init(configuration(production));
            throw new AssertionError("Production configuration accepted");
        } catch (IllegalStateException expected) {
            check(expected.getCause() == null);
        }
    }

    private static OwnedRevocationFactory factory() {
        OwnedRevocationFactory value = new OwnedRevocationFactory();
        value.init(configuration(Map.of("instance-id", NONCE, "realm-id", REALM,
                "environment", "synthetic-owned")));
        return value;
    }

    private static void denialOnlyFaultControls() {
        for (String phase : List.of("before_remove", "after_remove")) {
            Fixture f = new Fixture();
            OwnedRevocationFactory factory = factory();
            var listener = factory.create(f.session);
            f.fault = NONCE + ":" + phase;
            check(factory.getOperationalInfo().equals(Map.of(
                    "policy_version", "owned-credential-revocation-v1",
                    "before_remove_faults", "0", "after_remove_faults", "0",
                    "failure_stage", "none", "failure_count", "0")));
            // before_remove precedes queued removals; after_remove remains a
            // late rollback fault after native prepare and pending-root cleanup.
            if (phase.equals("before_remove")) {
                f.rejected(() -> listener.onEvent(f.event(EventType.UPDATE_PASSWORD)));
            } else {
                listener.onEvent(f.event(EventType.UPDATE_PASSWORD));
                check("0".equals(factory.getOperationalInfo().get("after_remove_faults")));
                f.rejected(f.transaction::commit);
            }
            check(factory.getOperationalInfo().equals(Map.of(
                    "policy_version", "owned-credential-revocation-v1",
                    "before_remove_faults", phase.equals("before_remove") ? "1" : "0",
                    "after_remove_faults", phase.equals("after_remove") ? "1" : "0",
                    "failure_stage", "intentional_" + phase, "failure_count", "1")));
            if (phase.equals("before_remove")) {
                check(f.online.size() == 2 && f.offline.size() == 1 && f.rootsRemoved == 0);
                check(f.removedIds.isEmpty() && f.authNotes.isEmpty());
            } else {
                f.removed();
            }
        }
        for (String malformed : List.of("", NONCE + ":skip", NONCE + ":after_remove:extra",
                "00000000000000000000000000000000:before_remove")) {
            Fixture f = new Fixture();
            OwnedRevocationFactory factory = factory();
            f.fault = malformed;
            f.rejected(() -> factory.create(f.session).onEvent(f.event(EventType.UPDATE_EMAIL)));
            check(f.online.size() == 2 && f.offline.size() == 1 && f.rootsRemoved == 0);
            check("0".equals(factory.getOperationalInfo().get("before_remove_faults")));
            check("0".equals(factory.getOperationalInfo().get("after_remove_faults")));
        }
        // Disarming is only attribute removal; it never skips the normal policy.
        Fixture normal = new Fixture();
        OwnedRevocationFactory factory = factory();
        factory.create(normal.session).onEvent(normal.event(EventType.UPDATE_PASSWORD));
        normal.transaction.commit();
        normal.removed();
        check("0".equals(factory.getOperationalInfo().get("before_remove_faults")));
        for (int index = 0; index < 40; index++) {
            Fixture f = new Fixture();
            f.fault = NONCE + ":before_remove";
            f.rejected(() -> factory.create(f.session).onEvent(f.event(EventType.UPDATE_PASSWORD)));
        }
        check(factory.getOperationalInfo().equals(Map.of(
                "policy_version", "owned-credential-revocation-v1",
                "before_remove_faults", "32", "after_remove_faults", "0",
                "failure_stage", "intentional_before_remove", "failure_count", "32")));
    }

    private static void diagnostic(OwnedRevocationFactory factory, String stage, int count) {
        Map<String, String> value = factory.getOperationalInfo();
        check(value.keySet().equals(Set.of("policy_version", "before_remove_faults",
                "after_remove_faults", "failure_stage", "failure_count")));
        check(stage.equals(value.get("failure_stage")));
        check(Integer.toString(count).equals(value.get("failure_count")));
        check(value.values().stream().noneMatch(item -> item.contains("private-marker")
                || item.contains(NONCE) || item.contains("owned-subject")
                || item.contains("http:") || item.contains("@")));
    }

    private static void diagnosticProjection() {
        for (var entry : Map.of("lookup", "event_setup",
                "getUserSessionsStream", "event_sessions", "getOfflineUserSessionsStream", "event_sessions",
                "removeUserSession", "event_remove", "removeOfflineUserSession", "event_remove",
                "enlist", "event_enlist", "authNote", "event_auth_note", "roots", "prepare_roots").entrySet()) {
            Fixture f = new Fixture();
            OwnedRevocationFactory factory = factory();
            var listener = factory.create(f.session);
            f.fail = entry.getKey(); f.transaction.rejectEnlist = f.fail.equals("enlist");
            f.rejected(() -> { listener.onEvent(f.event(EventType.UPDATE_PASSWORD)); f.transaction.commit(); });
            diagnostic(factory, entry.getValue(), 1);
        }
        for (String category : List.of("event_ownership", "event_policy", "prepare_ownership", "prepare_policy")) {
            Fixture f = new Fixture();
            OwnedRevocationFactory factory = factory();
            var listener = factory.create(f.session);
            if (category.startsWith("prepare_")) listener.onEvent(f.event(EventType.UPDATE_PASSWORD));
            if (category.endsWith("ownership")) f.instance = "00000000000000000000000000000000";
            else f.fault = "private-marker";
            f.rejected(() -> {
                if (category.startsWith("prepare_")) f.transaction.commit();
                else listener.onEvent(f.event(EventType.UPDATE_PASSWORD));
            });
            diagnostic(factory, category, 1);
        }
        OwnedRevocationFactory factory = factory();
        for (int index = 0; index < 40; index++) {
            Fixture f = new Fixture(); f.fail = "roots";
            factory.create(f.session).onEvent(f.event(EventType.UPDATE_PASSWORD));
            f.rejected(f.transaction::commit);
        }
        diagnostic(factory, "prepare_roots", 32);
        Fixture success = new Fixture();
        OwnedRevocationFactory clean = factory();
        clean.create(success.session).onEvent(success.event(EventType.UPDATE_PASSWORD));
        success.transaction.commit(); success.removed(); diagnostic(clean, "none", 0);
    }

    private static void contactNotice() {
        var factory = new OwnedContactNoticeFactory();
        factory.init(configuration(Map.of("instance-id", NONCE, "realm-id", REALM,
                "environment", "synthetic-owned")));
        check(factory.isGlobal() && "fincopilot-contact-notice".equals(factory.getId()));
        String old = "owned-" + NONCE + "@example.invalid";
        String next = "owned-" + "e".repeat(32) + "@example.invalid";
        var event = new Fixture().event(EventType.UPDATE_EMAIL);
        event.setDetails(Map.of(Details.PREVIOUS_EMAIL, old, Details.UPDATED_EMAIL, next));
        var delivered = new ArrayList<OwnedContactNoticeFactory.Change>();
        var rollback = new OwnedContactNoticeFactory.Pending(delivered::add);
        rollback.begin();
        rollback.accept(event);
        rollback.rollback();
        check(delivered.isEmpty());
        var committed = new OwnedContactNoticeFactory.Pending(delivered::add);
        committed.begin();
        committed.accept(event);
        committed.accept(event);
        check(delivered.isEmpty());
        committed.commit();
        check(delivered.size() == 1 && old.equals(delivered.get(0).previous)
                && next.equals(delivered.get(0).updated));
        for (String invalid : List.of(next, old + " ", "other@example.invalid",
                old + "\r\nBcc: " + next, "owned-" + NONCE + "@example.org")) {
            var ambiguous = new OwnedContactNoticeFactory.Pending(delivered::add);
            ambiguous.begin();
            ambiguous.accept(event);
            var bad = new Fixture().event(EventType.UPDATE_EMAIL);
            bad.setDetails(Map.of(Details.PREVIOUS_EMAIL, invalid, Details.UPDATED_EMAIL, next));
            ambiguous.accept(bad);
            ambiguous.accept(event);
            ambiguous.commit();
            check(delivered.size() == 1);
        }
        var smtp = Map.of("host", "capture", "port", "2525", "from", "noreply@example.invalid",
                "auth", "true", "ssl", "false", "starttls", "false",
                "user", "a".repeat(24), "password", "b".repeat(43));
        check(OwnedContactNoticeFactory.captureOnly(smtp));
        for (var key : List.of("host", "port", "from", "auth", "ssl", "starttls",
                "user", "password", "debug", "envelopeFrom", "replyTo")) {
            var unsafe = new HashMap<>(smtp);
            unsafe.put(key, "unexpected");
            check(!OwnedContactNoticeFactory.captureOnly(unsafe));
        }
    }

    private static void offlineFixture() {
        Fixture f = new Fixture();
        f.subject = "e699d487-bfbf-4def-ba21-28e4ad92be93";
        f.offline.clear();
        Event login = f.event(EventType.LOGIN);
        login.setSessionId("current");
        login.setUserId(f.subject);
        login.setClientId("fincopilot-bff");
        f.offlineTarget = f.subject;
        factory().create(f.session).onEvent(login); // overlap disabled
        var owned = new OwnedRevocationFactory();
        owned.init(configuration(Map.of("instance-id", NONCE, "realm-id", REALM,
                "environment", "synthetic-owned", "refresh-overlap", NONCE)));
        var listener = owned.create(f.session);
        f.offlineTarget = null;
        listener.onEvent(login);
        f.offlineTarget = "other";
        listener.onEvent(login);
        f.offlineTarget = f.subject;
        login.setClientId("other");
        listener.onEvent(login);
        login.setClientId("fincopilot-bff");
        login.setError("failed");
        listener.onEvent(login);
        login.setError(null);
        check(!f.sessionsInitialized && f.offline.isEmpty());
        listener.onEvent(login);
        listener.onEvent(login);
        check(f.offline.size() == 1 && f.offline.get(0).isOffline());
        f.offline.clear();
        f.fail = "createOfflineUserSession";
        f.rejected(() -> listener.onEvent(login));
        check(f.offline.isEmpty());
    }

    private static void refreshOverlap() throws InterruptedException {
        var probe = new OwnedRefreshOverlap();
        var existing = java.util.Set.of("first", "second");
        probe.observe("owner", "first", "fincopilot-bff");
        probe.awaitRefresh("owner", java.util.Set.of("first"));
        check("IDLE".equals(probe.stage()));
        Thread waiting = new Thread(() -> probe.awaitRefresh("owner", existing));
        waiting.start();
        for (int i = 0; i < 200 && "IDLE".equals(probe.stage()); i++) Thread.sleep(5);
        probe.observe("unrelated", "first", "fincopilot-bff");
        probe.observe("owner", "third", "fincopilot-bff");
        probe.observe("owner", "first", "other");
        check("WAITING".equals(probe.stage()));
        probe.observe("owner", "first", "fincopilot-bff");
        waiting.join(1500);
        check(!waiting.isAlive() && "MATCHED".equals(probe.stage()));
        var missed = new OwnedRefreshOverlap();
        Thread interrupted = new Thread(() -> missed.awaitRefresh("owner", existing));
        interrupted.start();
        interrupted.interrupt();
        interrupted.join(1500);
        missed.observe("owner", "first", "fincopilot-bff");
        check(!interrupted.isAlive() && "MISSED".equals(missed.stage()));
    }

    public static void main(String[] args) throws InterruptedException {
        offlineFixture();
        refreshOverlap();
        contactNotice();
        nativeEvents();
        matchingAuthenticationAndLatePolicy();
        realmAndTransactionFences();
        boundedFailures();
        administrativeEvents();
        factoryConfiguration();
        denialOnlyFaultControls();
        diagnosticProjection();
        System.out.println("Owned revocation Java contract assertions: " + assertions);
    }
}
