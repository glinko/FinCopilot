package cv.rootnode.fincopilot;

import org.keycloak.broker.oidc.OAuth2IdentityProviderConfig;
import org.keycloak.broker.provider.AbstractIdentityProviderFactory;
import org.keycloak.common.Version;
import org.keycloak.models.IdentityProviderModel;
import org.keycloak.models.KeycloakSession;

/** Private issuer only. Never use the hosted Facebook factory or its endpoints here. */
public final class OwnedFacebookFactory extends AbstractIdentityProviderFactory<OwnedFacebookProvider> {
    static final String CLIENT = "owned-facebook";
    static final String INTERNAL = "http://social:8888/owned-facebook/";
    static final String PUBLIC = "http://localhost:18080/";

    @Override public String getId() { return "fincopilot-facebook"; }
    @Override public String getName() { return "Owned synthetic Facebook"; }
    @Override public OAuth2IdentityProviderConfig createConfig() { return new OAuth2IdentityProviderConfig(); }

    @Override public OwnedFacebookProvider create(KeycloakSession session, IdentityProviderModel model) {
        String run = System.getenv("KC_SPI_AUTHENTICATOR__FINCOPILOT_BROKER__INSTANCE_ID");
        var realm = session.getContext().getRealm();
        var config = new OAuth2IdentityProviderConfig(model);
        if (!"26.8.2".equals(Version.VERSION) || run == null || !run.matches("[0-9a-f]{32}")
                || !"synthetic-owned".equals(System.getenv("KC_SPI_AUTHENTICATOR__FINCOPILOT_BROKER__ENVIRONMENT"))
                || realm == null || !("fc-" + run).equals(realm.getId())
                || !"fincopilot-dev".equals(realm.getName())
                || !run.equals(realm.getAttribute("fincopilot.capture.instance"))
                || !run.equals(realm.getAttribute("fincopilot.broker.instance"))
                || !"facebook".equals(System.getenv("FC_SOCIAL_PROVIDER"))
                || !CLIENT.equals(realm.getAttribute("fincopilot.broker.alias"))
                || !getId().equals(model.getProviderId()) || !CLIENT.equals(model.getAlias())
                || !model.isEnabled() || !Boolean.FALSE.equals(model.isTrustEmail())
                || !Boolean.FALSE.equals(model.isStoreToken())
                || !Boolean.FALSE.equals(model.isAddReadTokenRoleOnCreate())
                || !CLIENT.equals(config.getClientId()) || config.getClientSecret() == null
                || !config.getClientSecret().matches("[A-Za-z0-9_-]{32,128}")
                || !"client_secret_basic".equals(config.getClientAuthMethod())
                || !"email".equals(config.getDefaultScope())
                || !config.isPkceEnabled() || !"S256".equals(config.getPkceMethod())
                || !(PUBLIC + CLIENT + "/authorize").equals(config.getAuthorizationUrl())
                || !(INTERNAL + "token").equals(config.getTokenUrl()))
            throw new IllegalStateException("Owned Facebook provider unavailable");
        return new OwnedFacebookProvider(session, config);
    }
}
