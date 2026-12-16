package cv.rootnode.fincopilot;

import java.util.List;
import org.keycloak.Config;
import org.keycloak.authentication.Authenticator;
import org.keycloak.authentication.AuthenticatorFactory;
import org.keycloak.models.AuthenticationExecutionModel;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakSessionFactory;
import org.keycloak.provider.ProviderConfigProperty;

/** Inert unless explicitly configured for the disposable broker run. */
public final class OwnedBrokerFactory implements AuthenticatorFactory {
    private volatile OwnedBrokerAuthenticator authenticator = new OwnedBrokerAuthenticator(null);

    @Override public void init(Config.Scope config) {
        String instance = config.get("instance-id");
        if (instance == null) return;
        if (!instance.matches("[0-9a-f]{32}") || !"synthetic-owned".equals(config.get("environment")))
            throw new IllegalStateException("Invalid owned broker configuration");
        authenticator = new OwnedBrokerAuthenticator(new OwnedBrokerService(config));
    }

    @Override public Authenticator create(KeycloakSession session) { return authenticator; }
    @Override public String getId() { return "fincopilot-broker"; }
    @Override public String getDisplayType() { return "Owned synthetic broker"; }
    @Override public String getHelpText() { return "Disposable internal identity verification only."; }
    @Override public String getReferenceCategory() { return null; }
    @Override public boolean isConfigurable() { return false; }
    @Override public boolean isUserSetupAllowed() { return false; }
    @Override public AuthenticationExecutionModel.Requirement[] getRequirementChoices() {
        return new AuthenticationExecutionModel.Requirement[] {
            AuthenticationExecutionModel.Requirement.REQUIRED
        };
    }
    @Override public List<ProviderConfigProperty> getConfigProperties() { return List.of(); }
    @Override public void postInit(KeycloakSessionFactory factory) {}
    @Override public void close() { authenticator.dispose(); }
}
