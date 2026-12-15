package cv.rootnode.fincopilot;

import java.util.List;
import org.keycloak.Config;
import org.keycloak.authentication.Authenticator;
import org.keycloak.authentication.AuthenticatorFactory;
import org.keycloak.models.AuthenticationExecutionModel;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.KeycloakSessionFactory;
import org.keycloak.provider.ProviderConfigProperty;

/** One verifier per owned JVM. Merely installing the jar enables no phone flow. */
public final class OwnedPhoneFactory implements AuthenticatorFactory {
    private volatile OwnedPhoneService service;

    @Override public void init(Config.Scope config) {
        String id = config.get("instance-id");
        if (id == null) return;
        if (!id.matches("[0-9a-f]{32}")) throw new IllegalStateException("Invalid owned issuer");
        service = new OwnedPhoneService(config);
    }

    @Override public Authenticator create(KeycloakSession session) {
        return new OwnedPhoneAuthenticator(service);
    }
    @Override public String getId() { return "fincopilot-phone"; }
    @Override public String getDisplayType() { return "Owned synthetic phone"; }
    @Override public String getHelpText() { return "Disposable issuer and private capture only."; }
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
    @Override public void close() { if (service != null) service.close(); service = null; }
}
