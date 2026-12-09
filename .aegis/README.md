# Cleanup permit

`AEGIS-DESTRUCTIVE-CLEANUP-001` requires a coordinator-created permit before a destructive cleanup. The intended project-level `.claude/settings.json` entry is provided in `tools/resource_audit/settings.example.json`; installing it changes a gate-guarded path and requires the owner's path grant. The hook points at `.aegis/cleanup-permit.json`.

- If `.aegis/cleanup-permit.json` is absent, the hook denies every destructive cleanup; non-destructive Bash is unaffected.
- `cleanup-permit.example.json` is an inert template with no approved resources. Do not rename it into place without coordinator approval.
- A real permit names the exact target and resource IDs, the volume policy and an expiry; it is not committed when it grants live cleanup.
- The closeout gate remains the floor: a raw unpermitted cleanup cannot pass closeout even if the hook is not installed in a consumer checkout.
