# smilers documentation

Entry point for people and agents. Start with the [roadmap](roadmap.md) for the
next milestone, the [issue queue](issues/open.md) for current work and the
[agent router](../AGENTS.md) for how work is carried out.

## Read in this order

| Destination | What it owns |
|---|---|
| [Roadmap](roadmap.md) | Milestones and the current step |
| [Issue queue](issues/open.md) | Generated priority queue; regenerate with `just issues-open` |
| [Issue workflow](issues/README.md) | Navigators, task records, transcripts, closure |
| [Declarations](rules.md) | Desired behavior declarations and provenance |
| [Map](map/README.md) | Architecture and responsibility-to-source bindings |
| [Glossary](glossary/README.md) | Terminology |
| [Development environment](reference/development-environment.md) | Flake, toolchain, GUI launches, heavy jobs |
| [Agent router](../AGENTS.md) | Constraints, skills, workspaces |

## Working destinations

| Write destination | What MUST be recorded there |
|---|---|
| `doc/rules/NNNN-DECL-*.md` | Accepted desired behavior with provenance |
| `doc/issues/open/<y-mm-dd>_<Slug>.md` | Compact task navigator with controlled status (legacy timestamped names stay readable) |
| `doc/issues/open/<same-stem>/<depth>_<order>_<Slug>_STATUS.md` | Task contract (`## Contract`) and current state/evidence (`## Status`) |
| `doc/issues/open/<same-stem>/<depth>_<order>_<Slug>_ARCHIVE.md` | Moved, non-current history returning to its STATUS |
| `doc/issues/open/<same-stem>/<depth>_<order>_<Slug>_PLAN.md`, `_RESULT.md` | Legacy task records: read compatibility for frozen and untouched trees |
| `doc/issues/open/<same-stem>/JOURNAL.md`, `*_PROMPT-*.md` / `*_RESPONSE-*.md` | Legacy evidence: signed journals and immutable dispatch transcripts |
| `doc/issues/open.md` | Generated queue — never edited by hand |
| `doc/issues/assets/` | Task-owned binary evidence linked from the owning record |
| `doc/reference/` | Reusable findings and procedures linked from the owning issue |
| `doc/map/` | Responsibility contracts and source bindings |
| `AGENTS.md`, `.opencode/skills/` | Constraints and conditional procedures |

## Conventions

- `doc/` means documentation, never documents.
- Written artifacts are English.
- A documented capability is not an implemented one: use the map's coverage
  state and the issue status, never prose alone.
