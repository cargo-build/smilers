# Usage

Issue: ../6-12-16_Usage.md
Task: Usage
Depth: 0x0
Order: 0x0010
Revision: 1
Owner: Codex 01a27b99-1112-7343-9750-c46bb131d00f
Mode: Sync
Kind: task
State: Done
Consumed: 1
View: overview
Focus: 0_0010_Usage_STATUS.md

ACTIVE: Codex 01a27b99-1112-7343-9750-c46bb131d00f
INACTIVE: none

## Contract

Goal: Persist uncapped per-glyph usage in current redb. Keep manual pins separate.
Done when: More than 36 distinct selections survive restart in descending frequency order, migration runs once, and the installed picker uses redb.

## Status

[Preparation](../6-12-16_UsagePrep.md) ready. Adapt catalog and picker, add
transactional storage, remove the clock UI and revise the Niri guide. The
registry index and local cache both contain redb 5.0.1. Estimate 15 minutes.

Passed just prepare and the restart regression with 57 distinct emoji.
The import test verifies malformed input rollback, successful retry and no
double import. The picker now uses an in-memory HashMap and redb 5.0.1
tables for counts and pins. No existing JSON was present on this host.
After just install and restart, PID 729830 held usage.redb open and matched
the installed binary. No live input was injected. The Niri guide no longer
describes a clock tab.
