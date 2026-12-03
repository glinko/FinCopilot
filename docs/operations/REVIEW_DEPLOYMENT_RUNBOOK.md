# Review deployment and recovery runbook

Work item in progress. Only commands explicitly implemented below are available;
this document does not certify full deployment/restore or authorize unstable release
promotion. Independent source-bound review remains mandatory.

1. Verify accepted source, source/content/image digests, closure, owned guard and
   current health. No deployment from base Git HEAD without the accepted changes.
2. Run `uv run python scripts/review-stack.py prepare` as the named guest operator;
   private config remains outside checkout. Preserve original dev images/state.
3. Generate public projection with `uv run python scripts/review-sync.py --output
   <absolute protected progress directory> --source-commit <verified-commit>`. The
   exact committed export is required for deployment. Without this option a local
   preview is marked working_tree; it cannot be promoted. Preserve last valid snapshot on error;
   show stale/unavailable states. CI later calls the same command under P0-14.
4. Install/check the dedicated confined scanner with the reviewed scanner-setup
   script. Verify real clean/EICAR verdicts and current definitions; no fake scan.
5. Initialize encrypted backup repository once, then run `scripts/review-backup.py
   verify-fixture` and `check`. File fixture verification is not an application DB
   restore. The consistent application recovery routine must verify both databases,
   blobs, private realm/config, hashes, ownership/ACL and runtime access matrix.
6. Select a source/image-bound independently accepted release. Under the shared
   operation lock, quiesce review writes, take/prove the consistent backup, apply
   only approved additive migrations, start exact images and run auth/health/browser
   checks. Publish revision/time/health only after these pass. Failures keep public
   ingress closed; no blind old-image restart over an incompatible schema.
7. Validate current Caddy/DNS/policies diff, then the named ingress change. Test
   anonymous/foreign-project/internal-note/direct-origin denial and authenticated
   reviewer/owner positives. Confirm other services and policy expiries unchanged.
8. Prove notes/files survive restart/update, review account lifecycle and restore
   before independent final acceptance. Enable daily protected backup only for the
   review project, retain seven daily recovery points; no unrelated backup jobs.

After failed migration use reviewed forward repair or the exact proven DB/blob/
realm/config set and matching images. Do not claim a partial binary rollback as
recovery, or discard newly submitted feedback silently. Restore into owned isolated
resources first; never extract uploads into source/public paths or execute contents.

Backup target is the dedicated Proxmox SFTP chroot, encrypted at rest. Protect the
restic key independently; current-user DPAPI recovery custody is on the control
host outside this VM. Access shell/forwarding are disabled. Root host loss still
needs a separately approved independent failure-domain copy. Ongoing dev backups
remain owner-deferred. No backup or credentials enter Git or customer snapshots.

## Private candidate and reviewer enrollment

`python3 scripts/review-stack.py candidate --descriptor <private-file>` runs an
explicit loopback-only candidate after verifying the accepted financial baseline,
exact committed source projection, immutable images and production-input image
fingerprints. A descriptor uses decision `candidate_for_review`, work_item
`INFRA-REVIEW-01`, scope `loopback_only`, release_id, source_commit,
source_content_digest, api_image and web_image. It is not an acceptance record.
`deploy --approval <private-file>` separately requires decision `accepted` and an
independent reviewer. Never fabricate either human acceptance or a healthy release
marker. Public ingress remains a separate guarded change after acceptance.

Stable `deploy` additionally requires `--maintenance <private-receipt>`: source
commit, instance_id, host `fincopilot.rootnode.cv`, state `maintenance`, HTTP503 and
timezone-aware observed_at within five minutes. The operator must actually put
the named ingress into maintenance and verify it; the receipt does not change
Caddy by itself. Keep it closed throughout migration and authenticated validation.
Rendering profile updates is inside the backed-up deployment/rollback boundary.
Same-schema automatic rollback requires the same immutable backend image, or
explicit `rollback_compatible: true` in independent stable release approval. It
restores previous configuration, images and deployment metadata. Changed/unknown
schemas require deliberate consistent restore or forward repair; no blind binary
downgrade. A rollback marker is operational evidence, not implementation acceptance.

