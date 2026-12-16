# Catalog

[Map](README.md) · [Source](../../crates/smilers/src/catalog.rs)

The [picker](picker.md) queries embedded emoji by group and search terms.
History caches per-glyph counts in a hash map. The chart orders used emoji by
descending count with stable catalogue ties. The [store](store.md) owns writes.
Run `cargo test catalog` for multilingual search.
