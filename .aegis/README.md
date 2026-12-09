# Cleanup permit

`AEGIS-DESTRUCTIVE-CLEANUP-001` requires a coordinator-created permit before a destructive cleanup. The intended project-level `.claude/settings.json` entry is provided in `tools/resource_audit/settings.example.json`; installing it changes a gate-guarded path and requires the owner's path grant. The hook points at `<absolute-checkout>/.aegis/cleanup-permit.json`.

- If the checkout's permit is absent, the hook denies every destructive cleanup; non-destructive Bash is unaffected.
- The permit is schema `aegis.cleanup-permit/2`. It names the intended absolute `checkout`, a verifiable `issuer` (GitHub login plus the immutable issue/PR comment URL and numeric comment ID), a unique `nonce`, `one_use: true`, `created_at` and an `expiry`. An approver name alone is not an identity.
- At execution the hook fetches the GitHub issue comment named by `issuer.record_url` through the API and requires the comment author to equal `issuer.login` and the comment's repository/URL to be this project's Project-Aegis repository. A forged login, another repository, a nonexistent comment or an unavailable fetch denies; structural URL matching alone is not accepted.
- The fetched comment body must contain the canonical `AEGIS-CLEANUP-PERMIT` binding block exactly once: `permit_id`, `target`, the exact `resources` in the permit's order and `volumes`. `cleanup_guard.py permit` prints the block to standard error. A missing or empty body, a missing or duplicate block, a placeholder, an unparseable block and any mismatch deny before inventory; the guard and the hook use the same verifier.
- The hook appends the permit's `permit_id` and `nonce` to exactly `<checkout>/.aegis/cleanup-ledger.json` immediately before execution. An out-of-checkout or different `--ledger` is denied, reservation is serialized by an `O_CREAT|O_EXCL` lock file, and a second use, a reused nonce or an expired permit denies.
- `cleanup-permit.example.json` is an inert template with placeholders and no approved resources. Do not rename it into place without coordinator approval.
- A real permit names the exact target and resource IDs, the volume policy and an expiry; it is not committed when it grants live cleanup.
- The closeout gate remains the floor: a raw unpermitted cleanup cannot pass closeout even if the hook is not installed in a consumer checkout.
