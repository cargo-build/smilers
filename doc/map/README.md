# Smilers source map

[Documentation](../README.md) · [Picker contract](../rules/0001-DECL-picker.md)

One executable owns the Wayland picker. Niri binds Mod+E outside this repository.
The [function inventory](metrics.json) covers named Rust declarations and
closures in the five source modules including unit tests. Tree-sitter Rust
provides definition spans without outer attributes, macros are not expanded.
The initial scaffold had only a placeholder main. No comparable prior metrics.

| Owner | Contract and verification |
|---|---|
| [Process](process.md) | One resident application and a toggled window |
| [Picker](picker.md) | Interaction, selection and copy |
| [Search](search.md) | Unicode text entry |
| [Catalog](catalog.md) | Local lookup and frequency ranking |
| [Store](store.md) | Transactional redb counts and ordered pins |
