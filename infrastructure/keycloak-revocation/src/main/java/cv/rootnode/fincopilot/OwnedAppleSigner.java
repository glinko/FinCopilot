package cv.rootnode.fincopilot;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.Signature;
import java.security.spec.ECGenParameterSpec;
import java.time.Clock;
import java.util.Base64;
import java.util.UUID;

/** One private signing key per disposable issuer lifetime. It is never serialized. */
final class OwnedAppleSigner implements AutoCloseable {
    private static final Base64.Encoder URL = Base64.getUrlEncoder().withoutPadding();
    private final Clock clock;
    private final String kid = randomId();
    private KeyPair key;

    OwnedAppleSigner(Clock clock) {
        this.clock = clock;
        try {
            var generator = KeyPairGenerator.getInstance("EC");
            generator.initialize(new ECGenParameterSpec("secp256r1"));
            key = generator.generateKeyPair();
        } catch (GeneralSecurityException unavailable) {
            throw new IllegalStateException("Owned Apple signer unavailable");
        }
    }

    private static String randomId() { return UUID.randomUUID().toString().replace("-", ""); }

    String kid() { return kid; }

    private KeyPair active() {
        if (key == null) throw new IllegalStateException("Owned Apple signer unavailable");
        return key;
    }

    synchronized String publicKey() {
        return Base64.getEncoder().encodeToString(active().getPublic().getEncoded());
    }

    private static String encoded(String text) {
        return URL.encodeToString(text.getBytes(StandardCharsets.US_ASCII));
    }

    synchronized String assertion() {
        long now = clock.instant().getEpochSecond();
        String header = encoded("{\"alg\":\"ES256\",\"typ\":\"JWT\",\"kid\":\"" + kid + "\"}");
        String payload = encoded("{\"iss\":\"TESTTEAM01\",\"sub\":\"" + OwnedAppleFactory.CLIENT
                + "\",\"aud\":\"" + OwnedAppleFactory.ISSUER + "\",\"iat\":" + now
                + ",\"exp\":" + (now + 60) + ",\"jti\":\"" + randomId() + "\"}");
        String input = header + "." + payload;
        try {
            var signature = Signature.getInstance("SHA256withECDSAinP1363Format");
            signature.initSign(active().getPrivate());
            signature.update(input.getBytes(StandardCharsets.US_ASCII));
            return input + "." + URL.encodeToString(signature.sign());
        } catch (GeneralSecurityException unavailable) {
            throw new IllegalStateException("Owned Apple signer unavailable");
        }
    }

    @Override public synchronized void close() { key = null; }
}
