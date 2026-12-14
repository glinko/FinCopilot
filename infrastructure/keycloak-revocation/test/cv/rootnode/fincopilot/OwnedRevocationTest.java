package cv.rootnode.fincopilot;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.keycloak.Config;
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
        final List<KeycloakTransaction> prepared = new ArrayList<>();
        @Override public void begin() { active = true; }
        @Override public void commit() { for (var item : prepared) item.commit(); }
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
            if (rejectEnlist) throw new IllegalStateException("private-marker");
            value.begin();
            prepared.add(value);
        }
    }

    private static final class Fixture {
        String realmId = REALM;
        String realmName = "fincopilot-dev";
        String instance = NONCE;
        String fault;
        String fail = "";
        int rootsRemoved;
        UserSessionModel current;
        final List<String> removedIds = new ArrayList<>();
        final Transaction transaction = new Transaction();
        final List<UserSessionModel> online = new ArrayList<>();
        final List<UserSessionModel> offline = new ArrayList<>();
        final RealmModel realm = proxy(RealmModel.class, (p, m, a) -> switch (m.getName()) {
            case "getId" -> realmId;
            case "getName" -> realmName;
            case "getAttribute" -> "fincopilot.capture.instance".equals(a[0]) ? instance
                    : OwnedRevocationFactory.FAULT_ATTRIBUTE.equals(a[0]) ? fault : null;
            default -> throw new AssertionError("Unexpected realm operation");
        });
        final UserModel user = proxy(UserModel.class, (p, m, a) -> {
            if (m.getName().equals("getId")) return "owned-subject";
            throw new AssertionError("No contact/credential access");
        });
        final KeycloakContext context = proxy(KeycloakContext.class, (p, m, a) -> switch (m.getName()) {
            case "getRealm" -> realm;
            case "getUserSession" -> current;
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
                case "getUserSessionsStream" -> new ArrayList<>(online).stream();
                case "getOfflineUserSessionsStream" -> new ArrayList<>(offline).stream();
                case "removeUserSession" -> {
                    check(a[0] == realm);
                    removedIds.add(((UserSessionModel) a[1]).getId());
                    online.remove(a[1]); yield null;
                }
                case "removeOfflineUserSession" -> {
                    check(a[0] == realm);
                    removedIds.add(((UserSessionModel) a[1]).getId());
                    offline.remove(a[1]); yield null;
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
            case "sessions" -> sessions;
            case "authenticationSessions" -> authentication;
            default -> throw new AssertionError("Unexpected issuer operation");
        });
        final OwnedRevocationListener listener = new OwnedRevocationListener(session, REALM, NONCE,
                new OwnedRevocationFactory.FaultCounters());

        Fixture() {
            online.add(userSession("current"));
            online.add(userSession("other-browser"));
            offline.add(userSession("offline"));
            current = online.get(0);
        }
        UserSessionModel userSession(String id) {
            return proxy(UserSessionModel.class, (p, m, a) -> switch (m.getName()) {
                case "getUser" -> user;
                case "getRealm" -> realm;
                case "getId" -> id;
                case "isOffline" -> "offline".equals(id);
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
            f.transaction.commit();
            f.removed();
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
        f = new Fixture();
        Event nonPassword = f.event(EventType.UPDATE_CREDENTIAL);
        nonPassword.setDetails(Map.of("credential_type", "otp"));
        f.listener.onEvent(nonPassword);
        f.listener.onEvent(f.event(EventType.SEND_VERIFY_EMAIL));
        Event failure = f.event(EventType.UPDATE_PASSWORD);
        failure.setError("private-marker");
        f.listener.onEvent(failure);
        check(f.transaction.prepared.isEmpty() && !f.transaction.rollback);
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
                "removeUserSession", "removeOfflineUserSession", "roots", "enlist")) {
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
        f.listener.onEvent(f.event(EventType.UPDATE_EMAIL));
        f.rejected(f.transaction::commit);
        check(f.online.size() == 2 && f.offline.size() == 65 && f.rootsRemoved == 0);
        Fixture changed = new Fixture();
        changed.listener.onEvent(changed.event(EventType.UPDATE_EMAIL));
        changed.instance = "changed";
        changed.rejected(changed.transaction::commit);
        check(changed.online.size() == 2);
        Fixture crossed = new Fixture();
        UserModel foreign = proxy(UserModel.class, (p, m, a) -> "foreign-subject");
        crossed.offline.add(proxy(UserSessionModel.class, (p, m, a) -> switch (m.getName()) {
            case "getUser" -> foreign;
            case "getRealm" -> crossed.realm;
            default -> throw new AssertionError("Unexpected field");
        }));
        crossed.listener.onEvent(crossed.event(EventType.UPDATE_EMAIL));
        crossed.rejected(crossed.transaction::commit);
        check(crossed.online.size() == 2 && crossed.rootsRemoved == 0);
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
            listener.onEvent(f.event(EventType.UPDATE_PASSWORD));
            check(factory.getOperationalInfo().equals(Map.of(
                    "policy_version", "owned-credential-revocation-v1",
                    "before_remove_faults", "0", "after_remove_faults", "0")));
            // Metadata must prove actual prepare execution, never mere arming.
            f.rejected(f.transaction::commit);
            check(factory.getOperationalInfo().equals(Map.of(
                    "policy_version", "owned-credential-revocation-v1",
                    "before_remove_faults", phase.equals("before_remove") ? "1" : "0",
                    "after_remove_faults", phase.equals("after_remove") ? "1" : "0")));
            if (phase.equals("before_remove")) {
                check(f.online.size() == 2 && f.offline.size() == 1 && f.rootsRemoved == 0);
            } else {
                f.removed();
            }
        }
        for (String malformed : List.of("", NONCE + ":skip", NONCE + ":after_remove:extra",
                "00000000000000000000000000000000:before_remove")) {
            Fixture f = new Fixture();
            OwnedRevocationFactory factory = factory();
            f.fault = malformed;
            factory.create(f.session).onEvent(f.event(EventType.UPDATE_EMAIL));
            f.rejected(f.transaction::commit);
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
            factory.create(f.session).onEvent(f.event(EventType.UPDATE_PASSWORD));
            f.rejected(f.transaction::commit);
        }
        check(factory.getOperationalInfo().equals(Map.of(
                "policy_version", "owned-credential-revocation-v1",
                "before_remove_faults", "32", "after_remove_faults", "0")));
    }

    public static void main(String[] args) {
        nativeEvents();
        realmAndTransactionFences();
        boundedFailures();
        administrativeEvents();
        factoryConfiguration();
        denialOnlyFaultControls();
        System.out.println("Owned revocation Java contract assertions: " + assertions);
    }
}
