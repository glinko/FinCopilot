package cv.rootnode.fincopilot;

import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import org.keycloak.Config;
import org.keycloak.common.Version;
import org.keycloak.events.EventListenerProvider;
import org.keycloak.events.EventListenerProviderFactory;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakSessionFactory;
import org.keycloak.provider.ServerInfoAwareProviderFactory;

/** Installed only in the explicitly owned synthetic issuer image. */
public final class OwnedRevocationFactory implements EventListenerProviderFactory, ServerInfoAwareProviderFactory {
    public static final String ID = "fincopilot-credential-revocation";
    public static final String POLICY_VERSION = "owned-credential-revocation-v1";
    public static final String FAULT_ATTRIBUTE = "fincopilot.capture.revocationFault";
    private final FaultCounters counters = new FaultCounters();
    private String nonce;
    private String realmId;

    @Override public void init(Config.Scope config) {
        String candidate = config.get("instance-id");
        String realm = config.get("realm-id");
        if (!"26.8.2".equals(Version.VERSION)
                || !"synthetic-owned".equals(config.get("environment"))
                || candidate == null || !candidate.matches("[0-9a-f]{32}")
                || realm == null || realm.length() > 36
                || !("fc-" + candidate).equals(realm)) {
            throw new IllegalStateException("Owned revocation configuration unavailable");
        }
        nonce = candidate;
        realmId = realm;
    }

    @Override public EventListenerProvider create(KeycloakSession session) {
        if (nonce == null || realmId == null) {
            throw new IllegalStateException("Owned revocation configuration unavailable");
        }
        return new OwnedRevocationListener(session, realmId, nonce, counters);
    }

    @Override public Map<String, String> getOperationalInfo() {
        return Map.of("policy_version", POLICY_VERSION,
                "before_remove_faults", Integer.toString(counters.before.get()),
                "after_remove_faults", Integer.toString(counters.after.get()));
    }

    static final class FaultCounters {
        private final AtomicInteger before = new AtomicInteger();
        private final AtomicInteger after = new AtomicInteger();

        void reached(boolean beforeRemoval) {
            (beforeRemoval ? before : after).updateAndGet(value -> Math.min(32, value + 1));
        }
    }

    // Global only inside the opt-in image: changing realm.eventsListeners cannot disable it.
    @Override public boolean isGlobal() { return true; }
    @Override public String getId() { return ID; }
    @Override public void postInit(KeycloakSessionFactory factory) {}
    @Override public void close() {}
}
