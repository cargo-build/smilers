# Journal contract

Task/subtask cross-links in issue navigators and STATUS records show the linked
STATUS's `🔀 Async` or `🎬 Sync` immediately before the link at every depth. Use
`🔀 Async · [STATUS path](...)` or `🎬 Sync · [STATUS path](...)`; keep metadata paths plain.

Retain Coordinator sessions in each issue and Executor sessions in each STATUS:
runtime, native ID, ACTIVE/INACTIVE assignment state, assigned revisions and
handoff context. Multiple historical IDs are expected. Preserve them when
updating current Owner/session/contact fields; never replace their only copy.
One ACTIVE coordinator and at most one ACTIVE execution writer; idle is not
inactive. The coordinator reconciles handoffs and records consumption in the
task STATUS.

Detailed rules for the operations referenced by the project-journal skill. Keep
this file consistent with [doc/issues/README.md](../../../../doc/issues/README.md);
when they disagree, the issue workflow page is the user-facing statement and
this is the operational detail. The generic record contract (naming, fields,
states, revision steering) is owned by the global issues-first workflow's
`references/records.md`; this file keeps the project-specific operational detail.

## Ownership and status

- `Owner:` is the session that owns decisions for the task, normally the
  coordinator. A delegated task names its `Execution owner` in the assignment
  OUTPUT separately; STATUS `Owner:` stays the accountable session.
- One `Status:` line per navigator, from the controlled vocabulary.
- A nonterminal task STATUS with no `Next:` action is not allowed: either name
  the next action or record what evidence is missing (`await`/`NeedInfo`).
- Every STATUS states `Done when`: an observable, verifiable condition that
  decides acceptance. It is the task's definition of done, not a restatement of
  the task. Multi-part acceptance uses a short list. The issue is done when every
  task criterion holds and its evidence is linked from the STATUS records; a
  stated goal not covered by any task needs its own criterion.

## Task records

New work uses one mutable STATUS record per task in the issue's same-stem
companion, with an optional ARCHIVE sibling for moved history:

```text
<y-mm-dd>_<UpperCamelCase>.md         # compact navigator, links every STATUS
<y-mm-dd>_<UpperCamelCase>/
  0_0010_Epic_STATUS.md               # one depth-0 root per companion
  0_0010_Epic_ARCHIVE.md              # optional moved history (returns to STATUS)
  0_0010_Epic/                        # task directory: no record suffix
    researcher/
      0010_Search_INPUT.md
      0010_Search_OUTPUT.md
      0020_Alternatives_INPUT.md
    implementer/.gitkeep
    tester/.gitkeep
    auditor/.gitkeep
    1_0010_Storage_STATUS.md          # subtasks are direct children
    1_0010_Storage/
      researcher/.gitkeep
      implementer/.gitkeep
      tester/.gitkeep
      auditor/.gitkeep
```

Every new task — including leaves — has a same-stem directory with exactly four
lowercase role folders (`researcher/`, `implementer/`, `tester/`, `auditor/`); a
tracked `.gitkeep` retains an otherwise empty folder. Role folders hold
independent `<order>_<Slug>_INPUT.md` / `_OUTPUT.md` assignment pairs — not
subtasks, no added depth; several workers have independent pairs. Subtask STATUS
records stay directly under the parent task directory; task sibling order is
task-local, assignment order is unique and equal-width within its role.
INPUT metadata: Task STATUS (the containing task's STATUS; legacy tasks keep
Task PLAN), Assignment (`<task>.<role>.<Slug>`), Order, Revision, Owner, Mode,
OUTPUT (matching sibling). OUTPUT metadata: Assignment, Input revision,
Execution owner, State, Next for nonterminal states; Done binds the current INPUT
revision with evidence in the body. A missing OUTPUT is valid before work starts.
The coordinator links each INPUT from the task STATUS. Old direct-child trees,
legacy PLAN/RESULT pairs and `_PLAN/` containers remain read-only compatibility
for frozen records: partial role folders and misplaced INPUT/OUTPUT records are
rejected rather than guessed. A task never holds both a STATUS and a PLAN/RESULT
pair, nor both canonical and deprecated child containers.

Depth/order are uppercase hex (`0`, `A`, `10`; orders four digits or wider,
equal width among siblings, unique per parent); the Slug is `[A-Z][A-Za-z0-9]*`
and the dotted `Task:` chain matches the root-to-leaf path. STATUS metadata:
Issue, Task, Depth, Order, Revision, Parent (except at depth 0), Archive
(optional), Owner, Mode, Kind, State, Consumed, Next for InProgress/await, and
View/Focus at depth 0; the sections are nonempty `## Contract` and `## Status`.
Done requires the current Revision, evidence in the Status section and its
`Outcome:` line (a convention `issues-check` does not yet enforce); an ARCHIVE
names its Task and STATUS back. Legacy PLAN metadata: Issue, Task, Depth, Order,
Revision, Parent, Owner, Mode, Kind, RESULT; legacy RESULT metadata: Task,
Plan revision, Execution owner, State, Next, with the root carrying
Mode/Focus. No JOURNAL is required for new trees.

A result outlives its working copy. When `State` turns `Done`, `## Status`
carries one `Outcome:` line saying where the result lives, written before any
task copy is forgotten ([workspaces](workspaces.md)):

