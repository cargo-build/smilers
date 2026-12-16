default: help

# List the available recipes.
help:
    @just --list

# Build the workspace.
build:
    cargo build

# Install the native executable with the flake runtime libraries.
install: build
    install -Dm755 target/debug/smilers "$HOME/.local/bin/smilers.new"
    patchelf --add-rpath "${SMILERS_RPATH:?run inside the project flake}" "$HOME/.local/bin/smilers.new"
    mv -f "$HOME/.local/bin/smilers.new" "$HOME/.local/bin/smilers"

# Type-check the workspace.
check:
    cargo check --workspace

# Run the test suite.
test:
    cargo test

# Run the application.
run *args:
    cargo run -p smilers -- {{args}}

# Format the tree.
fmt:
    cargo fmt --all

# Verify formatting (gate).
fmt-check:
    cargo fmt --all --check

# Lint with warnings as errors (gate).
clippy:
    cargo clippy --workspace --all-targets -- -D warnings

# Update Cargo requirements and resolution, then prepare the project. Requires cargo-edit.
deps-update:
    cargo upgrade --incompatible allow --pinned allow --recursive false
    cargo update
    just prepare

# Regenerate the open-issue priority queue.
issues-open root="doc/issues":
    python3 -B scripts/issues-open.py {{quote(root)}}

[private]
queue-check:
    python3 -B scripts/issues-open.py --check doc/issues

# Validate queue freshness, navigators, companions, task records and transcripts.
issues-check: queue-check
    python3 -B scripts/issues_journal.py --check .

# Check Markdown links, anchors and queue freshness.
docs-check:
    python3 -B scripts/docs_check.py

# Validate issue records and documentation; advisory under concurrent coordinators.
records-check: issues-check docs-check

# Everything a change must pass before landing.
gate: docs-check fmt-check clippy test
    @echo "gate green"

# Refresh the queue and run the project gate.
prepare: issues-open gate

# Prepare this working copy: shared cargo target from the primary, direnv.
workspace-init:
    #!/usr/bin/env bash
    set -euo pipefail
    primary="$(jj workspace root --name default)"
    if [[ -z "$primary" ]]; then
        echo "ERROR: cannot resolve the primary working copy" >&2
        exit 1
    fi
    primary="$(cd "$primary" && pwd -P)"
    target="$primary/target"
    if [[ ! -f .envrc.local ]]; then
        printf 'export CARGO_TARGET_DIR=%s\n' "$target" > .envrc.local
    elif ! grep -qxF "export CARGO_TARGET_DIR=$target" .envrc.local; then
        printf 'export CARGO_TARGET_DIR=%s\n' "$target" >> .envrc.local
    fi
    if command -v direnv >/dev/null 2>&1; then
        direnv allow .
    else
        echo "warning: direnv not found - run 'direnv allow' manually" >&2
    fi
    echo "workspace ready: shared cargo target $target"

# Create and initialize a task workspace in repos/jj-workspaces/<project>_<task>.
[positional-arguments]
workspace-new task revision="main":
    #!/usr/bin/env bash
    set -euo pipefail
    task="$1"
    revision="$2"
    if [[ ! "$task" =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]]; then
        echo "ERROR: a task is one directory-name component: letters, digits, dots and dashes" >&2
        exit 1
    fi
    primary="$(jj workspace root --name default)"
    if [[ -z "$primary" ]]; then
        echo "ERROR: cannot resolve the primary working copy" >&2
        exit 1
    fi
    primary="$(cd "$primary" && pwd -P)"
    container="$primary/repos/jj-workspaces"
    mkdir -p "$container"
    instructions="$primary/.opencode/skills/project-journal/references/workspace-AGENTS.md"
    if [[ ! -f "$instructions" ]]; then
        echo "ERROR: missing workspace placement rule: $instructions" >&2
        exit 1
    fi
    if [[ -e "$container/AGENTS.md" && ! -L "$container/AGENTS.md" ]]; then
        echo "ERROR: $container/AGENTS.md must be a symlink to $instructions" >&2
        exit 1
    fi
    ln -sfn "$instructions" "$container/AGENTS.md"
    name="smilers_${task}"
    dest="$container/$name"
    if [[ -e "$dest" || -L "$dest" ]]; then
        echo "ERROR: $dest already exists" >&2
        exit 1
    fi
    if ! jj workspace add --revision "$revision" "$dest"; then
        echo "ERROR: jj workspace add failed; nothing created" >&2
        exit 1
    fi
    if ! just --justfile "{{justfile()}}" --working-directory "$dest" workspace-init; then
        echo "ERROR: initialization failed - removing task-owned workspace '$name'" >&2
        jj workspace forget "$name"
        rm -rf -- "$dest"
        printf '🗑️ Deleted:\n🗑️ %s\n' "$dest" >&2
        exit 1
    fi
    echo "workspace ready: $dest (from $revision)"
