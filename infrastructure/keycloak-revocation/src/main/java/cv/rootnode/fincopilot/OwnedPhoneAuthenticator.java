package cv.rootnode.fincopilot;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.Base64;
import java.util.Set;
import java.util.UUID;
import org.keycloak.authentication.AuthenticationFlowContext;
import org.keycloak.authentication.AuthenticationFlowError;
import org.keycloak.authentication.Authenticator;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.RealmModel;
import org.keycloak.models.UserCredentialModel;
import org.keycloak.models.UserModel;
import org.keycloak.sessions.AuthenticationSessionModel;

/** Browser-only execution. Only an issuer-verified login or signup calls success(). */
final class OwnedPhoneAuthenticator implements Authenticator {
    private static final SecureRandom RANDOM = new SecureRandom();
    private static final String PREFIX = "fc.auth.";
    private static final Set<String> PURPOSES = Set.of("signup", "login", "change", "recovery");
    private static final Set<String> NOTES = Set.of("step", "purpose", "handle", "user", "digest", "deadline");
    private final OwnedPhoneService service;

    OwnedPhoneAuthenticator(OwnedPhoneService service) { this.service = service; }

    private static void check(boolean valid) {
        if (!valid) throw new IllegalStateException("Owned phone verification unavailable");
    }

    private static String randomKey() {
        byte[] bytes = new byte[32];
        RANDOM.nextBytes(bytes);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
    }

