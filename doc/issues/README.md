# Issue journal

[Open queue](open.md) · [Journal skill](../../.opencode/skills/project-journal/SKILL.md)

Each operator objective or epic has ONE owning issue: a compact navigator at
`open/y-mm-dd_UpperCamelCase.md` (the year's final digit, e.g.
`6-11-13_FocusWorkflow.md`) with `Opened:`, a controlled `Status:`, `Owner:`
and `Contents:`; the full `Opened:` timestamp must agree with the filename
date. Legacy `YYYY-MM-DD_HHhMMmSSs_<kebab-slug>.md` navigators stay readable.
Investigation, bonus tasks and follow-ups nest inside
it as task records; a second issue needs a genuinely independent objective or an
explicit operator request. The navigator links every task STATUS; detail lives in
the records, not in the navigator.

New work uses one mutable STATUS record per task in the issue's same-stem
companion: `<depth>_<order>_<Slug>_STATUS.md`, with optional moved history in the
`<depth>_<order>_<Slug>_ARCHIVE.md` sibling. Every new task, including leaves,
also has a same-stem directory `<depth>_<order>_<Slug>/` (no record suffix) with
exactly four lowercase role folders — `researcher/`, `implementer/`, `tester/`,
`auditor/`; a tracked `.gitkeep` keeps an otherwise empty folder. Role folders
hold independent `<order>_<Slug>_INPUT.md` / `_OUTPUT.md` assignment pairs (no
added depth); subtask STATUS records stay direct children of the task directory.
Assignment order is unique within its role; task sibling order stays task-local.
`## Contract` holds the current goal and acceptance evidence, `## Status` holds
where the work actually is. Legacy PLAN/RESULT pairs, old direct-child trees and
`_PLAN/` containers stay readable as frozen compatibility; one task never holds
both a STATUS and a PLAN/RESULT pair, and partial folders or misplaced
INPUT/OUTPUT records are rejected. Decomposition stops at coherent
contracts with a distinct useful outcome and acceptance evidence; internal
steps stay in the same STATUS, with no pass-through nesting. Only the coordinator
creates task nodes and dispatches workers; executors propose needed children
and never delegate recursively. The generic tree, navigation and record
contract belong to the global issues-first workflow
(`~/.agents/skills/issues-first/SKILL.md` and its
`references/records.md`); this page keeps the project-specific queue, closure
and checks. A new tree needs no JOURNAL: each STATUS owns its progress,
evidence, decisions and history, and the root STATUS owns overview/focus and
cross-task coordination. Legacy companions (signed `JOURNAL.md`, immutable
PROMPT/RESPONSE transcripts) remain valid evidence; migration is lazy — only
the deprecated issue actively being worked on is migrated, never all open
issues.

The queue in [open.md](open.md) is generated from the `Status:` lines by
`just issues-open`. Never edit it by hand; on a conflict, regenerate.

## Status vocabulary

| Status | Meaning |
|---|---|
| `HOTTEST` | The operator's focused pair; at most two in the queue |
| `HOT-InProgress` | Active work in its own workspace |
| `HOT-TODO` | Next in line |
| `TODO` | Backlog |
| `Blocked-OnOperator` | Needs a decision or action only the operator can give |
| `NeedInfo` | Accrues evidence; no agent action until it matures |
| `Stale` | Text drifted from reality; revise before acting |
| `ClosePretendent` | Closing candidate; closing still follows the ritual |

## Slice and task states

Every task/subtask cross-link in the issue or any task STATUS visibly prefixes
the target's mode: `🔀 Async · [STATUS path](...)` or
`🎬 Sync · [STATUS path](...)`. This applies at every depth. A Mode field inside
the target or a suffix elsewhere does not replace the prefix.

The issue retains every coordinator ID and each task STATUS retains every executor
ID in ACTIVE/INACTIVE rosters. Preserve previous IDs on handoff and keep the current
owner/contact explicit. Idle is not inactive; assigned and consumed revisions
remain separate evidence.

Navigator slices keep the markers `📌 TODO` · `⏳ InProgress` · `✅ Done` ·
`❗️ Blocked` · `❌ Rejected`. Task STATUS records use
`todo|InProgress|Done|await|rejected`; a nonterminal STATUS names its `Next`
action. `Mode: Sync` gates the following task's real integration; that task may
still prepare early against an agreed interface and temporary stub. `Mode:
Async` may overlap. Queue priorities above stay separate from task states.

## Definition of done

The issue is done when every task's `Done when` criterion holds and the
outcome is recorded. Each STATUS carries that evaluable share; multi-part work
uses a short list rather than one vague sentence. If no task criterion proves
the issue's stated goal, add a task or criterion that does.

A useful criterion is:

- **Observable:** it names an outcome or artifact, not an activity.
- **Verifiable:** a command, test, measurement, file or link can show it.
- **Decisive:** it passes or fails without interpretation.
- **Distinct from the task:** "implement X" is the task; "Y accepts X within
  tolerance Z, verified by check C" is the criterion.

A criterion that cannot be evaluated is not a definition of done. Rewrite it or
record the missing evidence as a gap; do not mark the slice done.

## Lifecycle

1. Create the navigator and companion together; write the root STATUS with its
   `Done when` criterion and link every task STATUS from the navigator.
2. Put progress, evidence, decisions and negative results in the task STATUS
   `## Status` section (the root STATUS for shared history) — not in the
   navigator, which stays a map of tasks. Legacy issues keep their signed
   journal until migrated.
3. Regenerate the queue whenever status or membership changes.
4. Close solved issues under `closed/YYYY-MM/` with `Closed:` and a `## Result`
   section in the navigator; move the navigator and its whole companion tree
   together so relative links survive, and link the evidence for every
   `Done when` criterion. Closed task trees need terminal STATUS states.

`just issues-check` validates the structure; `just docs-check` validates links.
Both are advisory when run directly: a failure is repaired as ordinary work, not
a gate that blocks unrelated progress. Standalone projects still require a fresh
queue and links at landing because their `just gate` includes both; wrapper
record changes have no landing gate.

## Workspaces

This project keeps coordination in its primary copy on main.
Source repositories usually isolate independent writers in task workspaces under
their own placement rules. Read [workspaces](../../.opencode/skills/project-journal/references/workspaces.md)
before creating, borrowing or removing a copy.

Canonical task directories never end in `_PLAN`; STATUS/ARCHIVE are the current Markdown records, while legacy PLAN/RESULT pairs remain readable. Deprecated directories remain readable for untouched/frozen issues; migrate only an active issue with links and live assignments coordinated.
