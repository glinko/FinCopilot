package cv.rootnode.fincopilot;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.stream.Stream;
import org.keycloak.events.Event;
import org.keycloak.events.EventListenerProvider;
import org.keycloak.events.EventType;
import org.keycloak.events.admin.AdminEvent;
import org.keycloak.events.admin.OperationType;
import org.keycloak.events.admin.ResourceType;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakTransaction;
import org.keycloak.models.KeycloakTransactionManager;
import org.keycloak.models.RealmModel;
import org.keycloak.models.UserModel;
import org.keycloak.models.UserSessionModel;

/** No passwords, contact values, representations, external calls or event logging. */
public final class OwnedRevocationListener implements EventListenerProvider {
    private static final int MAX_SESSIONS = 64;
    private final KeycloakSession session;
    private final String realmId;
    private final String nonce;
    private final OwnedRevocationFactory.FaultCounters counters;
    private final Set<String> scheduled = new HashSet<>();

    OwnedRevocationListener(KeycloakSession session, String realmId, String nonce,
            OwnedRevocationFactory.FaultCounters counters) {
        this.session = session;
        this.realmId = realmId;
        this.nonce = nonce;
        this.counters = counters;
    }

    @Override public void onEvent(Event event) {
        if (event == null || event.getError() != null) return;
        EventType type = event.getType();
        boolean credential = type == EventType.UPDATE_CREDENTIAL
                && event.getDetails() != null
                && "password".equals(event.getDetails().get("credential_type"));
        if (credential || type == EventType.UPDATE_PASSWORD || type == EventType.UPDATE_EMAIL) {
            schedule(event.getRealmId(), event.getUserId());
        }
    }

    @Override public void onEvent(AdminEvent event, boolean includeRepresentation) {
        if (event == null || event.getError() != null
                || event.getResourceType() != ResourceType.USER) return;
        String path = event.getResourcePath();
        if (path == null) return;
        String[] parts = path.split("/", -1);
        if (parts.length < 2 || !"users".equals(parts[0])) return;
        OperationType operation = event.getOperationType();
        // UPDATE of a user may replace contact/embedded credentials; never parse its PII body.
        boolean update = parts.length == 2 && operation == OperationType.UPDATE;
        boolean password = parts.length == 3 && "reset-password".equals(parts[2])
                && operation == OperationType.ACTION;
        boolean credentials = parts.length == 4 && "credentials".equals(parts[2])
                && !parts[3].isEmpty()
                && (operation == OperationType.DELETE || operation == OperationType.UPDATE);
        if (update || password || credentials) schedule(event.getRealmId(), parts[1]);
    }

    private RealmModel ownedRealm(String eventRealm) {
        RealmModel realm = session.getContext().getRealm();
        if (realm == null) throw failure();
        if (!realmId.equals(eventRealm) && !realmId.equals(realm.getId())
                && !"fincopilot-dev".equals(realm.getName())) return null;
        if (!realmId.equals(eventRealm) || !realmId.equals(realm.getId())
                || !"fincopilot-dev".equals(realm.getName())
                || !nonce.equals(realm.getAttribute("fincopilot.capture.instance"))) throw failure();
        return realm;
    }

    private void schedule(String eventRealm, String subject) {
        try {
            RealmModel realm = ownedRealm(eventRealm);
            if (realm == null) return;
            KeycloakTransactionManager transaction = session.getTransactionManager();
            if (!transaction.isActive() || transaction.getRollbackOnly()
                    || subject == null || !subject.matches("[A-Za-z0-9_-]{1,128}")) throw failure();
            if (scheduled.contains(subject)) return;
            if (scheduled.size() >= 32) throw failure();
            UserModel user = session.users().getUserById(realm, subject);
            if (user == null || !subject.equals(user.getId())) throw failure();
            transaction.enlistPrepare(new RevocationTransaction(realm, user));
            scheduled.add(subject);
        } catch (Throwable ignored) {
            // EventBuilder swallows listener exceptions: mark the issuer transaction explicitly.
            session.getTransactionManager().setRollbackOnly();
            throw failure();
        }
    }

