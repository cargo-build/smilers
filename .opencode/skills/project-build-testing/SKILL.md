---
name: project-build-testing
description: "Verify smilers Cargo builds, launch the application surface on nxos, run heavy jobs safely and keep source provenance. Use before builds, GUI launches, toolchain changes, heavy runs or platform claims."
---

# Project build and testing

MUST verify the task feature with `jj --ignore-working-copy log -r '@ | @-'`
(or `jj st`) before editing or building: `@` sits on the task feature bookmark,
or nothing is edited. A stale `target/` binary runs old code: a changed binary
requires `cargo build`, not `cargo check`, before launching; verify which
binary and process actually runs.

Load [project-journal](../project-journal/SKILL.md) for the owning issue.

## Heavy jobs and the shared laptop

Heavy commands — cold GUI builds, full dependency graphs, large captures — can
exceed the ~1–2 GiB or three-minute inline threshold:

- Task-owned transient systemd user unit:
  `systemd-run --user --scope --unit=<name> -- nice -n 10 ionice -c3 <cmd>`;
  never the terminal scope (`setsid`/`&` do not change the cgroup, and an OOM
  kill takes the whole scope).
- Measure memory with a short run before scaling up; the machine schedules the
  load itself.
- No fixed RSS ceilings without an explicit task requirement.

## GUI launches on nxos

- Default to NVIDIA through `nvidia-offload`; integrated GPU only through an
  explicit token. Verify the adapter in the run receipt.
- Load `~/.agents/skills/desktop-windows/SKILL.md` first: tiled window, no
  operator-focus steal, one gentle sound after the window appears.
- Launch the binary through the environment that built it (same shell or unit);
  a copied binary outside it can fail on missing Wayland/Vulkan libraries.
- Captures for visual evidence: `niri msg action screenshot-window --id <id>`
  for the requested window only; link images from `doc/issues/assets/` in the
  owning task STATUS (or legacy journal).
- Inspect every capture with a vision-capable executor; a capture nobody looks
  at is not evidence. A "renders correctly" claim needs the compositor surface,
  not an in-app buffer dump: a dump proves state, not GPU output.

## Source provenance

Sibling jj workspaces sharing one `target/` can silently reuse another
workspace's artifacts: a "Fresh" cargo line does not prove which source ran.
For pure checks, use a task-owned private `CARGO_TARGET_DIR`; when reusing a
shared target after a sibling, touch the actual crate roots and verify the
`Compiling` lines name this workdir, then record source and executable
identity. Preserve a mismatched run as a negative result.

## Reproduce → cause → repair

Reproduce an observed failure with the exact command, establish the cause from
evidence (logs, run receipts, digests), then verify the scoped repair. A
focused smoke check of the changed workflow beats a full-matrix replay; expand
coverage only for an observed failure, a materially changed contract or an
explicit request.
