# Domain: delivery-tooling

**Owner:** lead (coordinator). **Root:** `tools/`.

## What it owns

Authority evaluation (`aegis_delivery_control/authority.py`), evidence handling,
CI-duration capture, dispatch, and the small validators `plan_preservation` and
`record_verifier`.

## Entry point

`tools/aegis_delivery_control/cli.py` — the console entry for the control plane.

## Depends on

Python standard library only, plus PyYAML where the repository validator needs it.
No network calls at import time.

## Known unknowns

Whether the CI-duration module has live data for this repository is not verified.
