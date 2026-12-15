package cv.rootnode.fincopilot;

import java.util.Set;
import java.util.concurrent.TimeUnit;

/** One-shot scheduling probe for a disposable single-process issuer only. */
final class OwnedRefreshOverlap {
    private enum Stage { IDLE, WAITING, MATCHED, MISSED }
    private Stage stage = Stage.IDLE;
    private String subject;
    private Set<String> sessions = Set.of();

    synchronized String stage() { return stage.name(); }

    synchronized void awaitRefresh(String owner, Set<String> existing) {
        if (stage != Stage.IDLE || existing.size() < 2) return;
        sessions = Set.copyOf(existing);
        subject = owner;
        stage = Stage.WAITING;
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(9);
        try {
            while (stage == Stage.WAITING) {
                long remaining = deadline - System.nanoTime();
                if (remaining <= 0) break;
                TimeUnit.NANOSECONDS.timedWait(this, remaining);
            }
        } catch (InterruptedException interrupted) {
            Thread.currentThread().interrupt();
        } finally {
            if (stage == Stage.WAITING) stage = Stage.MISSED;
            sessions = Set.of();
            subject = null;
        }
    }

    synchronized void observe(String user, String session, String client) {
        if (stage != Stage.WAITING || !subject.equals(user) || session == null
                || !sessions.contains(session) || !"fincopilot-bff".equals(client)) return;
        stage = Stage.MATCHED;
        notifyAll();
    }
}
