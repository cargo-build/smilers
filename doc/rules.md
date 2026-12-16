# Desired behavior — declarations

Declarations here describe what smilers does and why, with their source
decision and provenance. They are informational and advisory, not rules or
obligations: each states accepted behavior in plain declarative language,
without threats, imperative commands or bans. Execution status does not live
here: implemented capability, pending tests and known gaps belong to the owning
issue and the [map](map/README.md).


| Declaration | Statement |
|---|---|
| [Picker](rules/0001-DECL-picker.md) | Select and copy a favorite or matching emoji on Wayland. |

## When a declaration is needed

Write a DECL when a decision changes what the product accepts, preserves,
produces or leaves out — a behavior contract, an asset or evidence boundary, a
model restriction. Write it to the owning task STATUS `## Status` section when the
decision concerns only one task's execution.

A DECL does not encode task progress. If a declaration and the implementation
disagree, the declaration stays and the deviation is recorded as a gap.

## Maintenance

- One file per declaration, numbered `NNNN-DECL-<slug>.md`, English.
- Add the row here in the same change.
- Superseded declarations stay in place with a `Superseded by` line; old task
  records link to them.
- Provenance is a link to the operator statement or the evidence issue.
