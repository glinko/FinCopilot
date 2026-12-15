package cv.rootnode.fincopilot;

import cv.rootnode.fincopilot.PhoneChallenges.Binding;
import java.util.ArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;

public final class PhoneChallengesTest {
    private static void check(boolean value) {
        if (!value) throw new AssertionError("Owned phone challenge invariant");
    }

    private static Binding login(int id) {
        return new Binding("run", "tenant" + id, "subject" + id, "+1" + (202 + id) + "5550123",
                "ip" + id, "browser" + id, "login", "transaction" + id);
    }

    private static String issued(PhoneChallenges store, Binding b) {
        String code = store.issue(b);
        check(code != null && code.matches("[0-9]{6}"));
        return code;
    }

    private static String wrong(String code) {
        return "000000".equals(code) ? "000001" : "000000";
    }

    private static void boundaries() {
        AtomicLong time = new AtomicLong();
        PhoneChallenges store = new PhoneChallenges(time::get);
        Binding b = login(0);
        String code = issued(store, b);
        check(!b.toString().contains(b.phone()));
        time.set(-1);
        check(store.issue(login(1)) == null && !store.consume(b, code));
        time.set(TimeUnit.SECONDS.toNanos(60) - 1);
        check(store.issue(b) == null);
        time.incrementAndGet();
        String next = issued(store, b);
        check(!code.equals(next) && !store.consume(b, code));
        time.addAndGet(TimeUnit.SECONDS.toNanos(300) - 1);
        check(store.consume(b, next));
        check(!store.consume(b, next));
        String expires = issued(store, b);
        time.addAndGet(TimeUnit.SECONDS.toNanos(300));
        check(!store.consume(b, expires));
        time.set(TimeUnit.SECONDS.toNanos(900) - 1);
        check(store.issue(b) == null);
        time.incrementAndGet();
        String last = issued(store, b);
        store.close();
        store.close();
        check(!store.consume(b, last) && store.issue(login(1)) == null);
    }

