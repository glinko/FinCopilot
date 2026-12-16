package cv.rootnode.fincopilot;

import java.util.ArrayDeque;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.keycloak.Config;
import org.keycloak.authentication.AuthenticationFlowContext;
import org.keycloak.common.Version;
import org.keycloak.events.EventListenerProvider;
import org.keycloak.models.AbstractKeycloakTransaction;
import org.keycloak.models.FederatedIdentityModel;
import org.keycloak.models.UserCredentialModel;
import org.keycloak.models.UserModel;

/** One isolated JVM and one synthetic upstream. No access to the financial database. */
final class OwnedBrokerService implements AutoCloseable {
    private static final String PROVIDER = "owned-oidc";
    private static final String GENERATION = "fc.broker.generation";
    private final String run;
    private final ArrayDeque<Long> failures = new ArrayDeque<>();
    private String generation = UUID.randomUUID().toString();
    private boolean busy;
    private boolean closed;

    OwnedBrokerService(Config.Scope config) {
        run = config.get("instance-id");
        check("26.8.2".equals(Version.VERSION) && run != null && run.matches("[0-9a-f]{32}")
                && "synthetic-owned".equals(config.get("environment")));
    }

    private static void check(boolean condition) {
        if (!condition) throw new IllegalStateException("Owned broker unavailable");
    }

    synchronized void requireOwned(AuthenticationFlowContext c) {
        var realm = c.getRealm();
        var tx = c.getSession().getTransactionManager();
        check(!closed && ("fc-" + run).equals(realm.getId())
                && "fincopilot-dev".equals(realm.getName())
                && run.equals(realm.getAttribute("fincopilot.capture.instance"))
                && run.equals(realm.getAttribute("fincopilot.broker.instance"))
                && "fincopilot-bff".equals(c.getAuthenticationSession().getClient().getClientId())
                && tx.isActive() && !tx.getRollbackOnly());
    }

    synchronized void begin(AuthenticationFlowContext c) {
        requireOwned(c);
        check(!busy);
        c.getAuthenticationSession().setAuthNote(GENERATION, generation);
    }

    synchronized UserModel password(AuthenticationFlowContext c, String username, String password) {
        requireOwned(c);
        long now = System.nanoTime();
        while (!failures.isEmpty() && now - failures.peekFirst() >= TimeUnit.MINUTES.toNanos(15))
            failures.removeFirst();
        // A single budget across all fixture accounts and browsers.
        check(failures.size() < 5);
        boolean valid = false;
        try {
            check(username != null && Set.of("local", "other", "locked").contains(username)
                    && password != null && !password.isEmpty() && password.length() <= 128);
            var user = c.getSession().users().getUserByUsername(c.getRealm(), username);
            check(user != null && user.isEnabled() && username.equals(user.getUsername())
                    && user.credentialManager().isConfiguredFor("password")
                    && user.credentialManager().isValid(UserCredentialModel.password(password)));
            valid = true;
            c.getSession().setAttribute(GENERATION, user.getId());
            return user;
        } finally {
            if (!valid) failures.addLast(now);
        }
    }

    void link(AuthenticationFlowContext c, UserModel user, String externalSubject) {
        check(externalSubject != null && externalSubject.matches("[0-9a-f-]{36}")
                && UUID.fromString(externalSubject).toString().equals(externalSubject));
        mutate(c, user, new FederatedIdentityModel(PROVIDER, externalSubject, externalSubject, null));
    }

    void unlink(AuthenticationFlowContext c, UserModel user) {
        mutate(c, user, null);
    }

    // Reject overlapping writes, including a stale request arriving just after
    // an earlier commit. A later form must acquire fresh proof. Keycloak alone
    // persists the association. Reservations live until commit or rollback.
    private synchronized void mutate(AuthenticationFlowContext c, UserModel user,
                                     FederatedIdentityModel incoming) {
        requireOwned(c);
        var session = c.getSession();
        var realm = c.getRealm();
        check(!busy && generation.equals(c.getAuthenticationSession().getAuthNote(GENERATION))
                && user != null && user.isEnabled()
                && user.getId().equals(session.getAttribute(GENERATION))
                && user.credentialManager().isConfiguredFor("password"));
        session.removeAttribute(GENERATION);
        var users = session.users();
        var existing = users.getFederatedIdentity(realm, user, PROVIDER);
        if (incoming == null) check(existing != null);
        else check(existing == null && users.getUserByFederatedIdentity(realm, incoming) == null);

        var tx = session.getTransactionManager();
        tx.enlistAfterCompletion(new AbstractKeycloakTransaction() {
            @Override protected void commitImpl() { release(); }
            @Override protected void rollbackImpl() { release(); }
        });
        busy = true;
        try {
            var listener = session.getProvider(EventListenerProvider.class, OwnedRevocationFactory.ID);
            check(listener instanceof OwnedRevocationListener);
            if (incoming == null) check(users.removeFederatedIdentity(realm, user, PROVIDER));
            else users.addFederatedIdentity(realm, user, incoming);
            ((OwnedRevocationListener) listener).revokeBroker(realm.getId(), user.getId());
        } catch (RuntimeException denied) {
            tx.setRollbackOnly();
            throw new IllegalStateException("Owned broker change unavailable");
        }
    }

    private synchronized void release() {
        generation = UUID.randomUUID().toString();
        busy = false;
    }

    @Override public synchronized void close() {
        closed = true;
        failures.clear();
    }
}
