package cv.rootnode.fincopilot;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.ws.rs.core.UriBuilder;
import java.io.IOException;
import java.time.Instant;
import org.apache.http.client.config.RequestConfig;
import org.keycloak.broker.oidc.AbstractOAuth2IdentityProvider;
import org.keycloak.broker.oidc.OAuth2IdentityProviderConfig;
import org.keycloak.broker.provider.AuthenticationRequest;
import org.keycloak.broker.provider.BrokeredIdentityContext;
import org.keycloak.broker.provider.IdentityBrokerException;
import org.keycloak.http.simple.SimpleHttp;
import org.keycloak.models.KeycloakSession;

/** OAuth code flow for the disposable private carrier, never the public Graph API. */
public final class OwnedFacebookProvider extends AbstractOAuth2IdentityProvider<OAuth2IdentityProviderConfig> {
    private static final ObjectMapper JSON = new ObjectMapper()
            .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    private static final RequestConfig PRIVATE = RequestConfig.custom()
            .setRedirectsEnabled(false).setConnectTimeout(3000)
            .setSocketTimeout(3000).setConnectionRequestTimeout(3000).build();

    OwnedFacebookProvider(KeycloakSession session, OAuth2IdentityProviderConfig config) {
        super(session, config);
    }

    @Override protected String getDefaultScopes() { return "email"; }

    @Override protected UriBuilder createAuthorizationUrl(AuthenticationRequest request) {
        check((OwnedFacebookFactory.PUBLIC + "realms/fincopilot-dev/broker/owned-facebook/endpoint")
                .equals(request.getRedirectUri())
                && "fincopilot-bff".equals(request.getAuthenticationSession().getClient().getClientId()));
        // Retain Keycloak's state and S256 notes. The fixture always requests fresh proof.
        return super.createAuthorizationUrl(request).replaceQueryParam("prompt", (Object[]) null);
    }

    private static void check(boolean valid) {
        if (!valid) throw new IdentityBrokerException("Owned Facebook identity unavailable");
    }

    private JsonNode post(String path, String token) throws IOException {
        try (var response = SimpleHttp.create(session).withRequestConfig(PRIVATE)
                .withMaxConsumedResponseSize(4096).withObjectMapper(JSON)
                .doPost(OwnedFacebookFactory.INTERNAL + path)
                .authBasic(getConfig().getClientId(), getConfig().getClientSecret())
                .param("token", token).acceptJson().asResponse()) {
            check(response.getStatus() == 200);
            JsonNode body = response.asJson();
            check(body != null && body.isObject() && !body.has("error"));
            return body;
        }
    }

    // The default implementation copies the upstream bearer into session notes.
    // Return only the exact app-scoped identifier, even for an email collision.
    @Override public BrokeredIdentityContext getFederatedIdentity(String response) {
        try {
            check(response != null && response.length() <= 4096);
            JsonNode grant = JSON.readTree(response);
            String token = grant.path("access_token").textValue();
            check(!grant.has("error") && "bearer".equals(grant.path("token_type").textValue())
                    && token != null && token.matches("[A-Za-z0-9_-]{43}"));
            JsonNode data = post("inspect", token).path("data");
            String subject = data.path("user_id").textValue();
            JsonNode expires = data.path("expires_at");
            check(data.path("is_valid").isBoolean() && data.path("is_valid").booleanValue()
                    && "USER".equals(data.path("type").textValue())
                    && OwnedFacebookFactory.CLIENT.equals(data.path("app_id").textValue())
                    && subject != null && subject.matches("[A-Za-z0-9_-]{1,255}")
                    && expires.isIntegralNumber() && expires.canConvertToLong()
                    && expires.longValue() > Instant.now().getEpochSecond());
            JsonNode scopes = data.path("scopes");
            check(scopes.isArray() && scopes.size() >= 1 && scopes.size() <= 2);
            boolean profile = false;
            for (JsonNode scope : scopes) {
                if ("public_profile".equals(scope.textValue())) {
                    check(!profile);
                    profile = true;
                } else check("email".equals(scope.textValue()));
            }
            check(profile);
            JsonNode user = post("me", token);
            check(subject.equals(user.path("id").textValue())
                    && expires.longValue() > Instant.now().getEpochSecond());
            var identity = new BrokeredIdentityContext(subject, getConfig());
            identity.setUsername(subject);
            identity.setIdp(this);
            return identity;
        } catch (IOException | RuntimeException denied) {
            // Never propagate transport or parsing details containing response data.
            throw new IdentityBrokerException("Owned Facebook identity unavailable");
        }
    }
}
