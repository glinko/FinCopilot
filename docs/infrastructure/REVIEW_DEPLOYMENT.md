# Review deployment

Separate approved item INFRA-REVIEW-01, independent of AWS/P0-08. Target hostname
fincopilot.rootnode.cv, product at `/`, collaboration at `/roadmap/`. Current source
implementation is in progress; no successful/public portal release is claimed yet.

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

Private validation is complete for the current checkpoint, but implementation
acceptance and public ingress remain pending. The sequential test window is closed:
original seven development containers are healthy with their existing IDs/images
and p007_0004; review containers and scanner are parked, preserving all data. Do
not call this a running public review release. Resume through the guarded review
procedure after source acceptance, without migrating or rebuilding shared dev.
