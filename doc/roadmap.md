# Smilers roadmap

[Documentation](README.md) · [Queue](issues/open.md)

## Local picker

Keep selection and search offline. Preserve explicit pins independently of
usage counts. [Picker contract](rules/0001-DECL-picker.md) and
[source map](map/README.md) cover the first desktop release.

Verify with `just prepare`, then open and dismiss the picker twice under Niri.
The compositor owns the shortcut. Automatic paste is outside this milestone.
