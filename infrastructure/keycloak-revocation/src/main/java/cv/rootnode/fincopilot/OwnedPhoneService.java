package cv.rootnode.fincopilot;

import java.net.HttpURLConnection;
import java.net.Proxy;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.keycloak.Config;
import org.keycloak.authentication.AuthenticationFlowContext;
import org.keycloak.common.Version;
import org.keycloak.events.EventListenerProvider;
import org.keycloak.models.AbstractKeycloakTransaction;
import org.keycloak.models.UserModel;
import org.keycloak.models.UserCredentialModel;

/** Non-exportable disposable realm. No number, key or OTP is a user attribute. */
final class OwnedPhoneService implements AutoCloseable {
    private static final String CONTACT = "ownedPhoneIndex";
    private static final String RECOVERY = "ownedRecoveryVerifier";
    private static final String CURRENT = "ownedContactGeneration";
    private static final String PROVEN = "fc.phone.proven";
    private static final long TTL = TimeUnit.SECONDS.toNanos(300);
    private final String run;
    private final String delivery;
    private final PhoneChallenges challenges = new PhoneChallenges();
    private final byte[] index;
    private final byte[] recovery;
    private final Map<String, Pending> pending = new HashMap<>();
    private final Set<String> reserved = new HashSet<>();
    // Fence stale transaction-local reads across afterCompletion. Only this
    // JVM's committed synthetic subjects are eligible. No restore on restart.
    private record Owner(String subject, String generation) {
        @Override public String toString() { return "Owner[redacted]"; }
    }
    private final Map<String, Owner> committed = new HashMap<>();
    private boolean closed;

    // Keys and raw numbers never enter the authentication session. Only a
    // pseudonymous selector for one of two fixed fixture destinations survives.
    private record Pending(String transaction, String purpose, String subject,
                           String from, String to, String version, long issued, boolean proven) {
        @Override public String toString() { return "Pending[redacted]"; }
    }
    private static final Set<String> ALLOWED = Set.of("+12025550123", "+12025550124");

    OwnedPhoneService(Config.Scope config) {
        run = config.get("instance-id");
        delivery = config.get("delivery-key");
        check("26.8.2".equals(Version.VERSION) && run.matches("[0-9a-f]{32}")
                && "synthetic-owned".equals(config.get("environment"))
                && delivery != null && delivery.matches("[0-9a-f]{64}"));
        index = HexFormat.of().parseHex(config.get("index-key"));
        recovery = HexFormat.of().parseHex(config.get("recovery-key"));
        check(index.length == 32 && recovery.length == 32 && !Arrays.equals(index,recovery)
                && !delivery.equalsIgnoreCase(config.get("index-key")) && !delivery.equalsIgnoreCase(config.get("recovery-key")));
    }

    private static void check(boolean condition) {
        if (!condition) throw new IllegalStateException("Owned phone action unavailable");
    }

    synchronized void requireOwned(AuthenticationFlowContext c) {
        var realm = c.getRealm();
        check(!closed && ("fc-" + run).equals(realm.getId()) && "fincopilot-dev".equals(realm.getName())
                && run.equals(realm.getAttribute("fincopilot.capture.instance"))
                && run.equals(realm.getAttribute("fincopilot.phone.instance"))
                && "fincopilot-bff".equals(c.getAuthenticationSession().getClient().getClientId())
                && c.getSession().getTransactionManager().isActive()
                && !c.getSession().getTransactionManager().getRollbackOnly());
        pending.values().removeIf(p -> System.nanoTime() - p.issued() >= TTL);
    }