- `Outcome: merged — <line> <commit>, <timestamp>`: the work reached `dev`,
  `beta`, `main` or `prod`.
- `Outcome: asset — <link>, not merged`: a result that is ready without a
  merge — a report, a capture, a generated file kept in this repository.
- `Outcome: research — <link>, <N> evidences; open: <what could not be
  established, or none>`: the research report, how many evidences it found and
  what stayed unknown.
- `Outcome: none — <reason>`: nothing of the task survives its copy.

Migration is lazy: only the deprecated issue actively being worked on is
migrated, preserving evidence and unfinished requirements; open status alone
never triggers migration. Legacy companions keep their signed JOURNAL.md,
HISTORY.md and PROMPT/RESPONSE transcripts, validated as before.

Decomposition stops at a coherent contract with explicit interfaces, a distinct
useful outcome and sufficient acceptance evidence; internal steps stay in the
same STATUS. No fixed depth cap, no pass-through parents, no node per command,
file or function; each parent tracks its direct children and verifies their
composed outcome. Parent links describe tasks, not agent authority: the
coordinator is the sole orchestration parent at every depth and the only actor
that navigates depth, creates/reparents task nodes and dispatches workers.
Executors propose needed children (outcome, boundary, dependency) to the same
coordinator and continue independent authorized work; they never delegate
recursively or create an independent orchestration subtree.

Before work, every executor reads its assigned STATUS AND the immediate parent
STATUS (inherited constraints, interfaces, the outcome served); deeper ancestors
only for unresolved context. A root assignment has no parent. A Sync predecessor
gates real integration, not early preparation: the following task may prepare
against an agreed interface and temporary stub, labeled as stub-based evidence,
and must replace the stub and check the real composition before Done.

## Live task records and recovery

1. Read the complete navigator first, separately from large linked files.
2. Retrieve any omitted range rather than assuming what it said.
3. Read the assigned STATUS, its immediate parent STATUS and the records the
   navigator links.
4. Reconcile: does the working tree, queue and any worker state match the
   navigator? Record the mismatch in the owning STATUS before acting.
5. Retire superseded procedural checklists against current policy; unfinished
   functional requirements stay open.

A context that opens with the compaction-checkpoint markers (`## Objective` …
`## Important Context`) was compacted: re-read the owning issue before acting.

## Isolated workspaces

Repository kind decides placement; read [workspaces](workspaces.md). Private
wrappers use their primary copy and main without task branches/workspaces of
their own; several coordinators may share it and write distinct records
concurrently, and record-only changes need no landing gate. The task copies of
the repositories under `repos/` live in the wrapper's `repos/jj-workspaces/`;
a copy whose commits are all in `dev`, `main`, `prod` or `beta` is merged, and
`just workspaces-clean` forgets only merged copies. A standalone source keeps
its own placement and integration rules.

## Dispatch records

Every new dispatch is a mutable assignment INPUT/OUTPUT pair in the owning task's
role folder. The task STATUS carries the contract; the INPUT carries the delegate
session, coordinator session/contact, workdir, role, skills, bounded write scope,
model, reasoning effort, OUTPUT target, report mode and notification route
required by the harness dispatch contract. The OUTPUT is the worker's full
report, not a summary by the coordinator; the coordinator records consumption
separately. A transport error does not authorize a different provider or a fresh
model draw.

Historical dispatches keep their immutable pair in the issue companion:

```text
<HHhMMmSSs>_PROMPT-<slug>.md      # immutable assignment
<HHhMMmSSs>_RESPONSE-<slug>.md    # complete returned report
```

Legacy PROMPT/RESPONSE bodies are frozen evidence, validated for pairing and
ownership as before; new dispatches never require them.

## Priority queue

`doc/issues/open.md` is generated by `scripts/issues-open.py` from the `Status:`
lines. `HOTTEST` is capped at two; the generator fails above that. Idle
suggestions are printed to the console and never written into the view.

## Closure and history

- Close an issue only when every task's `Done when` criterion holds with linked
  evidence: `mv` the navigator and its whole companion tree under
  `doc/issues/closed/YYYY-MM/`, add `Closed: <timestamp>` and `## Result` to the
  navigator. Relative record links survive the move; closed task trees need
  terminal STATUS states.
- A closed issue stays reachable by link; never rewrite its history.
- Historical JOURNAL, PROMPT/RESPONSE bodies, legacy PLAN/RESULT pairs and closed
  trees are evidence, not current instructions.

## Verification

| Command | Checks |
|---|---|
| `just issues-check` | navigator fields, task record binding, slice states, legacy journal/transcript pairing |
| `just docs-check` | local Markdown links, anchors, queue freshness, pending OUTPUT and legacy RESULT targets |
| `just records-check` | both record checks above; advisory under concurrent wrapper coordinators |
| `just gate` | wrapper: every source's own gate and the wrapper/source boundary; standalone: also queue and documentation links |

A check failure is repaired as ordinary work. It does not block another
coordinator's records or an unrelated slice, and it is never "fixed" by weakening
the check to match the artifact. Wrapper record-only changes need no landing gate.

Canonical task directories never end in `_PLAN`; STATUS/ARCHIVE are the current Markdown records while legacy PLAN/RESULT pairs stay readable. Deprecated directories remain readable for untouched/frozen issues; migrate only an active issue with links and live assignments coordinated.
