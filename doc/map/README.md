# Source map

Entry point for the project's responsibility → architecture → implementation →
verification contract. The map is maintained with the code: a change that moves
a declaration, a module or an interface updates this tree in the same task.

**Selected depth:** contracts only until the source-map tooling lands; measured
per-function lines and tokens join this tree with that tooling.

**Scope:** `crates/` — application code. Tests and fixtures are outside the
measured source scope; test behavior is linked from the module cards.

## Desired behavior of the whole system

smilers <one sentence: the system's contract>. Desired behavior is
owned by [declarations](../rules.md); this map binds it to code.

| Contract | Owner | Binding |
|---|---|---|
| <responsibility> | <crate or module> | <path or card> |

## Working rules

- One card per crate or module under `doc/map/`.
- A card names its responsibility, its public surface and the declarations it serves.
- Generated views are never behavioral test evidence.
