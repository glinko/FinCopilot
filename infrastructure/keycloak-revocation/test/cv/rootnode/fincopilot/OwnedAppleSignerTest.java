package cv.rootnode.fincopilot;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.security.KeyFactory;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Base64;

/** Exercise the ephemeral signer against the issuer image's JCA implementation. */
public final class OwnedAppleSignerTest {
    private static boolean verifies(String assertion, String publicKey, long now) throws Exception {
        String[] parts = assertion.split("\\.", -1);
        assert parts.length == 3;
        var decoder = Base64.getUrlDecoder();
        var json = new ObjectMapper();
        var header = json.readTree(decoder.decode(parts[0]));
        var claims = json.readTree(decoder.decode(parts[1]));
        assert "ES256".equals(header.path("alg").textValue());
        assert header.path("kid").textValue().matches("[0-9a-f]{32}");
        assert "TESTTEAM01".equals(claims.path("iss").textValue());
        assert "https://apple.invalid".equals(claims.path("aud").textValue());
        assert "owned-apple".equals(claims.path("sub").textValue());
        assert claims.get("exp").longValue() - claims.get("iat").longValue() == 60;
        var signature = Signature.getInstance("SHA256withECDSAinP1363Format");
        signature.initVerify(KeyFactory.getInstance("EC").generatePublic(
                new X509EncodedKeySpec(Base64.getDecoder().decode(publicKey))));
        signature.update((parts[0] + "." + parts[1]).getBytes(StandardCharsets.US_ASCII));
        return signature.verify(decoder.decode(parts[2]))
                && now >= claims.get("iat").longValue() && now < claims.get("exp").longValue();
    }

    public static void main(String[] args) throws Exception {
        long now = 1800000000L;
        Clock clock = Clock.fixed(Instant.ofEpochSecond(now), ZoneOffset.UTC);
        var old = new OwnedAppleSigner(clock);
        String token = old.assertion();
        String key = old.publicKey();
        assert verifies(token, key, now);
        assert verifies(token, key, now + 59);
        assert !verifies(token, key, now + 60);
        assert !verifies(token, key, now - 1);
        old.close();
        try {
            old.assertion();
            throw new AssertionError("Closed signer unexpectedly available");
        } catch (IllegalStateException expected) {
            // No fallback signing key after shutdown.
        }
        try (var next = new OwnedAppleSigner(clock)) {
            assert !old.kid().equals(next.kid());
            assert !verifies(token, next.publicKey(), now);
            assert !verifies(next.assertion(), key, now);
            assert verifies(next.assertion(), next.publicKey(), now);
        }
    }
}