    private static byte[] digest(String key) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(key.getBytes(StandardCharsets.US_ASCII));
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException("Owned phone verification unavailable");
        }
    }

    private static void clear(AuthenticationSessionModel auth) {
        for (String name : NOTES) auth.removeAuthNote(PREFIX + name);
    }

    private static String field(AuthenticationFlowContext c, String name, int max) {
        var values = c.getHttpRequest().getDecodedFormParameters().get(name);
        check(values != null && values.size() == 1 && values.get(0) != null
                && !values.get(0).isEmpty() && values.get(0).length() <= max);
        return values.get(0);
    }

    // Invalid or duplicate submitted credentials still spend one attempt.
    private static String attempted(AuthenticationFlowContext c, String name, int max) {
        var values = c.getHttpRequest().getDecodedFormParameters().get(name);
        if (values == null || values.size() != 1 || values.get(0) == null
                || values.get(0).length() > max) return null;
        return values.get(0);
    }

    private void guard(AuthenticationFlowContext c) {
        check(service != null && c.getAuthenticationSession() != null
                && "fincopilot-bff".equals(c.getAuthenticationSession().getClient().getClientId()));
        service.requireOwned(c);
    }

    private static void show(AuthenticationFlowContext c, String step, boolean error, String key) {
        var auth = c.getAuthenticationSession();
        auth.setAuthNote(PREFIX + "step", step);
        var form = c.form().setAttribute("fcStep", step).setAttribute("fcError", error);
        if (key != null) {
            form.setAttribute("fcRecoveryKey", key);
            form.setAttribute("fcNewPassword", !"change".equals(auth.getAuthNote(PREFIX + "purpose")));
        }
        c.forceChallenge(form.createForm("owned-phone.ftl"));
    }

    @Override public void authenticate(AuthenticationFlowContext c) {
        try {
            guard(c);
            clear(c.getAuthenticationSession());
            show(c, "start", false, null);
        } catch (RuntimeException unavailable) {
            c.failure(AuthenticationFlowError.INTERNAL_ERROR);
        }
    }

    @Override public void action(AuthenticationFlowContext c) {
        try {
            guard(c);
            var auth = c.getAuthenticationSession();
            String step = auth.getAuthNote(PREFIX + "step");
            if ("start".equals(step)) {
                begin(c, auth);
                return;
            }
            String purpose = auth.getAuthNote(PREFIX + "purpose");
            String handle = auth.getAuthNote(PREFIX + "handle");
            check(PURPOSES.contains(purpose) && handle != null);
            if ("code".equals(step)) verify(c, auth, purpose, handle);
            else if ("confirm".equals(step)) confirm(c, auth, purpose, handle);
            else throw new IllegalStateException();
        } catch (RuntimeException unavailable) {
            // Only fixed class labels and source lines, never exception text or inputs.
            for (var frame : unavailable.getStackTrace()) {
                if (frame.getClassName().equals(OwnedPhoneService.class.getName())
                        || frame.getClassName().equals(OwnedPhoneAuthenticator.class.getName())
                        || frame.getClassName().equals(OwnedRevocationListener.class.getName())) {
                    System.err.println("PHONE_STAGE " + frame.getFileName() + " " + frame.getLineNumber());
                }
            }
            // Never commit a partially enrolled user, credential or contact.
            c.getSession().getTransactionManager().setRollbackOnly();
            c.failure(AuthenticationFlowError.INTERNAL_ERROR);
        }
    }

    private void begin(AuthenticationFlowContext c, AuthenticationSessionModel auth) {
        clear(auth);
        String purpose = field(c, "purpose", 16);
        check(PURPOSES.contains(purpose));
        String handle;
        try {
            String phone = field(c, "phone", 16);
            String target = purpose.equals("change") ? field(c, "replacement", 16) : phone;
            check(!purpose.equals("change") || !phone.equals(target));
            UserModel user = service.find(c, phone);
            service.prove(c, phone, user, attempted(c, "password", 128),
                    attempted(c, "recovery", 43), purpose);
            handle = service.issue(c, purpose, phone, target, user);
            check(handle != null && !handle.isEmpty());
        } catch (RuntimeException denied) {
            // No account-existence distinction in the browser. No authority can
            // be minted from a random handle absent from the issuer registry.
            handle = randomKey();
        }
        auth.setAuthNote(PREFIX + "purpose", purpose);
        auth.setAuthNote(PREFIX + "handle", handle);
        show(c, "code", false, null);
    }

    private void verify(AuthenticationFlowContext c, AuthenticationSessionModel auth,
                        String purpose, String handle) {
        UserModel user;
        try {
            user = service.consume(c, purpose, handle, attempted(c, "code", 6));
            check(purpose.equals("signup") ? user == null : user != null && user.isEnabled());
        } catch (RuntimeException denied) {
            show(c, "code", true, null);
            return;
        }
        if (purpose.equals("login")) {
            service.finish(c, purpose, handle, user, null);
            clear(auth);
            c.setUser(user);
            c.success();
            return;
        }
        String key = randomKey();
        if (user != null) auth.setAuthNote(PREFIX + "user", user.getId());
        auth.setAuthNote(PREFIX + "digest", Base64.getEncoder().encodeToString(digest(key)));
        auth.setAuthNote(PREFIX + "deadline", Long.toString(Instant.now().getEpochSecond() + 300));
        show(c, "confirm", false, key);
    }

    private void confirm(AuthenticationFlowContext c, AuthenticationSessionModel auth,
                         String purpose, String handle) {
        String key;
        String password = null;
        try {
            check(!purpose.equals("login") && Instant.now().getEpochSecond()
                    < Long.parseLong(auth.getAuthNote(PREFIX + "deadline")));
            key = field(c, "confirmKey", 43);
            check(key.matches("[A-Za-z0-9_-]{43}") && MessageDigest.isEqual(digest(key),
                    Base64.getDecoder().decode(auth.getAuthNote(PREFIX + "digest"))));
            if (!purpose.equals("change")) {
                password = field(c, "newPassword", 128);
                check(password.length() >= 12);
            }
        } catch (RuntimeException denied) {
            clear(auth);
            show(c, "start", true, null);
            return;
        }

        boolean signup = purpose.equals("signup");
        UserModel user;
        if (signup) {
            user = c.getSession().users().addUser(c.getRealm(), "owned-" + UUID.randomUUID());
            user.setEnabled(true);
        } else {
            user = c.getSession().users().getUserById(c.getRealm(), auth.getAuthNote(PREFIX + "user"));
            check(user != null && user.isEnabled());
        }
        if (password != null) {
            check(user.credentialManager().updateCredential(UserCredentialModel.password(password)));
        }
        service.finish(c, purpose, handle, user, key);
        clear(auth);
        if (signup) {
            c.setUser(user);
            c.success();
        } else {
            // An old browser never continues directly into a new authorized session.
            show(c, "changed", false, null);
        }
    }

    @Override public boolean requiresUser() { return false; }
    @Override public boolean configuredFor(KeycloakSession session, RealmModel realm, UserModel user) {
        return service != null;
    }
    @Override public void setRequiredActions(KeycloakSession session, RealmModel realm, UserModel user) {}
    @Override public void close() {}
}
