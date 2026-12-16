#!/usr/bin/env python3
"""Check current Markdown navigation, queue freshness and issue journals.

Usage: docs_check.py [REPOSITORY] (default: .)

Scanned documentation: doc/, ref/ and quotes/ (when present), root README/AGENTS markdown
and local skills (.opencode/skills). Independent clones under repos/, engine build
artifacts, VCS metadata and symlink aliases are never scanned. External
http(s) links are accepted as written. Relative links MAY leave the
repository (sibling checkouts such as card-glare) and absolute local-file
links are supported explicitly: both must resolve on the local filesystem,
but the referenced project never becomes owned documentation here.
Frozen doc/logs and legacy doc/issues/YYYY-MM trees are historical evidence.
Immutable PROMPT/RESPONSE bodies are historical evidence; journal validation
still checks their pairing and ownership after closure. STATUS/ARCHIVE task
records are current mutable records; legacy PLAN/RESULT records stay readable. A
not-yet-started assignment's OUTPUT or legacy RESULT link is accepted while its
owning record is valid.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterator, Sequence
from urllib.parse import unquote


SKIP_DIRECTORIES = {
    ".git", ".jj", ".direnv", "target", "node_modules", "__pycache__",
    # Independent clones and engine build artifacts mirror the root .gitignore.
    "repos", "Library", "Temp", "Obj", "Logs", "UserSettings",
}
TRANSCRIPT_RE = re.compile(r"(?:\d{4}-\d{2}-\d{2}_)?\d{2}h\d{2}m\d{2}s_(?:PROMPT|RESPONSE)-[a-z0-9-]+\.md")


def visible_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield Markdown outside matching backtick/tilde fences."""
    fence: tuple[str, int] | None = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            run, rest = marker.groups()
            if fence is None:
                fence = (run[0], len(run))
                continue
            if run[0] == fence[0] and len(run) >= fence[1] and not rest.strip():
                fence = None
                continue
        if fence is None:
            yield number, line


