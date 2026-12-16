# Picker

[Map](README.md) · [Source](../../crates/smilers/src/picker.rs)

Picker owns selection, tab and displayed page. [Search](search.md) changes
reset the selection. [Catalog](catalog.md) supplies filtered rows and history.
Right-click toggles a pin. Selection copies the intact glyph, updates history
and closes. Check the first and last pages and the empty favorites state.

GPUI refreshes the transparent Wayland surface on pointer enter and leave.
Picker sets root opacity from window hover independently of keyboard focus.
Check that moving away and back preserves the query and selected item.
