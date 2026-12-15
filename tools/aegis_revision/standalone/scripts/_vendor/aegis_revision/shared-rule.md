## Automatic revision enforcement

**Owner authority and scope.** This rule records the owner's direct order of
2026-12-15 for every agent that uses Aegis, in the Project Aegis source library
and in any repository that installs this rule. It is a counting, stop and
dispatch rule for substantive revisions. It adds to the existing review,
candidate, plan-audit, round and time limits, and it never relaxes, replaces or
widens any of them; where an existing or project-local rule is stricter, that
rule governs. It grants no approval, publication, host-installation, deployment
or merge authority, and it changes no protected path, gate or approval loop.

1. **One stable deliverable, one count.** A deliverable has one stable key that
   survives renames, alias names, new sessions, branches and worktrees. Every
   substantive revision of that deliverable counts once, whether the work is
   direct, issue-only, nested, reassigned, aliased, queued or resumed.
   Multipart delivery counts once. Changing content, scope, a plan decision or a
   specification without a formal review still counts. The highest reserved
   count never decreases, is never reset and is never reused. A count that a
   later action did not use is still spent. Existing revisions are frozen as
   recorded and are never renumbered or edited.

2. **Reserve atomically before dispatch.** The trusted supervisor owns the only
   dispatch path and the protected state store. Activation of a new assignment
   or revision, including a queued or issue-only one, must reserve the count
   atomically across all sessions and branches before dispatch. Delivery to an
   existing agent, a cold resume and every start must be checked again
   immediately before the agent starts. The reservation and the check bind the
   exact dispatch call and its agent and session. A host that cannot perform
   these checks, or whose guard or state store is missing, unreadable or
   unproven, must deny the start; a denial starts no work. A host must never
   allow a substantive revision to start on a failed, errored or unavailable
   check.

3. **Counted limits.** For an ordinary work deliverable, the fifth substantive
   revision is the stop: reaching it automatically stops that line of work and
   sends one help request. A sixth revision requires a verified scoped ruling
   first, and the seventh revision is final; an eighth is denied. For a plan
   deliverable, revision four is the stop and revision five is one counted
   reopening that requires a verified scoped ruling whose action is `reopen`;
   a plan may not pass revision five. A frozen deliverable or a kind frozen by
   the controlling policy accepts no further revision; a strict instrument stops
   above revision four and a specification instrument is frozen as supplied.
   Kind-specific or project-local limits that are stricter than these defaults
   are preserved; project-local policy may only tighten them, and the host must
   clear earlier stops before a reservation. The existing review and candidate
   limits of this repository continue to apply alongside this rule.

4. **Help request at five.** When revision five is reserved, the supervisor must
   durably record and send exactly one help request for that deliverable to the
   project's configured Codex help channel. The request contains the blocker,
   its cause, the batched correction and the test that would verify the
   correction, plus the stable key and revision. Repeated delivery attempts must
   not produce a second request. When that one-shot delivery cannot be made, the
   host fails closed and does not claim the requirement is met: revision five
   does not start without the delivered request recorded. The work line stops at
   five: revision six may not be reserved until a verified scoped ruling
   exists. A help request carries only the minimum fields needed; private
   project data and credentials stay in the project's own private channel and
   are never sent to a public inbox, log or report.

5. **A verified scoped ruling is required before six.** A ruling is not a
   proposal or an agent-supplied grant. It must be verified by the trusted
   supervisor from the project's authority source, and it must name the stable
   key, the action (`continue` or, for a plan, `reopen`), the revision at
   which the stop occurred, the highest revision allowed (`through`) and the
   identity and location of the authority record. Verification must be current
   at reservation time. Its scope may not reach past the final revision and may
   not be widened by the requester. A missing, stale, self-asserted,
   cross-deliverable or out-of-scope ruling is denied.

6. **Every model and harness.** Every model and harness must enforce this rule
   through a synchronous supervisor guard, or restrict substantive revisions to
   routes verified to enforce it. A host, adapter or route without a registered
   live proof is not verified and must not start a substantive revision. Each
   host needs its own live proof, showing: denial at five to six and at seven to
   eight with zero starts; one valid control start; persistence across a
   restart; concurrent duplicate dispatches producing exactly one start; and
   denial with zero starts when the guard or state store is missing. Proof
   registration covers the adapter version and routes it actually exercises.
   Installing or adapting a host must use the repository-local or
   per-delegation mechanism only: no global host install, no change to
   protected paths, gates, publication or merge authority, and no reuse of an
   unrelated tool's installation.

7. **Installation, upgrades and standalone skills.** The executable controls,
   host-adapter contract, proof harness and tests live with the framework. The
   same rule and a runnable guard are installed into the source library, the
   consumer starter package, upgrades of existing installs, and the standalone
   `automatic-revision-enforcement` bundle. Clean installs create the rule
   block and the local guard; upgrades preserve the existing counts, frozen
   revisions, stricter project limits and private data, and never reset state.
   An install without a verified host guard restricts substantive revisions to
   verified routes rather than claiming enforcement.

8. **Handoffs and the enforcement build's own count.** Every handoff reports the
   stable key, kind, current count, next action and any open stop or ruling.
   The initial enforcement build is itself the deliverable
   `aegis-automatic-revision-enforcement` with its own tracked count; it is
   subject to this rule like any other deliverable.