    private static IllegalStateException failure() {
        return new IllegalStateException("Owned credential revocation unavailable");
    }

    private String faultPhase(RealmModel realm) {
        String value = realm.getAttribute(OwnedRevocationFactory.FAULT_ATTRIBUTE);
        if (value == null) return null;
        if ((nonce + ":before_remove").equals(value)) return "before_remove";
        if ((nonce + ":after_remove").equals(value)) return "after_remove";
        throw failure();
    }

    private List<UserSessionModel> bounded(Stream<UserSessionModel> source, UserModel user) {
        try (source) {
            List<UserSessionModel> result = source.limit(MAX_SESSIONS + 1L).toList();
            if (result.size() > MAX_SESSIONS) throw failure();
            for (UserSessionModel item : result) {
                if (item == null || item.getUser() == null
                        || !user.getId().equals(item.getUser().getId())
                        || item.getRealm() == null || !realmId.equals(item.getRealm().getId())) {
                    throw failure();
                }
            }
            return result;
        }
    }

    private List<UserSessionModel> withCurrent(List<UserSessionModel> existing,
            UserSessionModel current, UserModel user) {
        if (current == null || current.getUser() == null
                || !user.getId().equals(current.getUser().getId())) return existing;
        // A newly created session can still be staged and absent from cache enumeration.
        if (current.getRealm() == null || !realmId.equals(current.getRealm().getId())
                || current.getId() == null || current.getId().isEmpty()) throw failure();
        if (existing.stream().anyMatch(item -> current.getId().equals(item.getId()))) return existing;
        if (existing.size() >= MAX_SESSIONS) throw failure();
        List<UserSessionModel> result = new ArrayList<>(existing);
        result.add(current);
        return result;
    }

    private final class RevocationTransaction implements KeycloakTransaction {
        private final RealmModel realm;
        private final UserModel user;
        private boolean active;
        private boolean rollback;

        RevocationTransaction(RealmModel realm, UserModel user) {
            this.realm = realm;
            this.user = user;
        }
        @Override public void begin() { active = true; }
        @Override public boolean isActive() { return active; }
        @Override public boolean getRollbackOnly() { return rollback; }
        @Override public void setRollbackOnly() { rollback = true; }
        @Override public void rollback() { active = false; }
        @Override public void commit() {
            try {
                if (!active || rollback) throw failure();
                ownedRealm(realmId);
                String phase = faultPhase(realm);
                if ("before_remove".equals(phase)) {
                    counters.reached(true);
                    throw failure();
                }
                // Prepare runs after normal action processing, before mutation commit.
                // Collect BOTH bounded sets before changing either; never exclude current SSO.
                List<UserSessionModel> online = bounded(
                        session.sessions().getUserSessionsStream(realm, user), user);
                List<UserSessionModel> offline = bounded(
                        session.sessions().getOfflineUserSessionsStream(realm, user), user);
                UserSessionModel current = session.getContext().getUserSession();
                if (current != null && current.getUser() != null
                        && user.getId().equals(current.getUser().getId())) {
                    if (current.isOffline()) offline = withCurrent(offline, current, user);
                    else online = withCurrent(online, current, user);
                }
                for (UserSessionModel item : online) session.sessions().removeUserSession(realm, item);
                for (UserSessionModel item : offline) session.sessions().removeOfflineUserSession(realm, item);
                session.authenticationSessions().removeRootAuthenticationSessionsByAuthenticatedUser(
                        realm, user, null);
                if ("after_remove".equals(phase)) {
                    counters.reached(false);
                    throw failure();
                }
                active = false;
            } catch (Throwable ignored) {
                rollback = true;
                session.getTransactionManager().setRollbackOnly();
                throw failure();
            }
        }
    }

    @Override public void close() { scheduled.clear(); }
}