    private String tag(byte[] key, String text) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key, "HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal((run + ":" + text).getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ignored) { throw new IllegalStateException("Owned key unavailable"); }
    }

    private String contact(String phone) {
        check(phone != null && ALLOWED.contains(phone));
        return tag(index, "contact:" + phone);
    }
    private String destination(String selector) {
        return ALLOWED.stream().filter(p -> contact(p).equals(selector)).findFirst().orElseThrow();
    }

    synchronized UserModel find(AuthenticationFlowContext c, String phone) {
        requireOwned(c);
        String selector = contact(phone);
        check(!reserved.contains(selector));
        Owner owner = committed.get(selector);
        try (var stream = c.getSession().users().searchForUserByUserAttributeStream(c.getRealm(), CONTACT, selector)) {
            var matches = stream.limit(2).toList();
            if (matches.isEmpty()) {
                check(owner == null);
                return null;
            }
            var user = matches.get(0);
            check(owner != null && owner.subject().equals(user.getId())
                    && owner.generation().equals(user.getFirstAttribute(CURRENT))
                    && matches.size()==1 && user.isEnabled() && user.getEmail()==null
                    && user.getUsername().startsWith("owned-") && selector.equals(user.getFirstAttribute(CONTACT)));
            return user;
        }
    }

    private String browser(AuthenticationFlowContext c) {
        return tag(index, "browser:" + c.getAuthenticationSession().getParentSession().getId());
    }
    private String transaction(AuthenticationFlowContext c) {
        return tag(index, browser(c) + ":" + c.getAuthenticationSession().getTabId() + ":"
                + c.getConnection().getRemoteAddr());
    }
    synchronized boolean recoveryValid(AuthenticationFlowContext c, UserModel user, String key) {
        requireOwned(c);
        c.getAuthenticationSession().removeAuthNote(PROVEN);
        if (user == null) return false;
        String expected = user.getFirstAttribute(RECOVERY);
        if (key == null || !key.matches("[a-zA-Z0-9_-]{43}") || expected == null ||
                !MessageDigest.isEqual(tag(recovery,user.getId()+":"+key).getBytes(StandardCharsets.US_ASCII),
                        expected.getBytes(StandardCharsets.US_ASCII))) {
            return false;
        }
        c.getAuthenticationSession().setAuthNote(PROVEN, user.getFirstAttribute(CURRENT));
        return true;
    }

    synchronized void prove(AuthenticationFlowContext c, String phone, UserModel user,
                            String password, String key, String purpose) {
        requireOwned(c);
        c.getAuthenticationSession().removeAuthNote(PROVEN);
        check(Set.of("signup", "login", "recovery", "change").contains(purpose));
        // A missing account still spends contact, browser, IP and realm budgets.
        var b = new PhoneChallenges.Binding(run, "fincopilot",
                user == null ? null : user.getId(), phone,
                c.getConnection().getRemoteAddr(), browser(c),
                user == null ? "signup" : "login", transaction(c));
        check(challenges.permitsProof(b));
        boolean ok = false;
        try {
            if ("signup".equals(purpose)) {
                ok = user == null;
            } else if (user != null && user.isEnabled()) {
                boolean passwordValid = "recovery".equals(purpose)
                        || (password != null && !password.isEmpty()
                        && user.credentialManager().isValid(UserCredentialModel.password(password)));
                ok = passwordValid && ("login".equals(purpose) || recoveryValid(c, user, key));
            }
            check(ok);
        } finally {
            if (!ok) challenges.failedProof(b);
        }
    }

    private PhoneChallenges.Binding binding(AuthenticationFlowContext c, Pending p) {
        return new PhoneChallenges.Binding(run,"fincopilot",p.subject(),destination(p.to()),
                c.getConnection().getRemoteAddr(),browser(c),p.purpose(),p.transaction());
    }

    synchronized String issue(AuthenticationFlowContext c,String purpose,String sourcePhone,
                              String destinationPhone,UserModel user) {
        requireOwned(c);
        boolean signup = "signup".equals(purpose);
        check(signup == (user==null) && pending.size()<64);
        String from = contact(sourcePhone);
        String to = contact(destinationPhone);
        check("change".equals(purpose) != from.equals(to));
        check(!reserved.contains(from) && !reserved.contains(to));
        String version = signup ? null : user.getFirstAttribute(CURRENT);
        if (!signup) {
            check(new Owner(user.getId(), version).equals(committed.get(from)));
            check(version!=null && from.equals(user.getFirstAttribute(CONTACT)));
            if (!"login".equals(purpose)) {
                check(version.equals(c.getAuthenticationSession().getAuthNote(PROVEN)));
                c.getAuthenticationSession().removeAuthNote(PROVEN);
            }
        }
        if (signup || "change".equals(purpose)) check(find(c,destinationPhone)==null);
        var p = new Pending(transaction(c),purpose,signup?null:user.getId(),from,to,version,System.nanoTime(),false);
        String code = challenges.issue(binding(c,p));
        check(code!=null);
        pending.values().removeIf(old -> old.to().equals(to)
                || p.subject() != null && p.subject().equals(old.subject()));
        deliver(destinationPhone,purpose,code);
        String handle = UUID.randomUUID().toString();
        pending.put(handle,p);
        return handle;
    }

    private UserModel current(AuthenticationFlowContext c,Pending p) {
        var user = find(c,destination(p.from()));
        if (p.subject()==null) check(user==null);
        else check(user!=null && p.subject().equals(user.getId()) && p.version().equals(user.getFirstAttribute(CURRENT)));
        return user;
    }

    synchronized UserModel consume(AuthenticationFlowContext c,String purpose,String handle,String otp) {
        requireOwned(c);
        var p = pending.get(handle);
        check(p!=null && !p.proven() && p.transaction().equals(transaction(c)) && p.purpose().equals(purpose));
        check(challenges.consume(binding(c,p),otp));
        pending.put(handle,new Pending(p.transaction(),purpose,p.subject(),p.from(),p.to(),p.version(),p.issued(),true));
        return current(c,p);
    }

    synchronized void finish(AuthenticationFlowContext c,String purpose,String handle,UserModel user,String newKey) {
        requireOwned(c);
        var p = pending.get(handle);
        check(p!=null && p.proven() && p.transaction().equals(transaction(c)) && p.purpose().equals(purpose));
        pending.remove(handle);
        boolean login="login".equals(purpose);
        boolean signup="signup".equals(purpose);
        check(user!=null && !reserved.contains(p.from()) && !reserved.contains(p.to()));
        if (signup) check(user.getFirstAttribute(CONTACT)==null && find(c,destination(p.to()))==null);
        else check(p.subject().equals(user.getId()) && current(c,p)!=null);
        if ("change".equals(purpose)) check(find(c,destination(p.to()))==null);
        var manager=c.getSession().getTransactionManager();
        Owner next = login ? null : new Owner(user.getId(), UUID.randomUUID().toString());
        manager.enlistAfterCompletion(new AbstractKeycloakTransaction() {
            private void release() {
                synchronized(OwnedPhoneService.this) {
                    reserved.remove(p.from());
                    reserved.remove(p.to());
                }
            }
            @Override protected void rollbackImpl() { release(); }
            @Override protected void commitImpl() {
                synchronized (OwnedPhoneService.this) {
                    if (!closed && next != null) {
                        committed.remove(p.from());
                        committed.put(p.to(), next);
                    }
                    release();
                }
                if (!signup && !login) deliver(destination(p.from()),"notice","");
            }
        });
        reserved.add(p.from());
        reserved.add(p.to());
        if (!login) {
            check(newKey!=null && newKey.matches("[A-Za-z0-9_-]{43}"));
            user.setSingleAttribute(CONTACT,p.to());
            user.setSingleAttribute(RECOVERY,tag(recovery,user.getId()+":"+newKey));
            user.setSingleAttribute(CURRENT,next.generation());
            if (!signup) {
                challenges.revoke(user.getId());
                pending.values().removeIf(old -> user.getId().equals(old.subject()));
                var listener=c.getSession().getProvider(EventListenerProvider.class,OwnedRevocationFactory.ID);
                check(listener instanceof OwnedRevocationListener);
                ((OwnedRevocationListener)listener).revokePhone(c.getRealm().getId(),user.getId());
            }
        }
        if (signup || login) c.getAuthenticationSession().setUserSessionNote("fc_phone",run+"."+p.to());
    }

    private void deliver(String phone,String purpose,String code) {
        check(ALLOWED.contains(phone) && Set.of("signup","login","change","recovery","notice").contains(purpose));
        check("notice".equals(purpose) ? code.isEmpty() : code.matches("[0-9]{6}"));
        HttpURLConnection connection=null;
        try {
            connection=(HttpURLConnection)URI.create("http://phone-capture:2526/deliver").toURL().openConnection(Proxy.NO_PROXY);
            connection.setConnectTimeout(2000);
            connection.setReadTimeout(2000);
            connection.setInstanceFollowRedirects(false);
            connection.setRequestMethod("POST");
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type","application/json");
            connection.setRequestProperty("Authorization","Bearer "+delivery);
            byte[] body=("{\"run\":\""+run+"\",\"phone\":\""+phone+"\",\"purpose\":\""+purpose+"\",\"code\":\""+code+"\"}").getBytes(StandardCharsets.US_ASCII);
            connection.setFixedLengthStreamingMode(body.length);
            try (var output=connection.getOutputStream()) { output.write(body); }
            check(connection.getResponseCode()==204);
        } catch(Exception ignored) { throw new IllegalStateException("Private delivery unavailable"); }
        finally { if(connection!=null) connection.disconnect(); }
    }

    @Override public synchronized void close() {
        closed=true;
        pending.clear();
        reserved.clear();
        committed.clear();
        challenges.close();
        Arrays.fill(index,(byte)0);
        Arrays.fill(recovery,(byte)0);
    }
}
