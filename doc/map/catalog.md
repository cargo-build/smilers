# Catalog

[Map](README.md) · [Source](../../crates/smilers/src/catalog.rs)

The [picker](picker.md) queries embedded emoji by group and search terms.
History ranks the frequent tab by descending lifetime count, maintains manual pins, deduplicates recent picks and replaces JSON atomically.
Run `cargo test catalog` to check multilingual search and persistence.
