# Workspaces — setup, merge preparation, hygiene

Companion to the root `AGENTS.md` workspace rule; this reference carries the
exact procedure.

## Placement and creation

All task working copies live in `/home/wave/src/pet/smilers/repos/jj-workspaces/<project>_<task>/`;
the
primary `/home/wave/src/pet/smilers/` remains the integration home. This includes research,
read-only verification and build-artifact workspaces. The container is an
ignored directory inside the project, so an agent starting in the project sees
it instead of guessing a sibling path.

MUST resolve the primary with `jj workspace root --name default`; parsing
`jj workspace list` is unsafe because its paths are relative to the caller and
its formatting is configurable. Invoke the primary's current recipe:

```sh
just --justfile /home/wave/src/pet/smilers/justfile workspace-new <task> [revision]
```

`<task>` is one directory-name component — letters, digits, dots and dashes,
no underscore; the copy is `repos/jj-workspaces/<project>_<task>/` and
`[revision]` defaults to `main`.
The recipe creates `repos/jj-workspaces/`, installs its placement `AGENTS.md`
symlink from `references/workspace-AGENTS.md`, adds the workspace and
initializes it through the primary's own recipe, so a workspace created from an
older revision still inherits current setup. Do not copy shared stores or run
`cargo clean` against the shared cache.

## Integration (in the primary)

Rebase the BRANCH onto the line; never move the primary's `@` onto the branch —
that orphans primary-side commits made since dispatch. The branch gate precedes
EVERY rebase: collapse the branch to ONE commit in its task workspace first, so
a sync rebase conflicts in ONE commit, not a stack.

## Merge preparation (strict order)

```sh
# task workspace — normalize the tip: bookmark on @, final message on it
jj bookmark set feat/<task> -r @
jj describe -m "<final commit message>"
# (1) branch gate — squash to ONE commit BEFORE the rebase:
jj squash --from 'main..feat/<task>' --into feat/<task> -u
# the repository's primary — (2) rebase, MANDATORY whenever the branch is behind main:
jj rebase -s feat/<task> -d @-
# task workspace again (`jj workspace update-stale` if jj calls it stale) —
# (3) close the issue: the doc/issues status edit amends @ and the branch
# stays exactly one commit; launch applicable validation asynchronously
# (4) push the final state when a remote exists:
jj git push --bookmark feat/<task>
# the repository's primary — (5) merge into main:
jj bookmark set main -r feat/<task>
```

The issue closure may equally happen in the last work cycle — the squash folds
it into the final commit either way. A branch already ahead of `main` needs no
rebase; it collapses at merge prep.

Validation always runs Async: record the pinned input and job identity, then
proceed with the next work. Pending or adverse reports are ordinary repair
input, not handoff gates; report actual results without claiming a pending pass.

## Branch gate

BEFORE any rebase onto `main` (mid-task sync or merge-prep alike) the branch
collapses into ONE commit with zero content loss, the single `jj squash` of
step (1), never `jj restore`. With the bookmark at the branch tip, `-u` folds
every commit the branch adds over `main` into the tip: emptied sources are
abandoned automatically, file content stays byte-identical, and the DESTINATION
description is kept — describe the tip first: a bare squash of described commits
opens a description-combining editor and hangs a session. A rewritten bookmark
pushes with the plain `jj git push --bookmark feat/<task>`. No occupancy markers
and no file-claims registry.

## Borrowing an existing workspace

`jj git fetch` when a remote exists; apply the branch gate, rebase onto the
current `main` (or `jj workspace update-stale` if stale), prepare the required
executable, launch proportional validation asynchronously and proceed with the
next work.

## Hygiene after the merge

Before a copy goes, its task STATUS says where the work went: one `Outcome:`
line in `## Status` when `State` turns `Done` — the line, the commit and the
time of a merge, or the path of a result that is ready without one
([journal contract](journal-contract.md)). A copy is the only place that holds
its branch and its working files; the record is what stays.

Done by the OWNING agent itself; another session's workspace is NEVER deleted:

```sh
jj bookmark delete feat/<task>       # then `jj git push --deleted` when a remote exists
jj workspace forget <project>_<task>  # then delete the directory
```

## Relocation checks

Inventory registered workspace names and roots before moving anything.
Preserve already-forgotten physical directories and report already-missing
registered roots; do not recreate, abandon or forget unrelated state. A jj
workspace's `.jj/repo` file resolves relative to `.jj/`, so repair that pointer
when nesting depth changes. Directory relocation does not authorize agent-session
rebinding: report affected live sessions and the new paths.
