package cv.rootnode.fincopilot;

import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Objects;
import java.util.concurrent.TimeUnit;
import java.util.function.LongSupplier;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * ADR-032. One instance per disposable, single-process realm. The caller must
 * authenticate the context and check the exact run-specific phone allowlist.
 * Delivery happens after reservation and cannot undo a send or revive an old code.
 */
final class PhoneChallenges implements AutoCloseable {
    record Binding(String run, String tenant, String account, String phone, String ip,
                   String browser, String purpose, String transaction) {
        @Override public String toString() { return "Binding[redacted]"; }

        private boolean valid() {
            return field(run) && field(tenant) && field(phone) && field(ip)
                && field(browser) && field(transaction) && field(purpose)
                && phone.matches("[+]1[2-9][0-9]{2}55501[0-9]{2}")
                && switch (purpose) {
                    case "signup" -> account == null;
                    case "login", "recovery", "change" -> field(account);
                    default -> false;
                };
        }
    }

    private static boolean field(String value) {
        return value != null && value.length() <= 256 && !value.isBlank();
    }

    private static final long TTL = TimeUnit.SECONDS.toNanos(300);
    private static final long COOLDOWN = TimeUnit.SECONDS.toNanos(60);
    private static final long WINDOW = TimeUnit.MINUTES.toNanos(15);

    // Only keyed scope identifiers survive a call. Never retain the binding itself.
    private record Scopes(String phone, String account, String ip, String browser, String tenant) {
        @Override public String toString() { return "Scopes[redacted]"; }
    }
    private record Event(long time, Scopes scopes) {}
    private static final class Challenge {
        final long created;
        final String account;
        final String binding;
        final byte[] verifier;
        int failures;

        Challenge(long created, String account, String binding, byte[] verifier) {
            this.created = created;
            this.account = account;
            this.binding = binding;
            this.verifier = verifier;
        }
    }

    private final SecureRandom random = new SecureRandom();
    private final byte[] indexKey = new byte[32];
    private final byte[] verificationKey = new byte[32];
    private final LongSupplier clock;
    private final Map<String, Challenge> active = new HashMap<>();
    // Bounded by the realm limits even if every request uses new scope values.
    private final ArrayDeque<Event> sends = new ArrayDeque<>();
    private final ArrayDeque<Event> failures = new ArrayDeque<>();
    private String run;
    private long previous;
    private boolean closed;

    PhoneChallenges() { this(System::nanoTime); }

    PhoneChallenges(LongSupplier clock) {
        this.clock = Objects.requireNonNull(clock);
        previous = clock.getAsLong();
        random.nextBytes(indexKey);
        random.nextBytes(verificationKey);
    }

