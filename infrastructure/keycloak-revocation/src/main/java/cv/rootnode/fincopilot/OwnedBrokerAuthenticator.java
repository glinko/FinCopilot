package cv.rootnode.fincopilot;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.TimeUnit;
import org.keycloak.authentication.AuthenticationFlowContext;
import org.keycloak.authentication.Authenticator;
import org.keycloak.authentication.authenticators.broker.AbstractIdpAuthenticator;
import org.keycloak.authentication.authenticators.broker.util.SerializedBrokeredIdentityContext;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.RealmModel;
import org.keycloak.models.UserModel;
import org.keycloak.sessions.AuthenticationSessionModel;

/** Native browser and first-broker-login executions on the same disposable JVM. */
final class OwnedBrokerAuthenticator implements Authenticator {
    private static final String NOTE = AbstractIdpAuthenticator.BROKERED_CONTEXT_NOTE;
    private static final long TTL = TimeUnit.SECONDS.toNanos(300);
    private final OwnedBrokerService service;

    // Native session codes still validate browser actions. An additional atomic
    // single-use fence survives a failed issuer transaction and concurrent posts.
    private final Map<String, Long> forms = new HashMap<>();

    OwnedBrokerAuthenticator(OwnedBrokerService service) { this.service = service; }

    private static void check(boolean ok) {
        if (!ok) throw new IllegalStateException("Owned broker verification unavailable");
    }

    private String binding(AuthenticationSessionModel auth, String subject) {
        try {
            var hash = MessageDigest.getInstance("SHA-256");
            for (String value : new String[] { auth.getRealm().getId(), auth.getClient().getId(),
                    auth.getParentSession().getId(), auth.getTabId(), service.alias(),
                    subject == null ? "start" : "link", subject == null ? "" : subject }) {
                check(value != null && value.indexOf(0) < 0);
                hash.update(value.getBytes(StandardCharsets.UTF_8));
                hash.update((byte) 0);
            }
            return HexFormat.of().formatHex(hash.digest());
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException("Owned broker unavailable");
        }
    }

    private synchronized void begin(String binding) {
        long now = System.nanoTime();
        forms.values().removeIf(issued -> now - issued >= TTL);
        check(forms.size() < 128 && forms.putIfAbsent(binding, now) == null);
    }

    private synchronized void consume(String binding) {
        Long issued = forms.remove(binding);
        check(issued != null && System.nanoTime() - issued < TTL);
    }

    // Only the native broker's verified context supplies the subject.
    private String subject(AuthenticationFlowContext c) {
        var auth = c.getAuthenticationSession();
        check(service != null && auth != null && auth.getAuthenticatedUser() == null
                && "fincopilot-bff".equals(auth.getClient().getClientId()));
        service.requireOwned(c);
        if (auth.getAuthNote(NOTE) == null) return null;
        var stored = SerializedBrokeredIdentityContext.readFromAuthenticationSession(auth, NOTE);
        check(stored != null && service.alias().equals(stored.getIdentityProviderId()));
        var upstream = stored.deserialize(c.getSession(), auth);
        check(upstream != null && service.alias().equals(upstream.getIdpConfig().getAlias())
                && upstream.getId() != null && !upstream.getId().isBlank()
                && upstream.getId().length() <= 255);
        return upstream.getId();
    }

    private void screen(AuthenticationFlowContext c, String step) {
        c.forceChallenge(c.form().setAttribute("fcBrokerStep", step)
                .setAttribute("fcBrokerAlias", service == null ? "" : service.alias())
                .createForm("owned-broker.ftl"));
    }

    private void fail(AuthenticationFlowContext c) {
        c.getSession().getTransactionManager().setRollbackOnly();
        screen(c, "error");
    }

    @Override public void authenticate(AuthenticationFlowContext c) {
        try {
            String subject = subject(c);
            var auth = c.getAuthenticationSession();
            begin(binding(auth, subject));
            service.begin(c);
            screen(c, subject == null ? "start" : "link");
        } catch (RuntimeException denied) {
            fail(c);
        }
    }

    private static String field(AuthenticationFlowContext c, String name) {
        var values = c.getHttpRequest().getDecodedFormParameters().get(name);
        check(values != null && values.size() == 1 && values.get(0) != null
                && !values.get(0).isEmpty() && values.get(0).length() <= 128);
        return values.get(0);
    }

    @Override public void action(AuthenticationFlowContext c) {
        try {
            String subject = subject(c);
            var auth = c.getAuthenticationSession();
            consume(binding(auth, subject));
            var fields = c.getHttpRequest().getDecodedFormParameters();
            check(Set.of("action", "username", "password").containsAll(fields.keySet()));
            for (var values : fields.values()) check(values != null && values.size() == 1);
            String action = field(c, "action");
            if (subject != null) {
                check("link".equals(action) || "cancel".equals(action));
                auth.removeAuthNote(NOTE);
                if ("cancel".equals(action)) {
                    screen(c, "cancelled");
                    return;
                }
            } else {
                check("login".equals(action) || "unlink".equals(action));
            }
            UserModel user = service.password(c, field(c, "username"), field(c, "password"));
            check(user != null && user.isEnabled());
            if ("login".equals(action)) {
                if (service.social()) {
                    // The BFF compares this signed session note with its current OIDC
                    // nonce. A previous SSO password proof cannot authorize admission.
                    String nonce = auth.getClientNote("nonce");
                    check(nonce != null && nonce.matches("[A-Za-z0-9_-]{16,256}"));
                    auth.setUserSessionNote("fc_local_password", nonce);
                }
                c.setUser(user);
                c.success();
                return;
            }
            if (subject == null) service.unlink(c, user);
            else service.link(c, user, subject);
            check(!c.getSession().getTransactionManager().getRollbackOnly());
            screen(c, "changed");
        } catch (RuntimeException denied) {
            fail(c);
        }
    }

    synchronized void dispose() {
        forms.clear();
        if (service != null) service.close();
    }

    @Override public boolean requiresUser() { return false; }
    @Override public boolean configuredFor(KeycloakSession session, RealmModel realm, UserModel user) {
        return service != null;
    }
    @Override public void setRequiredActions(KeycloakSession session, RealmModel realm, UserModel user) {}
    @Override public void close() {}
}
