# smilers

<One sentence about the project.>

## Navigation

- [Agent router](AGENTS.md) — constraints, skills, workspaces.
- [Documentation hub](doc/README.md) — roadmap, issues, rules, map, reference.
- [Issue queue](doc/issues/open.md) — generated priorities.

## Working here

```sh
direnv allow            # devShell from flake.nix
just build              # cargo build
just prepare            # regenerate the queue, then run the project gate
just deps-update        # update Cargo requirements and Cargo.lock, then prepare
just gate               # docs, fmt, clippy and tests
just records-check      # issue records and documentation links
just workspace-new <task>   # task workspace <project>_<task> under repos/jj-workspaces/
```

The Rust toolchain is the operator's rustup install; the flake supplies native
libraries and `just`. Work lands on `main` through a jj change, never through
`git add`/`commit`.

For `just deps-update`, use a [cargo-edit](https://github.com/killercup/cargo-edit#installation)
binary or run `cargo install --locked cargo-edit --bin cargo-upgrade` with a
compiler supported by cargo-edit. Keep the project's selected Rust toolchain
and declared minimum when installing the tool.
The updater changes dependency requirements and resolution and stops at the first
failure. Before completing the update, review skipped releases, the effective
toolchain and declared minimum Rust version, and migrate affected APIs if needed.
