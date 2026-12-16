# Picker

[Request](../issues/closed/2026-12/6-12-16_Picker.md) · Replace Flemozi on Mod+E.
The picker opens over the desktop, searches offline in Russian and English,
keeps explicit favorites separate from usage counts and copies one intact
emoji on selection. Escape dismisses without copying. No simulated keystrokes.

The frequent tab ranks emoji by the number of times selected in Smilers,
highest first. It excludes unused emoji and uses catalogue order for ties.
Pinning, searching and opening the picker never count as a selection.
Counts and manual pins persist in redb. The ranking includes every used catalogue entry without a recency limit. [Decision](../issues/closed/2026-12/6-12-16_Usage.md).

[Pointer behavior](../issues/closed/2026-12/6-12-16_Hover.md) · While open, the overlay
uses 35% opacity when the pointer is outside and 100% while hovered. Focus loss
preserves the query, tab and selection. Escape, Mod+E or a pick dismisses it.
