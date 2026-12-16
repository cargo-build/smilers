---
name: project-journal
description: "Maintain smilers's issue-owned task records and delegation history: keep every issue a compact navigator linking STATUS task records, record evidence and decisions, generate queues and close issue/companion trees. Use when creating or updating project task artifacts, preparing a dispatch, recording its evidence, closing work, or recovering a compacted or resumed session (re-read the owning issue first); ordinary chat drafting does not trigger it."
---

# Project journal and task records

## Choose the owner

MUST use the active task's issue as the sole work diary. ONE operator objective
or epic has ONE owning issue: investigation, bonus tasks and follow-ups belong
as nested task STATUS records inside it, not as new issues. A second issue
requires a genuinely independent objective or an explicit operator request; a
mere follow-up or a separate worker context is not that request. Preserve real
cross-project operational ownership (each project keeps its own issues), not
duplicate tracking for one objective. Read the
[journal contract](references/journal-contract.md) before changing layout,
status, closure or record rules. The generic task-tree and navigation contract
belongs to the global issues-first workflow
(`~/.agents/skills/issues-first/SKILL.md`, record format in its
`references/records.md`); this skill keeps the project-specific queue,
workspaces, closure and checks.

## Workspaces and merge preparation

Task workspaces, the branch gate and post-merge hygiene: read
[workspaces](references/workspaces.md). Root `AGENTS.md` keeps the placement
rule; that reference owns the exact procedure.

## Create or update an issue

Use `open/y-mm-dd_UpperCamelCase.md` with `Opened:` carrying the actual
timestamp, a `Contents:` anchor list and a controlled `Status:`; legacy
timestamped navigator names stay readable. The body is a compact NAVIGATOR: it
links every task STATUS and stays a map, while detail lives in the records. Each
task has ONE mutable record in the same-stem companion
(`<depth>_<order>_<Slug>_STATUS.md`) holding `## Contract` and `## Status`, plus
an optional `<depth>_<order>_<Slug>_ARCHIVE.md` sibling for moved history. Every
task also has a same-stem directory `<depth>_<order>_<Slug>/` (no record suffix)
with exactly four lowercase role folders — `researcher/`, `implementer/`,
`tester/`, `auditor/` — including leaves, with a tracked `.gitkeep` in an
otherwise empty folder. Role folders hold independent
`<order>_<Slug>_INPUT.md` / `_OUTPUT.md` assignment pairs; they are not subtasks
and add no depth. Subtask STATUS records stay direct children of the task
directory, each with its own four-folder directory. Assignment order is
uppercase hex, unique and equal-width within its role; task sibling order stays
task-local. The coordinator links each assignment INPUT from the task STATUS; the
INPUT names its task STATUS (`Task STATUS:`), assignment identity
`<task>.<role>.<Slug>`, revision, owner, mode and matching OUTPUT. A missing
OUTPUT is valid before work starts; Done binds the current INPUT revision with
evidence. New producers always emit STATUS records and the four folders. Legacy
PLAN/RESULT pairs, old direct-child trees and `_PLAN/` containers stay readable
as frozen compatibility and are never newly produced; partial folders or
misplaced INPUT/OUTPUT records are rejected. Decompose only until each task has a
coherent contract with explicit interfaces, a distinct useful outcome and
acceptance evidence; internal steps stay in the same STATUS. No fixed depth cap,
no pass-through nesting, no node per command/file/function. Parent links
describe tasks, not agent authority: the coordinator is the sole orchestration
parent at every depth — only it navigates depth, creates/reparents task nodes
and dispatches workers. Executors propose needed children (outcome, boundary,
dependency) to the coordinator; they never create an independent task subtree
or delegate recursively. Navigator slices keep a state marker
(`📌` TODO · `⏳` InProgress · `✅` Done · `❗️` Blocked · `❌` Rejected) and link
their STATUS. Every task/subtask cross-link in an issue or STATUS includes the
linked task's mode immediately before the link: `🔀 Async · [STATUS path](...)` or
`🎬 Sync · [STATUS path](...)`. Required at every depth, including parent/child
and dependency links; read Mode from the target STATUS, not the current task.
A field or a suffix elsewhere does not replace this prefix.
Retain all coordinator IDs in the issue's Coordinator sessions roster and all
executor IDs in each STATUS's Executor sessions roster, with ACTIVE/INACTIVE
state. One active coordinator owns the issue; one active writer executes a
STATUS. A handoff preserves/deactivates the old ID, records the new one and
updates current Owner/session/contact pointers. Idle is not inactive; the STATUS
pins consumption. A new tree needs no JOURNAL: each STATUS owns progress,
evidence, decisions, failures and history; the root STATUS owns overview/focus
and cross-task coordination. Attribution stays pinned in STATUS `Owner:` and
assignment OUTPUT `Execution owner:` (native `ses_…` / Codex UUID identities).

