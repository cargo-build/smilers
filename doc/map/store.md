# Store

[Map](README.md) · [Source](../../crates/smilers/src/store.rs)

Store opens usage.redb and imports legacy JSON once when initializing the
tables. Each copy commits one glyph counter. Pin edits preserve manual order
independently. The [catalogue](catalog.md) cache changes only after commit.
Run `cargo test store` for restart, ordering, import retry and idempotence.
