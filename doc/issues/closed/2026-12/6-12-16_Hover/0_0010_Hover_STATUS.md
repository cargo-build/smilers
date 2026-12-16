# Hover

Issue: ../6-12-16_Hover.md
Task: Hover
Depth: 0x0
Order: 0x0010
Revision: 1
Owner: Codex 01a27b99-1112-7343-9750-c46bb131d00f
Mode: Sync
Kind: task
State: Done
Consumed: 1
View: overview
Focus: 0_0010_Hover_STATUS.md

ACTIVE: Codex 01a27b99-1112-7343-9750-c46bb131d00f
INACTIVE: none

## Contract

Goal: Keep the picker mapped when the pointer leaves and fade to 35 percent.
Done when: The transparent root follows the window hover flag, explicit dismissal remains and the installed build passes checks.

## Status

[Preparation](../6-12-16_HoverPrep.md) ready. Update WindowOptions and
Picker rendering, remove focus-based dismissal, verify both alpha values.
Niri config stays unchanged. Estimate five minutes.

GPUI-CE 0.3.0 Wayland client.rs:2487,2511 supplies enter/leave. GPUI window.rs:2557
refreshes after updating the hover flag. Picker uses 1.0 on enter and 0.35
outside on a transparent surface. No activation-loss dismissal remains.
Reviewed Niri window 159, PID 777575 on RTX 3050. The unfocused window
remained mapped. FFmpeg alphaextract at (4,4) returned 89/255. The enter
branch was inspected in source only. No global pointer input. Verified
the installed process hash and restored the normal floating rule.
