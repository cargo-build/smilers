# Picker

Issue: ../6-12-16_Picker.md
Task: Picker
Depth: 0x0
Order: 0x0010
Revision: 1
Owner: Codex 01a27b99-1112-7343-9750-c46bb131d00f
Mode: Sync
Kind: task
State: Done
Consumed: 1
View: overview
Focus: 0_0010_Picker_STATUS.md

ACTIVE: Codex 01a27b99-1112-7343-9750-c46bb131d00f
INACTIVE: none

## Contract

Goal: Replace Flemozi on Mod+E with a Rust GPUI-CE picker.
Done when: The binary opens on Wayland, favorites persist in tests, the Niri config validates, Flemozi is removed and project gates pass.

## Status

[Preparation](../6-12-16_PickerPrep.md) ready. Estimate 2.5–5 hours.
Adapt Boethos search input without coupling the projects. Add a bilingual local
catalogue and durable favorites/history under crates/smilers. Connect the GPUI
window to a resident process for fast reopening. Install locally, migrate the
Niri binding and README, then retire only the requested Flatpak.

Operator added frequency ranking. Extend History with counts keyed by intact glyph,
preserving older JSON and leaving manual pins and recent order independent.
Verify descending order, retention beyond recent eviction and save/load.

Completed on nxos. The initial build stopped with SIGTERM, cause unknown.
A detached build reused the cache. Cloning the focus handle before focus()
resolved E0502. Recreating the window took 1524 ms in a loaded session.
The resident process now unmaps and remaps the same window and starts hidden.
Noto Color Emoji fixed monochrome fallback. Excluded nine Emoji 18 records
missing in this host font. Reviewed the final 480×436 Niri surface, window 147.
The preloaded binary reported RTX 3050 and mapped windows 147 and 148
under PID 717938 with original focus preserved. Measured 18.1 and 219.6 ms
from invocation to Niri IPC visibility. No stable sub-50 ms guarantee.
SHA-256 of installed executable and /proc/717938/exe matched
30d14e86e132ce02982fe96f7993c4f0dbae6aa5fb6f144b8447b8a3db915324.

just prepare passed formatting, Clippy, documentation and four catalog tests
including frequency, pins, recency, bilingual lookup and JSON persistence.
Niri validated and loaded the focused floating rule and Mod+E binding.
The unfocused test route avoided global input, so live focused selection
and clipboard delivery were not exercised. Flatpak list and ps no longer
include dev.krtirtho.Flemozi. Its data directory remains.