def destination(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("<"):
        closing = raw.find(">")
        return raw[1:closing] if closing >= 0 else raw
    match = re.match(r"^(.*?)(?:\s+[\"'].*[\"'])?$", raw)
    return match.group(1) if match else raw


def local_destination(raw: str) -> tuple[str, str] | None:
    """Normalize a local Markdown URI identically for navigation/ownership.

    External scheme URIs (http, mailto, …) return None. Absolute local-file
    references (``/home/…/sibling/AGENTS.md``) stay local and resolve from
    the filesystem root, not from the linking file.
    """
    target = re.sub(r"\\([\\() ])", r"\1", raw)
    if not target or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("//"):
        return None
    resource, _hash, fragment = target.partition("#")
    return unquote(resource), unquote(fragment)


def markdown_links(text: str) -> Iterator[tuple[int, str]]:
    """Yield inline and reference-link destinations, retaining source lines."""
    lines = [
        (number, re.sub(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", lambda match: " " * len(match.group()), line))
        for number, line in visible_lines(text)
    ]
    definitions: dict[str, str] = {}
    for number, line in lines:
        definition = re.match(r"^ {0,3}\[([^\]]+)\]:\s*(.+)$", line)
        if definition:
            label, raw = definition.groups()
            target = destination(raw)
            definitions[" ".join(label.lower().split())] = target
            yield number, target
    for number, line in lines:
        if re.match(r"^ {0,3}\[[^\]]+\]:", line):
            continue
        offset = 0
        while (start := line.find("](", offset)) >= 0:
            index, depth = start + 2, 1
            quoted = index < len(line) and line[index] == "<"
            while index < len(line):
                char = line[index]
                if char == "\\":
                    index += 2
                    continue
                if quoted:
                    quoted = char != ">"
                elif char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                    if depth == 0:
                        break
                index += 1
            if depth == 0:
                yield number, destination(line[start + 2:index])
            offset = index + 1
        for match in re.finditer(r"\[([^\]]+)\]\[([^\]]*)\]", line):
            label = " ".join((match.group(2) or match.group(1)).lower().split())
            if label in definitions:
                yield number, definitions[label]


def heading_anchors(text: str) -> set[str]:
    """Collect GitHub heading slugs (including duplicates) and explicit IDs."""
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    previous = ""
    for _number, line in visible_lines(text):
        anchors.update(re.findall(r"<(?:a|[a-z][a-z0-9]*)\b[^>]*\b(?:id|name)=[\"']([^\"']+)[\"']", line, re.I))
        heading = re.match(r"^ {0,3}#{1,6}\s+(.+?)(?:\s+#+\s*)?$", line)
        label = heading.group(1) if heading else None
        if label is None and previous.strip() and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            label = previous.strip()
        if label is not None:
            label = re.sub(r"!?(?:\[([^\]]+)\])\([^)]*\)", r"\1", label)
            label = re.sub(r"<[^>]*>", "", label).lower()
            slug = re.sub(r"[^\w\-\s]", "", label)
            slug = re.sub(r"\s", "-", slug.strip())
            count = counts.get(slug, 0)
            anchor = f"{slug}-{count}" if count else slug
            while anchor in anchors:
                count += 1
                anchor = f"{slug}-{count}"
            counts[slug] = count + 1
            anchors.add(anchor)
        previous = line
    return anchors


def markdown_files(repo: Path) -> list[Path]:
    """Walk only documentation roots; never traverse symlink directories."""
    files = {path for path in repo.glob("*.md") if path.is_file() and not path.is_symlink()}
    for relative in ("AGENTS", ".opencode/skills", "doc", "ref", "quotes"):
        root = repo / relative
        if not root.is_dir() or root.is_symlink():
            continue
        for directory, subdirs, names in os.walk(root, followlinks=False):
            parent = Path(directory)
            subdirs[:] = sorted(
                name for name in subdirs
                if name not in SKIP_DIRECTORIES
                and not (parent / name).is_symlink()
                and not (parent == repo / "doc" and name == "logs")
                and not (parent == repo / "doc/issues" and re.fullmatch(r"\d{4}-\d{2}", name))
            )
            files.update(parent / name for name in names if name.endswith(".md") and not TRANSCRIPT_RE.fullmatch(name) and not (parent / name).is_symlink())
    return sorted(files)


def check_links(repo: Path, files: Sequence[Path]) -> list[str]:
    from issues_journal import pending_output, pending_response, pending_result, relocated_repository_path

    errors: list[str] = []
    anchor_cache: dict[Path, set[str]] = {}
    for path in files:
        for line, raw_target in markdown_links(path.read_text(encoding="utf-8")):
            normalized = local_destination(raw_target)
            if normalized is None:
                continue
            resource, fragment = normalized
            if not resource:
                resolved = path.resolve()
            elif resource.startswith("/"):
                resolved = relocated_repository_path(repo, Path(resource).resolve())
            else:
                resolved = (path.parent / resource).resolve()
            if not resolved.exists():
                if not fragment and (pending_response(repo / "doc/issues", resolved) or pending_result(repo / "doc/issues", resolved) or pending_output(repo / "doc/issues", resolved)):
                    continue
                errors.append(f"{path}:{line}: broken local link -> {raw_target}")
                continue
            if fragment:
                if not resolved.is_file() or resolved.suffix.lower() != ".md":
                    errors.append(f"{path}:{line}: heading target is not Markdown -> {raw_target}")
                    continue
                if resolved not in anchor_cache:
                    anchor_cache[resolved] = heading_anchors(resolved.read_text(encoding="utf-8"))
                if fragment not in anchor_cache[resolved]:
                    errors.append(f"{path}:{line}: missing heading anchor -> {raw_target}")
    return errors


def validate_repository(repo: Path) -> tuple[list[str], int]:
    from issues_journal import validate_repository as validate_journals

    if not repo.is_dir():
        return [f"{repo}:1: repository is not an existing directory"], 0
    files = markdown_files(repo)
    errors = [] if files else [f"{repo}:1: current Markdown listing is empty"]
    errors.extend(check_links(repo, files))
    errors.extend(validate_journals(repo))
    queue_script = Path(__file__).with_name("issues-open.py")
    result = subprocess.run(
        [sys.executable, "-B", str(queue_script), "--check", "doc/issues"],
        cwd=repo, text=True, capture_output=True, check=False,
    )
    if result.returncode:
        errors.append(f"{repo / 'doc/issues/open.md'}:1: queue freshness failed: {(result.stdout + result.stderr).strip()}")
    return errors, len(files)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", nargs="?", default=".", type=Path)
    args = parser.parse_args(argv)
    repo = args.repository.resolve()
    errors, count = validate_repository(repo)
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"ok: Markdown links ({count} files), fresh queue and issue-owned journals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
