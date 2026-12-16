# Search

[Map](README.md) · [Source](../../crates/smilers/src/search.rs)

SearchField exposes text and focus to the [picker](picker.md) and emits
SearchChanged. GPUI handles text input through UTF-16 ranges, translated
to Rust string boundaries. Check Cyrillic input, paste and grapheme deletion.