Migration is lazy: migrate only the deprecated issue actively being worked on,
preserving its evidence and unfinished requirements; open status alone never
triggers migration, and there is no mass rewrite. Legacy companions keep their
signed `JOURNAL.md` and immutable transcripts until then.

Before work, read the assigned STATUS AND its immediate parent STATUS: inherited
constraints, interfaces and the outcome the work serves. Read further ancestors
only when required context is unresolved; report missing or conflicting context
rather than guessing. A root assignment has no parent.

Maintain BOTH surfaces in the same session as the work: progress goes to the
STATUS `## Status` section, conclusions and links to the navigator. Read the
contract's navigator and recovery sections before restructuring an issue.

Record findings with verified file/command evidence and the affected analysis.
Record adopted defaults, alternatives, reason and decider; a chat answer alone
is not the durable decision record. Put a multi-step implementation plan in
the owning STATUS `## Contract` before implementation.

New or re-cut tasks MUST have a stable dotted-slug identity, current state,
`Mode: Sync` or `Mode: Async`, execution owner, next action, a measurable
`Done when` criterion in the STATUS and a navigator link. The criterion names an
observable outcome with a verification route, not a restatement of the task;
multi-part acceptance uses a short list. A Sync predecessor gates real
integration: the following task may prepare early against an agreed interface
and temporary stub (label stub-based evidence, replace the stub and check the
real composition before Done), but not integrate for real before the
predecessor finishes. Async tasks may overlap subsequent work.
Validation is always Async: launch checks, continue work, and consume
pending/adverse findings as ordinary repairs without a publication gate. After
each completed research, implementation or testing assignment, the coordinator
ensures an independent Async Auditor reviews that assignment's OUTPUT; ready
next work and publication do not wait. Audit the whole assignment, not every
command; an Auditor never reviews its own work or triggers an audit of its
audit, and an audit of testing consumes the Tester's actual OUTPUT. Role
routing and audit records follow the global roles contract
(`~/.agents/skills/executor-selection/references/roles.md`); the audit is an
INPUT/OUTPUT pair in the same task's `auditor/` folder whose INPUT links the
specific OUTPUT reviewed. The four role folders group assignments; their
existence alone never invents activity.

MUST regenerate the affected queue with `just issues-open` after status or
membership changes; never hand-edit generated `open.md`. Launch
`just issues-check` and `just docs-check` asynchronously for record and link
surfaces; under concurrent wrapper coordinators they never gate a peer's landing.
Keep English artifacts unless the operator requests Russian for that piece.

## Prepare a delegation

Only the coordinator dispatches; a worker that needs a new child task reports
its proposed outcome, boundary and dependency to the coordinator instead of
dispatching or creating the node itself. Before dispatch, read the contract's
task-record section. New dispatches use a mutable assignment INPUT/OUTPUT pair
inside the owning task's role folder, never a required PROMPT/RESPONSE: create
the INPUT with the delegate session, bounded write scope, skills, exact
model/effort, report mode, notification route and OUTPUT target, and link it
from the task STATUS. Skills must be real and live. The dispatch message only
orders reading that INPUT along with the task and parent STATUS. Persist
instruction changes in the INPUT and bump its Revision before steering an active
executor. Read the contract's runtime and session-header sections before an
external launch; use a detached systemd user service where the launch outlives
the turn and record its unit.

No issue or STATUS means no dispatch. The current execution and authorization
policy comes from the operator's global rules; this skill does not select a
provider or grant external actions.

After the report, verify cited evidence and record the synthesis, decision or
divergence and next step in the root STATUS or navigator before another
dispatch or a completion claim. The worker's OUTPUT stays its own report; the
coordinator records consumption separately. Legacy PROMPT/RESPONSE transcripts
remain frozen historical evidence.

## Close or continue

When every task's `Done when` criterion holds and the outcome is recorded, add
`## Result` and `Closed:` under the header and at EOF; move the issue and its
whole companion tree together to `closed/YYYY-MM/` so relative links survive.
Closed task trees need terminal STATUS states. Link the evidence for each
criterion. Regenerate the queue and launch the record checks asynchronously.
Outcomes stay in the issue's records; no separate result file outside the tree.

Keep a navigator compact. When an unresolved problem outgrows the navigator,
move detail into the task ARCHIVE instead of splitting the unresolved task.

Canonical task directories never end in `_PLAN`; STATUS/ARCHIVE are the current Markdown records while legacy PLAN/RESULT pairs stay readable. Deprecated directories remain readable for untouched/frozen issues; migrate only an active issue with links and live assignments coordinated.
