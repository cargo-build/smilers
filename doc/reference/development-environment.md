# Development environment

- **Flake:** `flake.nix` carries the usual native dependencies of a Rust build
  — `pkg-config` and `openssl` first, without which most projects do not
  build — the runtime libraries of a GUI application (Wayland/X11, Vulkan/GL,
  fonts, audio, TLS), `just` and the gate's Python scripts, so that a new
  project builds as generated. A build that lacks something gets it added to
  `flake.nix`; never a `shell.nix`. It does not install `cargo`/`rustc`: the
  operator's rustup toolchain stays authoritative, so `clippy` and `rustc` are
  always the same build.
- **Builds:** no `jobs =` and no `-j`: Cargo takes every thread. A debug build
  of the workspace's own crates carries no optimization and no debug info
  (`[profile.dev]`), the dependencies are optimized (`[profile.dev.package."*"]`).
- **direnv:** `.envrc` uses `use flake` and sources `.envrc.local` when
  present.
  A task copy selects its repository's `target/` through `CARGO_TARGET_DIR`
  there.
- **Gates:** `just fmt-check`, `just clippy`, `just test`, `just issues-check`
  and `just docs-check`; `just gate` runs the code checks, the queue and the
  documentation links, and `just records-check` audits records.
- **GUI launches on nxos:** NVIDIA through `nvidia-offload`; verify the adapter
  in the run receipt. Load `~/.agents/skills/desktop-windows/SKILL.md` before a
  launch: tiled window, no operator-focus steal, one gentle sound after it
  appears.
- **Rendering evidence:** a compositor screenshot of the live window, inspected
  with a vision-capable executor. A capture nobody looks at is not evidence, and
  in-app buffer dumps prove state, not GPU output.
- **Heavy jobs:** what exceeds ~1–2 GiB or three minutes runs in a task-owned
  `systemd-run --user --scope --unit=<name>` with `nice`/`ionice`; the machine
  schedules the load itself.
- **Version control:** `jj`; read diffs with `git diff`. `main` is the
  integration line.
