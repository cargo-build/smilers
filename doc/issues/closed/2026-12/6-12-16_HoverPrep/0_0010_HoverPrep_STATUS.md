# HoverPrep

Issue: ../6-12-16_HoverPrep.md
Task: HoverPrep
Depth: 0x0
Order: 0x0010
Revision: 1
Owner: Codex 01a27b99-1112-7343-9750-c46bb131d00f
Mode: Sync
Kind: task
State: Done
Consumed: 1
View: overview
Focus: 0_0010_HoverPrep_STATUS.md

ACTIVE: Codex 01a27b99-1112-7343-9750-c46bb131d00f
INACTIVE: none

## Contract

Goal: Inspect [pointer opacity](../6-12-16_Hover.md) ownership.
Done when: Existing dismissal and hover mechanisms are identified.

## Status

Ready. No structural cleanup. Picker hides on activation loss and owns the
root surface. GPUI refreshes on Wayland enter and leave. Preserve the existing
socket toggle, explicit dismissal, selection and store.