After an approved sequential pause, `resume-dependencies` starts the exact previous
PG/Redis/Keycloak configuration and checks its schema. It applies no migration and
does not promote the application. Never reconstruct persistent volumes using an
arbitrary current source tree. The review network reserves a separate dynamic IP
range so PostgreSQL cannot take the gateway's fixed trusted proxy address.

The maintainer requested all five role accounts. On the private owned review stack,
run `python3 scripts/review-enroll.py --escrow
/srv/fincopilot/review/reviewer-accounts.private.json`. It creates one distinct
`review-<role>` login for each role, with random temporary passwords and required
password change. It refuses unmanaged identities and never creates financial
tenant/workspace grants. Repeating the command verifies existing managed grants
without rotating credentials. Partial failures leave disabled accounts or the
private escrow for deliberate recovery; inspect before retrying. Protect the
escrow with mode0600 and transfer only through an encrypted operator channel into
control-host current-user DPAPI custody. No credentials belong in chat, Git,
screenshots, browser traces or test reports. These are role-specific review logins;
enroll named individuals before broader customer collaboration.

The enrollment identity receipt pins immutable provider subjects. Mutable or
unsupported custom profile attributes are not ownership evidence. Existing names
with a different/unrecorded subject are refused. Placeholder `example.invalid`
addresses are synthetic profile metadata, remain unverified and authorize nothing.
The private escrow and identity receipt are included in encrypted recovery sets.

The maintainer separately authorized financial demo access for all five accounts.
After the portal-only isolation check, run `python3 scripts/review-seed-finance.py`.
It is an explicitly scoped toy review fixture, not P0-10 or a general reset/seed
engine. It creates one separate synthetic demo tenant, five tenant_user grants,
ten individually owned Personal/Business workspaces, ten mock checking accounts
and twenty fictional transactions through existing app-role/RLS writers. Existing
Owner-only financial behavior is reused; each account sees its own fixtures.
The portal Viewer stays read-only in collaboration. Financial demo permissions are
independent and explicitly authorized; no financial role follows from a portal role.
Reruns reuse fixed IDs and never overwrite user edits or immutable source revisions.

`python3 scripts/review-stack.py scan` processes a bounded quarantine batch using
the real private scanner. `backup` quiesces API, web and Keycloak, captures both
databases and blob/config state, encrypts it off guest, restores into new disposable
PostgreSQL and checks data fingerprints, ownership, ACL, RLS and positive/negative
runtime authorization. It resumes the same images unless deployment holds the
successful recovery barrier. This command must pass before persistent review
content is exposed. Automatic daily backup, full restore/cutover and rollback
rehearsal are still required until their actual evidence is recorded.

Restoring the consistent DB/blob/config set uses a fresh empty Redis session store.
Do not resurrect old BFF sessions or revocation state from an inconsistent cache
copy. Hold ingress in maintenance for330 seconds after stopping the old issuer,
covering the accepted315-second token lifetime plus15-second verification leeway;
then require fresh sign-in and positive/negative authorization checks. Recovery
retains immutable issuer/subject identities and financial source data.

After automated first-use validation, run enrollment with
`--require-password-change` against the existing protected escrow/identity receipt
to require another change for the first human use. This preserves all other
required actions and does not reset the current password or financial grants.
Refresh encrypted control-host custody from the current escrow; initial temporary
passwords are no longer valid after validation changed them. Never output the
escrow to a terminal or include it in an issue/PR.

The protected applied-migration ledger records normalized source hashes and the
actual database head. Deployment refuses changed applied files or a mismatched
instance/head. Initial review_0008 ledger creation compared all eight files to
the first-applieddf16a649 commit; subsequent changes must append migrations.
Full source-tree verification also rejects operator/documentation drift from
the selected commit, even if production image fingerprints remain unchanged.

`python3 scripts/verify-review-rollback.py` is a loopback-only fault drill:
inject an actual failing Docker gateway health check, expect deployment failure
and automatic same-backend/same-schema rollback, then compare exact prior
configuration, all application data/security fingerprints and six healthy services.
It makes a new consistent encrypted recovery proof first. It cannot authorize
stable deployment or claim recovery across an incompatible schema.
