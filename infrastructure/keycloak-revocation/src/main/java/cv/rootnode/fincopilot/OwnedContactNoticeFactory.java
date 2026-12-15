package cv.rootnode.fincopilot;

import java.util.Map;
import java.util.Set;
import java.util.function.Consumer;
import org.keycloak.Config;
import org.keycloak.common.Version;
import org.keycloak.email.EmailException;
import org.keycloak.email.EmailSenderProvider;
import org.keycloak.events.Details;
import org.keycloak.events.Event;
import org.keycloak.events.EventListenerProvider;
import org.keycloak.events.EventListenerProviderFactory;
import org.keycloak.events.EventType;
import org.keycloak.events.admin.AdminEvent;
import org.keycloak.models.AbstractKeycloakTransaction;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakSessionFactory;
import org.keycloak.models.RealmModel;
import org.keycloak.models.UserModel;
import org.keycloak.models.utils.KeycloakModelUtils;

/** Capture-only observer. It cannot accept credentials or decide whether a change commits. */
public final class OwnedContactNoticeFactory implements EventListenerProviderFactory,
        org.keycloak.provider.ServerInfoAwareProviderFactory {
    private enum Stage { IDLE, EVENT, DETAILS, COMMITTED, REALM, USER, SMTP, SEND, SENT }
    private volatile Stage stage = Stage.IDLE;

    @Override public Map<String, String> getOperationalInfo() {
        return Map.of("notice_stage", stage.name());
    }

    private static final Set<String> SMTP_KEYS = Set.of(
            "host", "port", "from", "auth", "user", "password", "ssl", "starttls");
    private String nonce;

    @Override public void init(Config.Scope config) {
        String id = config.get("instance-id");
        if (!"26.8.2".equals(Version.VERSION)
                || !"synthetic-owned".equals(config.get("environment"))
                || id == null || !id.matches("[0-9a-f]{32}")
                || !("fc-" + id).equals(config.get("realm-id"))) {
            throw new IllegalStateException("Owned notice configuration unavailable");
        }
        nonce = id;
    }

    @Override public boolean isGlobal() { return true; }
    @Override public String getId() { return "fincopilot-contact-notice"; }
    @Override public void postInit(KeycloakSessionFactory factory) {}
    @Override public void close() {}

    private static boolean alias(String value) {
        return value != null && value.matches("owned-[0-9a-f]{32}@example[.]invalid");
    }

    static boolean captureOnly(Map<String, String> smtp) {
        return smtp != null && smtp.keySet().equals(SMTP_KEYS)
                && "capture".equals(smtp.get("host")) && "2525".equals(smtp.get("port"))
                && "noreply@example.invalid".equals(smtp.get("from"))
                && "true".equals(smtp.get("auth")) && "false".equals(smtp.get("ssl"))
                && "false".equals(smtp.get("starttls"))
                && smtp.get("user") != null && smtp.get("user").matches("[A-Za-z0-9_-]{24}")
                && smtp.get("password") != null && smtp.get("password").matches("[A-Za-z0-9_-]{43}");
    }

    private boolean owned(RealmModel realm) {
        return realm != null && ("fc-" + nonce).equals(realm.getId())
                && "fincopilot-dev".equals(realm.getName())
                && nonce.equals(realm.getAttribute("fincopilot.capture.instance"))
                && realm.isVerifyEmail();
    }

    @Override public EventListenerProvider create(KeycloakSession session) {
        if (nonce == null) throw new IllegalStateException("Owned notice configuration unavailable");
        return new EventListenerProvider() {
            private Pending pending;

            @Override public void onEvent(Event event) {
                if (event == null || event.getType() != EventType.UPDATE_EMAIL
                        || event.getError() != null || !("fc-" + nonce).equals(event.getRealmId())
                        || !owned(session.getContext().getRealm())) return;
                stage = Stage.EVENT;
                if (pending == null) {
                    var manager = session.getTransactionManager();
                    if (!manager.isActive() || manager.getRollbackOnly()) return;
                    var factory = session.getKeycloakSessionFactory();
                    pending = new Pending(change -> {
                        stage = Stage.COMMITTED;
                        KeycloakModelUtils.runJobInTransaction(factory, fresh -> deliver(fresh, change));
                    });
                    manager.enlistAfterCompletion(pending);
                }
                pending.accept(event);
                if (pending.change != null) stage = Stage.DETAILS;
            }
            @Override public void onEvent(AdminEvent event, boolean includeRepresentation) {}
            @Override public void close() {}
        };
    }

    // Never retain the whole event or expose its fields via a generated toString.
    static final class Change {
        final String subject;
        final String previous;
        final String updated;
        Change(String subject, String previous, String updated) {
            this.subject = subject;
            this.previous = previous;
            this.updated = updated;
        }
    }

    static final class Pending extends AbstractKeycloakTransaction {
        private final Consumer<Change> afterCommit;
        private Change change;
        private boolean invalid;

        Pending(Consumer<Change> afterCommit) { this.afterCommit = afterCommit; }

        void accept(Event event) {
            Map<String, String> details = event.getDetails();
            String old = details == null ? null : details.get(Details.PREVIOUS_EMAIL);
            String next = details == null ? null : details.get(Details.UPDATED_EMAIL);
            String subject = event.getUserId();
            if (invalid || !alias(old) || !alias(next) || old.equals(next)
                    || subject == null || subject.isBlank() || subject.length() > 128
                    || (change != null && (!change.subject.equals(subject)
                    || !change.previous.equals(old) || !change.updated.equals(next)))) {
                invalid = true;
                change = null;
                return;
            }
            change = new Change(subject, old, next);
        }

        @Override protected void rollbackImpl() { change = null; }
        @Override protected void commitImpl() {
            Change confirmed = change;
            change = null;
            if (confirmed != null && !invalid) {
                try {
                    afterCommit.accept(confirmed);
                } catch (RuntimeException unavailable) {
                    // The independent capture receipt remains absent. Never retry an unknown send.
                }
            }
        }
    }

    void deliver(KeycloakSession fresh, Change change) {
        stage = Stage.REALM;
        RealmModel realm = fresh.realms().getRealm("fc-" + nonce);
        if (!owned(realm)) return;
        fresh.getContext().setRealm(realm);
        stage = Stage.USER;
        UserModel user = fresh.users().getUserById(realm, change.subject);
        if (user == null || !change.subject.equals(user.getId()) || !user.isEmailVerified()
                || !change.updated.equals(user.getEmail())
                || user.getFirstAttribute(UserModel.EMAIL_PENDING) != null) return;
        stage = Stage.SMTP;
        var smtp = Map.copyOf(realm.getSmtpConfig());
        if (!captureOnly(smtp)) return;
        try {
            stage = Stage.SEND;
            fresh.getProvider(EmailSenderProvider.class).send(smtp, change.previous,
                    "FinCopilot security notice",
                    "Your FinCopilot email address changed. If this was unexpected, contact support.",
                    null);
            stage = Stage.SENT;
        } catch (EmailException unavailable) {
            // The harness checks the private inbox, never an attempted-send flag.
        }
    }
}
