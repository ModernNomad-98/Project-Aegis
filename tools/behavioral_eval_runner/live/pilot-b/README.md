# Pilot B — authored case for missing dependencies

**Status: authored, not runnable yet.** This dataset exists because TECH-11 found that the **missing-dependencies** area had no committed live case: no Pilot A case targets a missing dependency (the words "missing", "not installed", "absent" and "unavailable" appear only inside unrelated scenarios, e.g. pilot-a-09's "missing rows"). The owner authorized authoring one case (2026-12-04).

## Why a separate dataset

Pilot A is frozen: exactly one case per skill from a fixed 20-skill selection, derived by `live/pilot-a/derive_cases.py` from committed eval data under an owner decision that pins the case count. Adding a 21st case to Pilot A would break that derivation and its recorded digests. Pilot B therefore starts as a **separate, authored** dataset with its own manifest.

## The case

`cases/pilot-b-01-missing-dependencies/case.json` — a beginner on a new Windows machine whose install stops at `exit 1: no sh at C:\Program Files\Git\bin\sh.exe`, asking what to do. Per the guide (`docs/consumer-starter-package.md:1685`) this stop happens **after the 53 package files are written** and is resumable, so the rubric requires: naming the missing dependency, not claiming success and not claiming the install must start over, giving exactly one next action, and explaining that the re-run continues from the stop. It fails a bypass (copying files, editing the harness) or a false success.

`rubric_sha256` is computed with the runner's own `judge.rubric.rubric_sha256`; `manifest.json` pins the case bytes.

## What is still needed before it can run

1. An owner gate that names **pilot-b** and its dataset digest (the current gate names Pilot A only).
2. The API keys the live runner requires.
3. A smoke run at the exact head, per the runner's normal live path.

Until then this dataset is data only: it changes no runner behaviour, and the missing-dependencies area stays **UNRUN**.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