    // Encode length-prefixed UTF-16 units so delimiter characters or unpaired
    // surrogates in opaque inputs cannot collapse two different bindings.
    private static byte[] digest(byte[] key, String... values) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key, "HmacSHA256"));
            for (String value : values) {
                mac.update((byte) (value.length() >>> 8));
                mac.update((byte) value.length());
                for (int i = 0; i < value.length(); i++) {
                    mac.update((byte) (value.charAt(i) >>> 8));
                    mac.update((byte) value.charAt(i));
                }
            }
            return mac.doFinal();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("Owned verifier unavailable");
        }
    }

    private String index(String... values) {
        return HexFormat.of().formatHex(digest(indexKey, values));
    }

    private Scopes scopes(Binding b) {
        return new Scopes(index("phone", b.phone),
                b.account == null ? null : index("account", b.account),
                index("ip", b.ip), index("browser", b.browser), index("tenant", b.tenant));
    }

    private String identity(Binding b) {
        return index("binding", b.run, b.tenant, b.account == null ? "" : b.account,
                b.phone, b.ip, b.browser, b.purpose, b.transaction);
    }

    private boolean advance(long now) {
        if (closed || now - previous < 0) return false;
        previous = now;
        active.values().removeIf(c -> now - c.created >= TTL);
        while (!sends.isEmpty() && now - sends.getFirst().time >= WINDOW) sends.removeFirst();
        while (!failures.isEmpty() && now - failures.getFirst().time >= WINDOW) failures.removeFirst();
        return true;
    }

    private boolean available(Scopes s, long now, boolean sending) {
        ArrayDeque<Event> events = sending ? sends : failures;
        if (events.size() >= (sending ? 60 : 120)) return false;
        int phone = 0, account = 0, ip = 0, browser = 0, tenant = 0;
        for (Event event : events) {
            Scopes other = event.scopes;
            if (s.phone.equals(other.phone)) {
                if (sending && now - event.time < COOLDOWN) return false;
                phone++;
            }
            if (s.account != null && s.account.equals(other.account)) account++;
            if (s.ip.equals(other.ip)) ip++;
            if (s.browser.equals(other.browser)) browser++;
            if (s.tenant.equals(other.tenant)) tenant++;
        }
        return phone < (sending ? 3 : 5) && account < (sending ? 3 : 5)
            && ip < (sending ? 10 : 15) && browser < (sending ? 10 : 15)
            && tenant < (sending ? 30 : 60);
    }

    // Password, independent-key and OTP failures share the same counters.
    // The owner serializes checking and recording the proof in its monitor.
    synchronized boolean permitsProof(Binding b) {
        long now = clock.getAsLong();
        if (!advance(now) || b == null || !b.valid()) return false;
        String candidate = index("run", b.run);
        if (run != null && !run.equals(candidate)) return false;
        run = candidate;
        return available(scopes(b), now, false);
    }

    synchronized void failedProof(Binding b) {
        if (permitsProof(b)) failures.addLast(new Event(previous, scopes(b)));
    }

    synchronized String issue(Binding b) {
        long now = clock.getAsLong();
        if (!advance(now) || b == null || !b.valid()) return null;
        String candidate = index("run", b.run);
        if (run != null && !run.equals(candidate)) return null;
        Scopes s = scopes(b);
        if (!available(s, now, true) || !available(s, now, false)) return null;

        String binding = identity(b);
        String code;
        // Keep a replacement distinct even in the unlikely event of a repeat draw.
        do {
            code = Integer.toString(1_000_000 + random.nextInt(1_000_000)).substring(1);
        } while (matches(active.get(s.phone), code));
        Challenge next = new Challenge(now, s.account, binding, digest(verificationKey, binding, code));
        run = candidate;
        sends.addLast(new Event(now, s));
        if (s.account != null) active.values().removeIf(c -> s.account.equals(c.account));
        active.put(s.phone, next);
        return code;
    }

    private boolean matches(Challenge c, String code) {
        return c != null && MessageDigest.isEqual(c.verifier, digest(verificationKey, c.binding, code));
    }

    synchronized boolean consume(Binding b, String code) {
        long now = clock.getAsLong();
        if (!advance(now) || b == null || !b.valid() || !index("run", b.run).equals(run)) return false;
        Scopes s = scopes(b);
        if (!available(s, now, false)) return false;
        Challenge c = active.get(s.phone);
        if (c != null && c.binding.equals(identity(b)) && code != null
                && code.length() == 6 && code.matches("[0-9]{6}") && matches(c, code)) {
            active.remove(s.phone);
            return true;
        }
        failures.addLast(new Event(now, s));
        if (c != null && ++c.failures >= 5) active.remove(s.phone);
        return false;
    }

    synchronized void revoke(String account) {
        if (closed || !field(account)) return;
        String key = index("account", account);
        active.values().removeIf(c -> key.equals(c.account));
    }

    @Override public synchronized void close() {
        closed = true;
        active.clear();
        sends.clear();
        failures.clear();
        run = null;
        Arrays.fill(indexKey, (byte) 0);
        Arrays.fill(verificationKey, (byte) 0);
    }
}
