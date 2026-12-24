# Postfiatd Offer lifecycle evidence pack

OfferCreate and OfferCancel rules at a pinned commit:
flags (passive, immediate-or-cancel, fill-or-kill, sell,
hybrid) and feature gates, preflight malformed checks,
preclaim funding/freeze/expiration/domain checks,
accept-asset authorization, crossing with passive
threshold and partial-fill remainder scaling, placement
with reserve and owner-count accounting, attached cancel
sequence, and idempotent OfferCancel with offerDelete
directory cleanup. Evidence:
`evidence/2026-12-24-offer/` (REPORT.md, INDEX.md,
harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
