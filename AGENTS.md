# AGENTS.md — smilers

<One paragraph: what this project is, what it is for, and what it is not.>

**Stack:** <languages, runtimes, key crates/libraries.>

**Read first:** [documentation hub](doc/README.md) for destinations,
[roadmap](doc/roadmap.md) for the next step, [issue queue](doc/issues/open.md)
for current work, [project-journal](.opencode/skills/project-journal/SKILL.md)
before task artifacts.

## Workflow

The project follows the maintained `~/src/pet` workflow: **issues-first,
skills-first, map-first**.

- **Issues-first.** Every non-trivial objective or epic has ONE owning issue: a
  navigator under `doc/issues/open/<y-mm-dd>_<Slug>.md` linking STATUS task
  records in its same-stem companion. Investigation, bonus tasks and
  follow-ups nest inside it; a second issue needs a genuinely independent
  objective or an explicit operator request. Every task STATUS carries a
  measurable `Done when` criterion; the issue is done only when all criteria
  hold with evidence in the STATUS records. New trees need no JOURNAL; legacy
  journals and transcripts stay valid evidence, and migration is lazy (only the
  issue actively being worked on). Read the [issue workflow](doc/issues/README.md),
  then update navigator and records in the same session. Regenerate the queue
  with `just issues-open`; `doc/issues/open.md` is generated and never
  hand-edited.
- **Skills-first.** Before nontrivial noncoding work, find the established
  procedure (global `~/.agents/skills/`, then project `.opencode/skills/`);
  extend the owning skill when the work exposes a gap instead of inventing a
  parallel procedure.
- **Map-first.** Desired behavior lives in [doc/rules](doc/rules.md); the
  architecture and its source bindings live in [doc/map](doc/map/README.md).
  A change that moves a declaration or a module updates the affected card and
  its measured functions in the same task.

Desired behavior and execution status are separate: declarations state what is
accepted as true of the product, issues say what is being done, the map binds
them to code.

## Workspaces

One writer per working copy. Independent writers use a jj workspace under
`repos/jj-workspaces/<project>_<task>/` inside this project, never a sibling
or `/tmp` copy:

```sh
just workspace-new <task> [revision]
```

The copy is named after the repository and the task, joined by an underscore.

The workspace is an ignored directory of this repository, not a second
repository: it never gets its own `jj git init` or a bookmark of its own. The
recipe resolves the primary, installs `repos/jj-workspaces/AGENTS.md` from the
maintained placement rule, shares this project's `target/` through
`.envrc.local` and refuses to run `jj workspace add` twice. Remove a finished
workspace with `jj workspace forget <project>_<task>` and delete the
directory.

## Version control

`jj` only: never `git add`, `commit`, `checkout`, `push`, `pull` (a read-only
`git rev-parse` is fine). Use `jj st`, `jj log`, `jj describe`, `jj new`,
`jj bookmark set`. After `jj describe` immediately `jj new`. Read diffs with
`git diff`, never `jj diff` (ANSI output is not readable).
Task bookmarks use `feat/` or `fix/` per project rules, never `feature/`.
This scaffold starts with `main`; an established project's own integration/release
scheme (`dev`, `prod` or other names) remains authoritative.

## Verification and completion

`just gate` is the minimum before landing: formatting, clippy with
`-D warnings`, tests, generated queue and documentation links.
`just records-check` validates issue records and links; its failures are repaired
as ordinary work.
Use `just prepare` to regenerate the queue before the gate. For an explicit
dependency update, read the [maintenance commands](README.md#working-here).
Verify upstream releases, including skipped dependencies, and reconcile the
selected Rust toolchain. Check `rustup show active-toolchain` and `rustc -vV`
from this root. Preserve the approved backend and declared minimum Rust version.
Review the manifest and lockfile diffs, migrate affected APIs and rerun
`just prepare` before completion.
Load
[project-build-testing](.opencode/skills/project-build-testing/SKILL.md) before
Cargo builds, GUI launches, heavy runs and platform claims.

Work is complete when it reaches `main`, not when a branch is pushed. Landing
happens in the same session as soon as the applicable gate passes; wait only for a
non-trivial conflict, a failed gate in your own scope or an explicit operator review
request.

## Shared laptop

Heavy commands (over ~1–2 GiB, or expected to run longer than about three
minutes) run in a task-owned transient systemd user unit; the machine schedules
the load itself. Never limit Cargo's jobs (`-j`, `jobs =`):
a debug build of the workspace's own crates carries no optimization and no debug
info, the dependencies are optimized.

## Executor routes

Dispatch policy, model restrictions and record discipline come from the
operator's global rules and `~/.agents/skills/executor-selection/SKILL.md`.
Every new dispatch keeps a mutable assignment INPUT/OUTPUT pair for a task STATUS
in the owning issue companion; historical PROMPT/RESPONSE transcripts remain
frozen evidence.

| Entry | When to read |
|---|---|
| [Documentation hub](doc/README.md) | destinations and reading order |
| [Roadmap](doc/roadmap.md) | milestones and the next step |
| [Issue queue](doc/issues/open.md) | generated priorities (`just issues-open`) |
| [Issue workflow](doc/issues/README.md) | navigators, task records, transcripts, closure |
| [Declarations](doc/rules.md) | desired behavior with provenance |
| [Map](doc/map/README.md) | architecture and source bindings |
| [Glossary](doc/glossary/README.md) | terminology |
| [Development environment](doc/reference/development-environment.md) | flake, toolchain, GUI launches |
| [project-journal](.opencode/skills/project-journal/SKILL.md) | issues, workspaces, task records, closure, recovery |
| [project-build-testing](.opencode/skills/project-build-testing/SKILL.md) | before builds, GUI launches, heavy runs, platform claims |

## Written artifacts

English only. `doc/` means documentation. Russian appears only when the operator
supplies it as a quotation and asks for it to be preserved verbatim. Keep
relative links valid: `just docs-check` fails on a broken local link or a stale
issue queue.
