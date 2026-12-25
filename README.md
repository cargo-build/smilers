# smilers

A native Wayland emoji picker built with Rust and GPUI-CE. Search locally in English or Russian, pin favorites and copy a single emoji.

## License

Smilers is available under the [MIT License](LICENSE). The embedded
[Emojibase catalog](#data) retains its [own MIT notice](crates/smilers/data/LICENSE).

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

## Desktop use

Run `nix develop -c just install` from the default workspace. This installs
`~/.local/bin/smilers` with the flake's library paths. On nxos, Niri runs
`/home/wave/.local/bin/smilers` on Mod+E. The app ID is
`smilers`. Use a focused floating rule so typing immediately searches.

Niri preloads the picker with `--background` at login. A normal invocation also works from a cold start. Further invocations toggle its window
through `$XDG_RUNTIME_DIR/smilers.sock`. The process stays alive between picks.
After an upgrade, stop the old process before opening the new version. The nxos startup rule selects the RTX 3050 with ZED_DEVICE_ID=25a2 and nvidia-offload.

| Input | Result |
|---|---|
| Type | Search all names and tags, including Russian keywords |
| Arrows, Page Up/Down, wheel | Move the selection or change pages |
| Enter or click | Copy and close |
| Ctrl+D or right-click | Pin or unpin. Pins lead All and have a separate star tab |
| Pointer leaves or returns | Fade to 35% or restore full opacity without resetting the picker |
| Escape or Mod+E | Dismiss |

The 📊 tab ranks selected emoji by lifetime copy count, highest first. Ties follow catalogue order. Pins do not affect counts. Every used emoji remains in the ranking. Counts and favorites
live in `$XDG_STATE_HOME/smilers/usage.redb` (default
`~/.local/state/smilers/usage.redb`). Use a color emoji font such as Noto Color Emoji.
When creating the redb tables, Smilers imports existing counts and pins once from a sibling `history.json`. The legacy file remains untouched.

## Data

[Embedded catalogue](crates/smilers/data/emoji.tsv) derives from
[Emojibase 18.0.0](https://www.npmjs.com/package/emojibase-data/v/18.0.0)
under its [MIT license](crates/smilers/data/LICENSE). The source is
`en/data.json` joined to `ru/data.json` by hexcode, in English source order.
Skip ungrouped records, components (group 2) and versions newer than Emoji 17 for the installed Noto font. Columns are group, emoji,
English label and the lowercased Russian label plus English and Russian tags
with Cyrillic yo folded to ye. No network request is needed to search.
