package cv.rootnode.fincopilot;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.ws.rs.core.UriBuilder;
import java.io.IOException;
import java.time.Instant;
import java.util.Base64;
import org.apache.http.client.config.RequestConfig;
import org.keycloak.broker.oidc.OIDCIdentityProvider;
import org.keycloak.broker.oidc.OIDCIdentityProviderConfig;
import org.keycloak.broker.provider.AuthenticationRequest;
import org.keycloak.broker.provider.BrokeredIdentityContext;
import org.keycloak.broker.provider.IdentityBrokerException;
import org.keycloak.http.simple.SimpleHttp;
import org.keycloak.http.simple.SimpleHttpRequest;
import org.keycloak.models.KeycloakSession;
import org.keycloak.representations.AccessTokenResponse;
import org.keycloak.representations.JsonWebToken;
import org.keycloak.sessions.AuthenticationSessionModel;

/** The private bridge handles the cross-site POST. Keycloak sees only a one-use handle. */
public final class OwnedAppleProvider extends OIDCIdentityProvider {
    private static final ObjectMapper JSON = new ObjectMapper()
            .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    private static final RequestConfig PRIVATE = RequestConfig.custom()
            .setRedirectsEnabled(false).setConnectTimeout(3000)
            .setSocketTimeout(3000).setConnectionRequestTimeout(3000).build();
    private final OwnedAppleSigner signer;

    OwnedAppleProvider(KeycloakSession session, OIDCIdentityProviderConfig config, OwnedAppleSigner signer) {
        super(session, config);
        this.signer = signer;
    }

    private static IdentityBrokerException denied() {
        return new IdentityBrokerException("Owned Apple identity unavailable");
    }

    @Override protected UriBuilder createAuthorizationUrl(AuthenticationRequest request) {
        if (!OwnedAppleFactory.CALLBACK.equals(request.getRedirectUri())
                || !"fincopilot-bff".equals(request.getAuthenticationSession().getClient().getClientId()))
            throw denied();
        // An identical registration is idempotent. Never transmit the private key.
        try (var result = SimpleHttp.create(session).withRequestConfig(PRIVATE)
                .withMaxConsumedResponseSize(1024).withObjectMapper(JSON)
                .doPost(OwnedAppleFactory.INTERNAL + "register")
                .authBasic(OwnedAppleFactory.CLIENT, getConfig().getClientSecret())
                .param("kid", signer.kid()).param("public_key", signer.publicKey())
                .acceptJson().asResponse()) {
            if (result.getStatus() != 200) throw denied();
            JsonNode body = result.asJson();
            if (!body.isObject() || body.size() != 0) throw denied();
        } catch (IOException | RuntimeException unavailable) {
            throw denied();
        }
        return super.createAuthorizationUrl(request);
    }

    @Override public SimpleHttpRequest authenticateTokenRequest(SimpleHttpRequest request) {
        if (!(OwnedAppleFactory.INTERNAL + "token").equals(request.getUrl())
                || !OwnedAppleFactory.CALLBACK.equals(request.getParam("redirect_uri"))
                || !"authorization_code".equals(request.getParam("grant_type"))
                || request.getParam("code_verifier") == null)
            throw denied();
        return super.authenticateTokenRequest(request).param("apple_assertion", signer.assertion());
    }

    @Override public BrokeredIdentityContext getFederatedIdentity(String response) {
        try {
            if (response == null || response.length() > 16384) throw denied();
            JsonNode grant = JSON.readTree(response);
            if (grant.has("error") || !grant.path("id_token").isTextual()) throw denied();
            String[] jwt = grant.get("id_token").textValue().split("\\.", -1);
            if (jwt.length != 3) throw denied();
            JsonNode header = JSON.readTree(Base64.getUrlDecoder().decode(jwt[0]));
            JsonNode claims = JSON.readTree(Base64.getUrlDecoder().decode(jwt[1]));
            long now = Instant.now().getEpochSecond();
            if (!"RS256".equals(header.path("alg").textValue())
                    || !header.path("kid").isTextual() || header.get("kid").textValue().isBlank()
                    || !OwnedAppleFactory.ISSUER.equals(claims.path("iss").textValue())
                    || !OwnedAppleFactory.CLIENT.equals(claims.path("aud").textValue())
                    || !claims.path("sub").isTextual() || !claims.get("sub").textValue().matches("[!-~]{1,255}")
                    || !claims.path("nonce").isTextual() || claims.get("nonce").textValue().isBlank()
                    || !claims.path("iat").isIntegralNumber() || !claims.get("iat").canConvertToLong()
                    || !claims.path("exp").isIntegralNumber() || !claims.get("exp").canConvertToLong()
                    || claims.get("iat").longValue() > now || claims.get("exp").longValue() <= now)
                throw denied();
            // These shape checks are additional. The native flow still verifies
            // signature, issuer, audience, time and the original broker nonce.
            return super.getFederatedIdentity(response);
        } catch (IOException | RuntimeException unavailable) {
            throw denied();
        }
    }

    @Override protected BrokeredIdentityContext extractIdentity(
            AccessTokenResponse response, String accessToken, JsonWebToken verified) {
        if (response == null || verified == null || session.getContext().getAuthenticationSession() == null)
            throw denied();
        String subject = verified.getSubject();
        var identity = new BrokeredIdentityContext(subject, getConfig());
        identity.setUsername(subject);
        identity.setBrokerUserId(OwnedAppleFactory.CLIENT + "." + subject);
        return identity;
    }

    @Override public void authenticationFinished(AuthenticationSessionModel auth, BrokeredIdentityContext context) {
        // No access, refresh or ID token goes into the local user session.
    }

    @Override protected boolean supportsExternalExchange() { return false; }
}
