# Process

[Map](README.md) · [Source](../../crates/smilers/src/main.rs)

The executable locks a runtime file, receives local toggle requests on a
datagram socket and forwards them to GPUI's foreground loop. The app owns
zero or one [picker](picker.md) window. Verify two openings share a PID and
the hidden window leaves the listener available.