    private static void binding() {
        Binding b = login(0);
        for (int field = 0; field < 8; field++) {
            try (PhoneChallenges store = new PhoneChallenges()) {
                String[] v = {b.run(), b.tenant(), b.account(), b.phone(), b.ip(),
                        b.browser(), b.purpose(), b.transaction()};
                v[field] = switch (field) {
                    case 3 -> login(1).phone();
                    case 6 -> "recovery";
                    default -> "another";
                };
                Binding changed = new Binding(v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
                String code = issued(store, b);
                check(!store.consume(changed, code));
                if (field == 0) check(store.issue(changed) == null);
                check(store.consume(b, code));
            }
        }
        try (PhoneChallenges store = new PhoneChallenges()) {
            check(store.issue(null) == null && !store.consume(null, null));
            for (String invalid : new String[] {null, "", " ", "a".repeat(257)}) {
                check(store.issue(new Binding("r", "t", invalid, b.phone(), "i", "b", "change", "x")) == null);
            }
            check(store.issue(new Binding("r", "t", null, "+12025550000", "i", "b", "signup", "x")) == null);
            check(store.issue(new Binding("r", "t", "a", b.phone(), "i", "b", "other", "x")) == null);
            Binding signup = new Binding("r", "t", null, b.phone(), "i", "b", "signup", "x");
            String code = issued(store, signup);
            check(!store.consume(signup, null));
            check(!store.consume(signup, code + " "));
            check(store.consume(signup, code));
        }
    }

    private static void supersession() {
        AtomicLong time = new AtomicLong();
        try (PhoneChallenges store = new PhoneChallenges(time::get)) {
            Binding b = login(0);
            String first = issued(store, b);
            time.set(TimeUnit.SECONDS.toNanos(60));
            Binding changed = new Binding(b.run(), b.tenant(), b.account(), b.phone(),
                    b.ip(), "new-browser", "recovery", "new-transaction");
            String second = issued(store, changed);
            check(!store.consume(b, first) && !store.consume(changed, first));
            Binding differentNumber = new Binding(b.run(), b.tenant(), b.account(), login(1).phone(),
                    b.ip(), "replacement", "change", "change-transaction");
            String third = issued(store, differentNumber);
            check(!store.consume(changed, second));
            Binding other = login(2);
            String unrelated = issued(store, other);
            store.revoke(b.account());
            check(!store.consume(differentNumber, third));
            check(store.consume(other, unrelated));
            time.set(TimeUnit.SECONDS.toNanos(120));
            check(store.issue(b) == null);
        }
    }

    private static Binding shared(int id, String scope) {
        Binding b = login(id);
        return new Binding(b.run(), scope.equals("tenant") ? "same" : b.tenant(),
                scope.equals("account") ? "same" : b.account(),
                scope.equals("phone") ? login(0).phone() : b.phone(),
                scope.equals("ip") ? "same" : b.ip(),
                scope.equals("browser") ? "same" : b.browser(), b.purpose(), b.transaction());
    }

    private static void limits(String scope, int sent, int failed) {
        AtomicLong time = new AtomicLong();
        try (PhoneChallenges store = new PhoneChallenges(time::get)) {
            for (int i = 0; i < sent; i++) {
                if (scope.equals("phone")) time.set(TimeUnit.SECONDS.toNanos(i * 60L));
                issued(store, shared(i, scope));
            }
            Binding next = shared(sent, scope);
            time.set(TimeUnit.SECONDS.toNanos(899));
            check(store.issue(next) == null);
            time.set(TimeUnit.SECONDS.toNanos(900));
            issued(store, next);
        }
        time.set(0);
        try (PhoneChallenges store = new PhoneChallenges(time::get)) {
            Binding target = shared(150, scope);
            String code = issued(store, target);
            for (int i = 0; i < failed; i++) {
                Binding attempt = shared(i, scope);
                check(!store.consume(attempt, wrong(code)));
            }
            check(!store.consume(target, code));
            time.set(TimeUnit.SECONDS.toNanos(899));
            check(store.issue(target) == null);
            time.set(TimeUnit.SECONDS.toNanos(900));
            issued(store, target);
        }
    }

    private static void aggregate() {
        AtomicLong time = new AtomicLong();
        try (PhoneChallenges store = new PhoneChallenges(time::get)) {
            Binding b = login(0);
            String first = issued(store, b);
            for (int i = 0; i < 3; i++) check(!store.consume(b, wrong(first)));
            check(store.consume(b, first));
            time.set(TimeUnit.SECONDS.toNanos(60));
            String next = issued(store, b);
            for (int i = 0; i < 2; i++) check(!store.consume(b, wrong(next)));
            check(!store.consume(b, next));
            time.set(TimeUnit.SECONDS.toNanos(899));
            check(store.issue(b) == null);
            time.set(TimeUnit.SECONDS.toNanos(900));
            String last = issued(store, b);
            for (int i = 0; i < 3; i++) check(!store.consume(b, wrong(last)));
            check(!store.consume(b, last));
        }
    }

    private static void race() throws Exception {
        Binding b = login(0);
        try (PhoneChallenges store = new PhoneChallenges();
             var pool = Executors.newFixedThreadPool(6)) {
            CountDownLatch issue = new CountDownLatch(1);
            var codes = new ArrayList<Future<String>>();
            for (int i = 0; i < 6; i++) codes.add(pool.submit(() -> {
                issue.await();
                return store.issue(b);
            }));
            issue.countDown();
            String winner = null;
            for (Future<String> task : codes) {
                String code = task.get(10, TimeUnit.SECONDS);
                if (code != null) {
                    check(winner == null);
                    winner = code;
                }
            }
            check(winner != null);
            String submitted = winner;
            CountDownLatch consume = new CountDownLatch(1);
            var results = new ArrayList<Future<Boolean>>();
            for (int i = 0; i < 6; i++) results.add(pool.submit(() -> {
                consume.await();
                return store.consume(b, submitted);
            }));
            consume.countDown();
            int successes = 0;
            for (Future<Boolean> task : results) if (task.get(10, TimeUnit.SECONDS)) successes++;
            check(successes == 1);
        }
    }

    private static void combinedProofBudget() {
        AtomicLong time = new AtomicLong();
        try (PhoneChallenges store = new PhoneChallenges(time::get)) {
            Binding known = login(0);
            Binding unknown = new Binding(known.run(), "other", null, known.phone(),
                    "other-ip", "other-browser", "signup", "different");
            Binding moved = new Binding(known.run(), "other", known.account(), login(1).phone(),
                    "other-ip", "other-browser", "recovery", "different");
            String code = issued(store, known);
            for (int i = 0; i < 3; i++) store.failedProof(known);
            check(!store.consume(known, wrong(code)));
            check(store.permitsProof(unknown) && store.permitsProof(moved));
            store.failedProof(known);
            check(!store.permitsProof(unknown) && !store.permitsProof(moved));
            check(!store.consume(known, code) && store.issue(moved) == null);
            time.set(TimeUnit.MINUTES.toNanos(15) - 1);
            check(!store.permitsProof(known));
            time.incrementAndGet();
            check(store.permitsProof(known) && store.consume(known, issued(store, known)));
        }
        try (PhoneChallenges store = new PhoneChallenges()) {
            Binding known = login(0);
            for (int i = 0; i < 15; i++) {
                Binding varied = login(i);
                store.failedProof(new Binding(known.run(), varied.tenant(), varied.account(),
                        varied.phone(), known.ip(), varied.browser(), "recovery", varied.transaction()));
            }
            Binding later = login(20);
            check(!store.permitsProof(new Binding(known.run(), later.tenant(), later.account(),
                    later.phone(), known.ip(), later.browser(), "change", later.transaction())));
            check(store.permitsProof(later));
        }
    }

    public static void main(String[] args) throws Exception {
        boundaries();
        binding();
        supersession();
        aggregate();
        combinedProofBudget();
        limits("phone", 3, 5);
        limits("account", 3, 5);
        limits("ip", 10, 15);
        limits("browser", 10, 15);
        limits("tenant", 30, 60);
        limits("realm", 60, 120);
        race();
    }
}
