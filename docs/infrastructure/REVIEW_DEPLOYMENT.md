# Review deployment

Separate approved item INFRA-REVIEW-01, independent of AWS/P0-08. Target hostname
fincopilot.rootnode.cv, product at `/`, collaboration at `/roadmap/`. Release
review-20261203-80c5aa6 is deployed from independently accepted source80c5aa6.
Final independent acceptance of the whole work item remains pending.

Existing private dev VM remains4GiB/20GiB. Review has a distinct Compose project,
PostgreSQL database, Redis, Keycloak realm, secrets, progress mount and blob storage.
No live banking, source `.env` reuse, financial data copy or shared dev migration.
Review settings require canonical HTTPS origin/issuer and the separate guarded DB;
the old localhost profile retains its original rejection rules. Financial accepted
baseline is the CR-remediated P0-07 snapshot, not Git HEAD alone.

`scripts/review-stack.py prepare` derives private review config from existing
Compose and pinned service images. Generated files remain outside Git. It does not
start containers or expose ports. `deploy --approval` requires a private independently
accepted source/image-bound release, validated matching snapshot, ownership and
resource headroom; no arbitrary HEAD builds, automatic pruning or resizing.
Deploy metadata is not marked successful before authenticated smoke validation.

Public promotion, identity enrollment, actual scanner readiness, full recovery and
scoped RootNode policies require their acceptance evidence. No unsafe intermediate
tenant runtime is a fallback. Use sequential dev/review operation if capacity
requires it; preserve dev volumes and original image digests. No extra VM/RAM/disk
allocation follows from this item. Targeted reproducible cache maintenance is
recorded separately and preserves images/containers/volumes.

Recovery storage: an isolated restricted SFTP account/catalogue on existing Proxmox
BackupDir, with encrypted restic repository and source-IP restriction, no shell,
forwarding or new public port. This protects against VM loss, not loss of the same
physical Proxmox node. Encryption/SSH recovery material is protected on the separate
control host using current-user DPAPI. Financial dev backup deferral is unchanged.

Review is now active: six steady services are healthy, with a bounded periodic
scan worker, scanner daemon, restricted origin tunnel and daily recovery timers.
Original development containers are paused in the approved sequential4GiB window;
their IDs/images, volumes and p007_0004 database are preserved. They cannot run
concurrently without a new capacity decision. No resize or data migration follows.
Observed steady available memory was about1.4GiB and guest free disk about4GiB;
the4GB storage reserve can reject uploads before the nominal project quota.

The read-only operator checkout `/srv/fincopilot/review-source` pins accepted80c5aa6;
background units use it rather than mutable `/srv/fincopilot/source`. Runtime images
and applied migrations are unchanged by later documentation commits. Progress data
can show a newer repository revision while the deployed release stays pinned.
See [publication evidence](../implementation/review-environment/SOURCE_PUBLICATION_ACCEPTANCE.md).
