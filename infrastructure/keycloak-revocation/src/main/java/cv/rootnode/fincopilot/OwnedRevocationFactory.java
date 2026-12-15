package cv.rootnode.fincopilot;

import java.util.Map;
import java.util.Locale;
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
        String overlap = config.get("refresh-overlap");
        if (overlap != null) {
            if (!candidate.equals(overlap)) throw new IllegalStateException("Invalid overlap fixture");
            counters.overlap = new OwnedRefreshOverlap();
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
        FailureDiagnostic failure = counters.diagnostic();
        var info = Map.of("policy_version", POLICY_VERSION,
                "before_remove_faults", Integer.toString(counters.before.get()),
                "after_remove_faults", Integer.toString(counters.after.get()),
                "failure_stage", failure.stage().name().toLowerCase(Locale.ROOT),
                "failure_count", Integer.toString(failure.count()));
        if (counters.overlap == null) return info;
        var withOverlap = new java.util.HashMap<>(info);
        withOverlap.put("refresh_overlap", counters.overlap.stage());
        return Map.copyOf(withOverlap);
    }

    enum FailureStage {
        NONE, EVENT_OWNERSHIP, EVENT_SETUP, EVENT_POLICY, EVENT_SESSIONS,
        EVENT_ENLIST, EVENT_REMOVE, EVENT_AUTH_NOTE, PREPARE_OWNERSHIP,
        PREPARE_POLICY, PREPARE_ROOTS, INTENTIONAL_BEFORE_REMOVE, INTENTIONAL_AFTER_REMOVE
    }

    record FailureDiagnostic(FailureStage stage, int count) {}

    static final class FaultCounters {
        private volatile OwnedRefreshOverlap overlap;
        OwnedRefreshOverlap overlap() { return overlap; }
        private final AtomicInteger before = new AtomicInteger();
        private final AtomicInteger after = new AtomicInteger();
        private FailureStage failureStage = FailureStage.NONE;
        private int failures;

        void reached(boolean beforeRemoval) {
            (beforeRemoval ? before : after).updateAndGet(value -> Math.min(32, value + 1));
        }

        synchronized void failed(FailureStage stage) {
            failureStage = stage;
            failures = Math.min(32, failures + 1);
        }

        synchronized FailureDiagnostic diagnostic() {
            return new FailureDiagnostic(failureStage, failures);
        }
    }

    // Global only inside the opt-in image: changing realm.eventsListeners cannot disable it.
    @Override public boolean isGlobal() { return true; }
    @Override public String getId() { return ID; }
    @Override public void postInit(KeycloakSessionFactory factory) {}
    @Override public void close() {}
}
