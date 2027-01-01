# Change Classification Matrix

Supporting detail for `change-classification-gate`. Read on demand.

The owning [change classification skill](../SKILL.md) defines the gate.
DDL means data definition language, RLS row-level security, IaC infrastructure
as code, and CI/CD continuous integration and delivery. The table's class
names describe the changed behavior and required validation.

## Per-class definitions and validation detail

| Class | Counts as | Validation detail beyond the floor |
| --- | --- | --- |
| docs-only | Markdown/prose, comments, diagrams. NOT agent-instruction files. | Verify links resolve and any referenced files/paths exist. |
| ui-style | CSS, layout, copy, assets; no logic branches change. | Build passes; visual check of affected surfaces; note viewport assumptions. |
| frontend-logic | Component/state/routing behavior. | Unit tests for the changed behavior; build; note browser assumptions. |
| backend-api | Handlers, services, jobs, contracts; no schema change. | Unit/integration tests over the changed path; contract compatibility noted. |
| schema-migration | DDL, migration files, seed/backfill scripts. | Forward migration plan; explicit rollback; data-loss statement (even "none"); order-of-deploy notes. |
| rls-security | RLS policies, authz rules, session/trust handling, secrets paths. | Negative tests (what must now FAIL); reviewer named; tenant-scope reasoning written down. |
| cloud-iac | Terraform/Bicep/CloudFormation, CI/CD workflows, infra config. | Plan/diff output reviewed BEFORE apply; blast-radius statement; drift check. |
| ai-agentic | Prompts, skills, agent instructions, tool grants, model config. | Eval cases updated/added; guardrail review (tool permissions, autonomy, injection surface). |
| qa-test-only | Tests, fixtures, harnesses; production code untouched. | Run the suite; confirm snapshot/fixture changes are intended, not masking. |
| refactor | Structure changes with behavior preserved. | Tests green before AND after on the same suite; no public contract change, or reclassify. |
| bug-fix | Restoring intended behavior. | Reproduce the failure first; prove the fix flips it; regression test added. |
| release-deploy | Version cuts, deploys, feature-flag flips in shared envs; a local-only release when the approved requirements establish it. | Full gate: CI green, evidence bundle, rollback rehearsed or at least written. Local-only variant: the requirement text/IDs exist at the merge-base or earlier; human approval through `human-approval-boundary` names the approver, date, IDs and scope and is anchored in an independent immutable approval record or a content-bound snapshot carrying the author, record id, server-side creation timestamp and exact content hash, independently anchored (for example a gate-time human-approval-boundary confirmation captured as an immutable confirmation ID or record retrievable independently of gate-output prose, not an in-repo file alone); a bare issue/PR comment id, an unanchored snapshot, or an editable comment alone fails closed; when no merge-base exists (unborn, orphan or unrelated history), both the requirement text/IDs and the approval are each an independent immutable record or a content-bound snapshot carrying the author, record id, server-side creation timestamp and exact content hash, independently anchored, with independently verifiable pre-change timestamps before the change's first work (the earliest separately established, independently verifiable server-side event attributable to work on the change itself (for example the first pushed or PR-visible commit, or PR creation where attributable to work), excluding the requirement and approval records and any record-only update. A requirement or approval record cannot be the earliest external record establishing first work, and a PR update cannot establish commencement merely because its timestamp is independently verifiable. If that event cannot be established independently of those records, fail closed and treat the local-only variant as unavailable. Record its source, and if unavailable the profile is unavailable), and the gate-time route is unavailable; naming no hosted service, account/tenant backend or infrastructure; a requirement written or edited in the gated change is not evidence; the release gate's local-only evidence criteria replace required CI, recorded as `not applicable: local-only (<requirement IDs>)`. A hosted requirement, hosting-dependent artifacts, or unknown or conflicting applicability keeps the full CI floor. |

## Classification rules of thumb

- **Highest class governs approval.** A task that is 90% docs and 10% RLS is an
  RLS task for approval purposes; the docs part still only needs the docs floor.
- **When two classes could apply, take the riskier one.** The cost asymmetry is
  extreme: over-classifying wastes minutes, under-classifying ships unreviewed
  risk.
- **Class follows effect, not file extension.** A `.md` file that a tool
  executes or obeys (agent instructions, runbooks wired to automation) is not
  docs-only. A SQL file that only documents an example is not schema-migration.
- **Generated files inherit the class of their generator input**, not their own
  extension.
- **Hosting applicability comes from the approved requirements and artifacts**,
  not from a "local-only" label or a folder name. Server/API, database or
  tenant/account code, IaC and hosted deploy targets count as hosted evidence
  only when the approved requirements or artifacts establish actual hosting
  dependence (for example a remote/externally reachable service, remote
  database/tenant backend, deployed infrastructure or hosted deploy target); a
  loopback-only handler, embedded/local database or local-only deployment is not
  hosted evidence solely because of its technology category. Actual hosting
  dependence that conflicts with a local-only claim keeps the hosted floor and
  asks the human; the missing CI stays blocking. When a merge-base exists, requirement text or IDs
  that exist at neither the merge-base nor any earlier commit are not evidence
  for the local-only variant, and an approval anchored only in an in-repo file
  is not evidence; an approval needs an independent immutable approval record or
  a content-bound snapshot carrying the author, record id, server-side creation
  timestamp and exact content hash, independently anchored (a bare issue/PR
  comment id, unanchored snapshot, or editable comment alone fails closed); when
  no merge-base exists (unborn, orphan or unrelated history), both the
  requirement text/IDs and the approval must each be an independent immutable
  record or such a content-bound snapshot with independently verifiable
  pre-change timestamps, with no gate-time route.

## Common misclassifications seen in practice

| Looks like | Actually is | Why |
| --- | --- | --- |
| docs-only edit to CLAUDE.md | ai-agentic | Steers every future agent run. |
| "add a column" backend task | schema-migration | DDL present; needs rollback + approval. |
| snapshot test update | qa-test-only OR a masked regression | Confirm the behavior change was intended before updating snapshots. |
| dependency bump | backend-api or release-deploy | Behavior and supply-chain surface change; check changelogs, run the suite. |
| "rename for clarity" sweep | refactor (broad) | Multi-module renames need behavior-preservation proof and approval. |
| workflow YAML tweak | cloud-iac | CI is infrastructure; a bad edit can bypass merge gates. |
| "local-only" label vs hosted requirement | release-deploy (hosted floor) | The requirements name a hosted service; the local-only variant is rejected and the missing CI remains blocking. |
| Requirements silent, but the change adds a server, database or deploy target | release-deploy (hosted floor) | Hosting-dependent artifacts conflict with the local-only claim; the hosted CI floor stays in force. |
