package cv.rootnode.fincopilot;

import org.keycloak.Config;
import org.keycloak.common.Version;
import org.keycloak.events.EventListenerProvider;
import org.keycloak.events.EventListenerProviderFactory;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakSessionFactory;

/** Installed only in the explicitly owned synthetic issuer image. */
public final class OwnedRevocationFactory implements EventListenerProviderFactory {
    public static final String ID = "fincopilot-credential-revocation";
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
        return new OwnedRevocationListener(session, realmId, nonce);
    }

    // Global only inside the opt-in image: changing realm.eventsListeners cannot disable it.
    @Override public boolean isGlobal() { return true; }
    @Override public String getId() { return ID; }
    @Override public void postInit(KeycloakSessionFactory factory) {}
    @Override public void close() {}
}
