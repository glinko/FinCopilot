package cv.rootnode.fincopilot;

import java.time.Clock;
import org.keycloak.broker.oidc.OIDCIdentityProviderConfig;
import org.keycloak.broker.provider.AbstractIdentityProviderFactory;
import org.keycloak.common.Version;
import org.keycloak.models.IdentityProviderModel;
import org.keycloak.models.KeycloakSession;

/** Inert outside the one disposable synthetic Apple realm. */
public final class OwnedAppleFactory extends AbstractIdentityProviderFactory<OwnedAppleProvider> {
    static final String ID = "fincopilot-apple";
    static final String CLIENT = "owned-apple";
    static final String ISSUER = "https://apple.invalid";
    static final String INTERNAL = "http://social:8888/owned-apple/";
    static final String CALLBACK = "http://localhost:18080/realms/fincopilot-dev/broker/owned-apple/endpoint";
    private OwnedAppleSigner signer;
    private boolean closed;

    @Override public String getId() { return ID; }
    @Override public String getName() { return "Owned synthetic Apple"; }
    @Override public OIDCIdentityProviderConfig createConfig() { return new OIDCIdentityProviderConfig(); }

    static boolean pinned(IdentityProviderModel model) {
        var cfg = model.getConfig();
        return ID.equals(model.getProviderId()) && CLIENT.equals(model.getAlias()) && model.isEnabled()
                && Boolean.FALSE.equals(model.isTrustEmail())
                && Boolean.FALSE.equals(model.isStoreToken())
                && Boolean.FALSE.equals(model.isAddReadTokenRoleOnCreate())
                && CLIENT.equals(cfg.get("clientId")) && ISSUER.equals(cfg.get("issuer"))
                && cfg.getOrDefault("clientSecret", "").matches("[A-Za-z0-9_-]{32,128}")
                && "client_secret_basic".equals(cfg.get("clientAuthMethod"))
                && "http://localhost:18080/owned-apple/authorize".equals(cfg.get("authorizationUrl"))
                && (INTERNAL + "token").equals(cfg.get("tokenUrl"))
                && (INTERNAL + "certs").equals(cfg.get("jwksUrl"))
                && "true".equals(cfg.get("validateSignature"))
                && "true".equals(cfg.get("useJwksUrl"))
                && "false".equals(cfg.get("disableNonce"))
                && "true".equals(cfg.get("disableUserInfo"))
                && "true".equals(cfg.get("pkceEnabled"))
                && "S256".equals(cfg.get("pkceMethod"))
                && "false".equals(cfg.get("storeTokenInSession"))
                && "false".equals(cfg.get("sendIdTokenOnLogout"))
                && "openid email".equals(cfg.get("defaultScope"))
                && "login".equals(cfg.get("prompt"));
    }

    @Override public synchronized OwnedAppleProvider create(KeycloakSession session, IdentityProviderModel model) {
        String run = System.getenv("KC_SPI_AUTHENTICATOR__FINCOPILOT_BROKER__INSTANCE_ID");
        var realm = session.getContext().getRealm();
        if (closed || !"26.8.2".equals(Version.VERSION) || run == null || !run.matches("[0-9a-f]{32}")
                || !"synthetic-owned".equals(System.getenv("KC_SPI_AUTHENTICATOR__FINCOPILOT_BROKER__ENVIRONMENT"))
                || !"apple".equals(System.getenv("FC_SOCIAL_PROVIDER"))
                || realm == null || !("fc-" + run).equals(realm.getId())
                || !"fincopilot-dev".equals(realm.getName())
                || !run.equals(realm.getAttribute("fincopilot.capture.instance"))
                || !run.equals(realm.getAttribute("fincopilot.broker.instance"))
                || !CLIENT.equals(realm.getAttribute("fincopilot.broker.alias"))
                || !pinned(model))
            throw new IllegalStateException("Owned Apple provider unavailable");
        if (signer == null) signer = new OwnedAppleSigner(Clock.systemUTC());
        return new OwnedAppleProvider(session, new OIDCIdentityProviderConfig(model), signer);
    }

    @Override public synchronized void close() {
        closed = true;
        if (signer != null) signer.close();
    }
}
