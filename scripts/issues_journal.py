#!/usr/bin/env python3
"""Validate current issue navigators, companions, task records and transcripts.

Usage: issues_journal.py [--check] [REPOSITORY] (default: .)
Only doc/issues/open and doc/issues/closed/YYYY-MM are current issue containers.
Companions hold either legacy JOURNAL/PROMPT/RESPONSE evidence or a recursive
task tree. New trees use one mutable STATUS record per task with an optional
ARCHIVE sibling; legacy PLAN/RESULT pairs, `_PLAN/` containers and direct-child
trees stay readable, and a task never holds both layouts. New trees need no
JOURNAL.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

from docs_check import heading_anchors, local_destination, markdown_links, visible_lines


VOCAB = ("HOTTEST", "HOT-InProgress", "HOT-TODO", "TODO", "Blocked-OnOperator", "NeedInfo", "Stale", "ClosePretendent")
ISSUE_RE = re.compile(r"\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s_[a-z0-9][a-z0-9-]*\.md")
SHORT_ISSUE_RE = re.compile(r"\d-\d{2}-\d{2}_[A-Z][A-Za-z0-9]*\.md")
OPENED_FULL_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})_\d{2}h\d{2}m\d{2}s")
DATE_PREFIX = r"(?:\d{4}-\d{2}-\d{2}_)?"
PROMPT_RE = re.compile(rf"^{DATE_PREFIX}\d{{2}}h\d{{2}}m\d{{2}}s_PROMPT-(?P<slug>[a-z0-9][a-z0-9-]*)\.md$")
RESPONSE_RE = re.compile(rf"^{DATE_PREFIX}\d{{2}}h\d{{2}}m\d{{2}}s_RESPONSE-(?P<slug>[a-z0-9][a-z0-9-]*)\.md$")
NOTE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s_[a-z0-9]{7,40}\.md$")
UUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
OPENCODE_ID = r"ses_[a-zA-Z0-9][a-zA-Z0-9_-]*"
# Same runtime set as session_header: UUID runtimes plus OpenCode session ids.
IDENTITY_RE = re.compile(rf"\b(?:(?:Codex|Antigravity|omp)\s+`?{UUID}`?|OpenCode\s+`?{OPENCODE_ID}`?)\b")
READ_ONLY_ROLES = {"Auditor", "Reviewer", "Researcher"}
STATE_RE = re.compile(r"📌|⏳|✅|❗️?|❌")
TASK_STATES = frozenset({"📌 TODO", "⏳ InProgress", "✅ Done", "❗️ Blocked", "❌ Rejected"})
TASK_MODES = frozenset({"Async", "Sync"})
APPLIED_RULE_RE = re.compile(
    r"(?:Applied[^:\n]*?(?:rule|skill)|Key(?:\s+applied(?:\s+skill)?)?\s+rule|Rule)"
    r"(?:\s*(?:\([^()\n]*\)|,\s*[A-Za-z0-9][A-Za-z0-9._-]*))?:[^\n\"“]*[\"“]\S.+?[\"”]"
    r"|Applied\s+\[[^\]\n]+\]\([^\)\n]*SKILL\.md(?::\d+)?(?:#[^\)\n]*)?\):[^\n\"“]*[\"“]\S.+?[\"”]"
    r"|\b[\w-]+\s+SKILL\.md:\s*«\S[^»\n]+»",
    re.I,
)
EFFORT_TOKENS = frozenset({"minimal", "low", "medium", "high", "xhigh", "max", "ultra"})
EFFORT_RE = re.compile(r"(?P<token>[a-z]+)(?:[ \t]+\((?P<note>[^()]{1,80})\))?")
OWNERSHIP_FIELDS = ("Issue", "Owning issue")
PROMPT_METADATA_FIELDS = (
    "Delegate session", "Coordinator session", "Coordinator workdir", "Coordinator contact",
    "Role", "Skill", "Skills", "Scope", "Model", "Reasoning effort", *OWNERSHIP_FIELDS,
    "Responders", "RESPONSE", "Report", "Response path",
)
# Task records: canonical <depth>_<order>_<Slug>_STATUS.md with an optional
# _ARCHIVE.md sibling. Legacy _PLAN.md/_RESULT.md pairs stay read compatibility.
PLAN_RE = re.compile(r"^(?P<depth>[0-9A-F]+)_(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)_PLAN\.md$")
RESULT_RE = re.compile(r"^(?P<depth>[0-9A-F]+)_(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)_RESULT\.md$")
STATUS_RE = re.compile(r"^(?P<depth>[0-9A-F]+)_(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)_STATUS\.md$")
ARCHIVE_RE = re.compile(r"^(?P<depth>[0-9A-F]+)_(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)_ARCHIVE\.md$")
RECORD_RE = re.compile(
    r"^(?P<depth>[0-9A-F]+)_(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)"
    r"_(?P<kind>STATUS|ARCHIVE|PLAN|RESULT)\.md$"
)
PLAN_FIELDS = ("Issue", "Task", "Depth", "Order", "Revision", "Owner", "Mode", "Kind", "RESULT")
STATUS_FIELDS = ("Issue", "Task", "Depth", "Order", "Revision", "Owner", "Mode", "Kind", "State")
STATUS_EXTRA_FIELDS = ("Consumed", "Next", "Parent", "Archive", "View", "Focus")
ARCHIVE_FIELDS = ("Task", "Status")
RESULT_FIELDS = ("Task", "Plan revision", "Execution owner", "State")
RESULT_EXTRA_FIELDS = ("Next", "Mode", "Focus")
RECORD_STATES = frozenset({"todo", "InProgress", "Done", "await", "rejected"})
TERMINAL_STATES = frozenset({"Done", "rejected"})
RECORD_KINDS = frozenset({"task", "bonus"})
ROOT_RESULT_MODES = frozenset({"overview", "focus"})
# Canonical task directories hold four lowercase role folders with independent
# INPUT/OUTPUT assignment pairs; subtask records stay direct children.
ROLE_DIRS = ("researcher", "implementer", "tester", "auditor")
TASK_DIR_RE = re.compile(r"^[0-9A-F]+_[0-9A-F]{4,}_[A-Z][A-Za-z0-9]*(?:_PLAN)?$")
ASSIGN_INPUT_RE = re.compile(r"^(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)_INPUT\.md$")
ASSIGN_OUTPUT_RE = re.compile(r"^(?P<order>[0-9A-F]{4,})_(?P<slug>[A-Z][A-Za-z0-9]*)_OUTPUT\.md$")
INPUT_FIELDS = ("Assignment", "Order", "Revision", "Owner", "Mode", "OUTPUT")
OUTPUT_FIELDS = ("Assignment", "Input revision", "Execution owner", "State")


def issue_locations(root: Path) -> list[tuple[Path, bool]]:
    open_dir = root / "open"
    locations = [(open_dir, False)] if open_dir.is_dir() and not open_dir.is_symlink() else []
    closed = root / "closed"
    if closed.is_dir() and not closed.is_symlink():
        locations.extend((month, True) for month in sorted(closed.iterdir()) if month.is_dir() and not month.is_symlink() and re.fullmatch(r"\d{4}-\d{2}", month.name))
    return locations


def issue_root(issue: Path, is_closed: bool) -> Path:
    return issue.parent.parent.parent if is_closed else issue.parent.parent


def linked_paths(path: Path) -> set[Path]:
    return {
        (path.parent / normalized[0]).resolve()
        for _line, target in markdown_links(path.read_text(encoding="utf-8"))
        if (normalized := local_destination(target)) is not None
    }


def metadata(text: str, name: str, until: int | None = None) -> list[tuple[int, str]]:
    """Collect `Name:` lines; `until` bounds the leading metadata section."""
    pattern = re.compile(rf"^{re.escape(name)}:\s*(.*?)\s*$")
    entries = [
        (line, match.group(1))
        for line, body in visible_lines(text)
        if (until is None or line < until) and (match := pattern.match(body))
    ]
    if name != "RESPONSE":
        return entries
    alias = re.compile(r"^(?:Response|response):\s*(.*?)\s*$")
    boundary = first_heading_line(text)
    aliases = [
        (line, match.group(1))
        for line, body in visible_lines(text)
        if (until is None or line < until) and (boundary is None or line < boundary)
        and (match := alias.match(body))
    ]
    # Older transcripts retain an identical mixed-case target beside the canonical field.
    return entries + [entry for entry in aliases if entry[1] not in {value for _line, value in entries}] if entries else aliases


def first_heading_line(text: str) -> int | None:
    """Line number of the first visible Markdown heading, if any."""
    for number, line in visible_lines(text):
        if re.match(r"^ {0,3}#{1,6}\s", line):
            return number
    return None


def ownership_fields(text: str, until: int | None = None) -> list[tuple[int, str]]:
    """Collect Issue:/Owning issue: lines as (line, value), in file order."""
    fields = [(number, value) for name in OWNERSHIP_FIELDS for number, value in metadata(text, name, until)]
    return sorted(fields)


def effort_token(value: str) -> str | None:
    """Named efforts allow a bounded note; provider-managed default requires one."""
    match = EFFORT_RE.fullmatch(value)
    if match is None:
        return None
    token = match.group("token")
    if token == "default":
        note = match.group("note")
        return token if note and any(character.isalnum() for character in note) else None
    return token if token in EFFORT_TOKENS else None


def unavailable_identity(text: str) -> bool:
    match = re.search(r"\bunavailable\s*(?:—|:|because)\s*(.*)", text, re.I)
    reason = re.sub(r"^reason:\s*", "", match.group(1), flags=re.I) if match else ""
    return any(character.isalnum() for character in reason)


def attributable(text: str) -> bool:
    return IDENTITY_RE.search(text) is not None or unavailable_identity(text)


def session_header(value: str, pending: bool = False) -> bool:
    match = re.fullmatch(r"(Codex|OpenCode|Antigravity|omp)\s*\|\s*ID:\s*(.*?)\s*\|\s*Agent:\s*(\S.*)", value)
    if match is None:
        return False
    runtime, session, _agent = match.groups()
    pattern = OPENCODE_ID if runtime == "OpenCode" else UUID
    return re.fullmatch(pattern, session) is not None or unavailable_identity(session) or (pending and session == "pending assignment")


def responder_tags(text: str) -> tuple[str, ...]:
    boundary = first_heading_line(text)
    fields, roles = metadata(text, "Responders", boundary), metadata(text, "Role", boundary)
    if len(fields) != 1 or len(roles) != 1 or roles[0][1] not in READ_ONLY_ROLES:
        return ()
    tags = tuple(tag.strip() for tag in fields[0][1].split(","))
    if len(set(tags)) != len(tags) or not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", tag) for tag in tags):
        return ()
    return tags


def declared_response(prompt: Path) -> Path | None:
    text = prompt.read_text(encoding="utf-8")
    targets = metadata(text, "RESPONSE") or metadata(text, "Report") or metadata(text, "Response path")
    return (prompt.parent / targets[0][1]).resolve() if len(targets) == 1 and targets[0][1] else None


def response_matches(prompt: Path, response: Path) -> bool:
    target = declared_response(prompt)
    if target is None or RESPONSE_RE.fullmatch(response.name) is None:
        return False
    allowed = {target.name}
    allowed.update(f"{target.stem}-{tag}.md" for tag in responder_tags(prompt.read_text(encoding="utf-8")))
    return response.name in allowed


def validate_task_slices(issue: Path, body: str, journal: Path) -> list[str]:
    """Check explicit task records without reclassifying legacy issue prose."""
    errors: list[str] = []
    raw_lines = body.splitlines()
    starts = [number for number, line in visible_lines(body) if re.match(r"^ {0,3}#{1,6}\s", line)]
    seen: set[str] = set()
    for start, end in zip(starts, starts[1:] + [len(raw_lines) + 1]):
        section = "\n".join(raw_lines[start - 1:end - 1])
        fields = {name: metadata(section, name) for name in ("Task", "State", "Mode", "Execution owner", "Next action", "Done when")}
        if not (fields["Task"] or fields["State"]):
            continue
        for name, values in fields.items():
            if len(values) != 1 or not values[0][1]:
                errors.append(f"{issue}:{start}: task record requires one nonempty {name}:")
        tasks = fields["Task"]
        if len(tasks) == 1 and tasks[0][1]:
            number, task_id = tasks[0]
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", task_id):
                errors.append(f"{issue}:{start + number - 1}: Task: requires a single identifier")
            elif task_id in seen:
                errors.append(f"{issue}:{start + number - 1}: duplicate Task: {task_id}")
            seen.add(task_id)
        states = fields["State"]
        if len(states) == 1 and states[0][1] not in TASK_STATES:
            errors.append(f"{issue}:{start + states[0][0] - 1}: State: requires a controlled task marker and token")
        modes = fields["Mode"]
        if len(modes) == 1 and modes[0][1] not in TASK_MODES:
            errors.append(f"{issue}:{start + modes[0][0] - 1}: Mode: requires Async or Sync")
        owners = fields["Execution owner"]
        if len(owners) == 1 and not attributable(owners[0][1]):
            errors.append(f"{issue}:{start + owners[0][0] - 1}: Execution owner: requires a native session identity or unavailable with reason")
        if not any(
            (issue.parent / normalized[0]).resolve() == journal.resolve()
            for _number, target in markdown_links(section)
            if (normalized := local_destination(target)) is not None
        ):
            errors.append(f"{issue}:{start}: task record requires its owning JOURNAL link")
    return errors


def canonical_depth(value: str) -> bool:
    """Depth is unpadded uppercase hex: 0, A, 10 — never 00 or 01."""
    return value == "0" or not value.startswith("0")


def leading_metadata(text: str) -> dict[str, list[tuple[int, str]]]:
    """Leading `Key: value` block: optional heading, then lines up to a blank line.

    Task records bound metadata this way so body prose that repeats a field name
    is evidence, not a second declaration.
    """
    lines = text.splitlines()
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index < len(lines) and lines[index].startswith("#"):
        index += 1
    while index < len(lines) and not lines[index].strip():
        index += 1
    fields: dict[str, list[tuple[int, str]]] = {}
    while index < len(lines) and lines[index].strip():
        key, separator, value = lines[index].partition(":")
        if separator and key.strip():
            fields.setdefault(key.strip(), []).append((index + 1, value.strip()))
        index += 1
    return fields


def section_body(text: str, heading: str) -> str | None:
    """Body of one `## <heading>` record section, or None when it is absent.

    Only `## Contract` and `## Status` delimit each other, so deeper headings
    stay evidence inside the section.
    """
    marker = f"## {heading}"
    lines = text.splitlines()
    start: int | None = None
    for number, line in enumerate(lines):
        trimmed = line.rstrip()
        if start is None:
            if trimmed == marker:
                start = number + 1
        elif trimmed in {"## Contract", "## Status"}:
            return "\n".join(lines[start:number])
    return None if start is None else "\n".join(lines[start:])


def section_evidence(section: str | None) -> bool:
    """A record section is evidence when it holds any non-blank line."""
    return section is not None and any(line.strip() for line in section.splitlines())


def status_focus_target(status: Path, bundle: Path, value: str) -> bool:
    """Whether a STATUS `Focus:` value names an existing STATUS in this issue."""
    target = (status.parent / value).resolve()
    return (
        target.is_file()
        and not target.is_symlink()
        and STATUS_RE.fullmatch(target.name) is not None
        and bundle.resolve() in target.parents
    )


def iter_record_files(bundle: Path) -> Iterator[Path]:
    """Regular task records under a companion, never following symlinks."""
    for directory, subdirs, names in os.walk(bundle, followlinks=False):
        parent = Path(directory)
        subdirs[:] = sorted(name for name in subdirs if not (parent / name).is_symlink())
        for name in sorted(names):
            path = parent / name
            if not path.is_symlink() and RECORD_RE.fullmatch(name):
                yield path


def companion_is_task_tree(bundle: Path) -> bool:
    """A companion with any task record uses the task-tree rules."""
    return bundle.is_dir() and not bundle.is_symlink() and any(True for _ in iter_record_files(bundle))


def record_link_closure(issue: Path, bundle: Path) -> set[Path]:
    """Issue links expanded through linked companion records (PLAN/RESULT/journals)."""
    root = bundle.resolve()
    reached: set[Path] = set()
    pending = [path for path in linked_paths(issue) if path.suffix == ".md"]
    while pending:
        path = pending.pop()
        resolved = path.resolve()
        if resolved in reached or path.suffix != ".md" or not path.is_file() or path.is_symlink():
            continue
        if resolved != root and root not in resolved.parents:
            continue
        reached.add(resolved)
        pending.extend(linked_paths(path))
    return reached


def container_parent_plan(directory: Path) -> tuple[Path, re.Match] | None:
    """The task record owning a task directory, in canonical or deprecated naming."""
    for name in (f"{directory.name}_STATUS.md", f"{directory.name}_PLAN.md", f"{directory.name}.md"):
        match = RECORD_RE.fullmatch(name)
        if match is None:
            continue
        candidate = directory.parent / name
        if not candidate.is_file() or candidate.is_symlink():
            continue
        base = name.removesuffix(f"_{match.group('kind')}.md")
        if (directory.parent / base).is_dir() and (directory.parent / f"{base}_PLAN").is_dir():
            return None
        return candidate, match
    return None


def open_plan_context(plan: Path, root: Path) -> tuple[Path, Path, Path | None, int, str] | None:
    """Locate an open legacy PLAN: (issue, companion, parent PLAN, depth, chain).

    Subtask records are direct children of task directories; role folders hold
    only INPUT/OUTPUT assignments. Task directories use the canonical <stem>/
    naming or the deprecated <stem>_PLAN/ compatibility naming.
    """
    if plan.is_symlink() or not plan.is_file():
        return None
    directory = plan.parent
    parent_plan: Path | None = None
    chain: list[str] = []
    depth = 0
    while True:
        if not TASK_DIR_RE.fullmatch(directory.name):
            break
        if directory.is_symlink():
            return None
        found = container_parent_plan(directory)
        if found is None:
            return None
        candidate, match = found
        if parent_plan is None:
            if match.group("kind") != "PLAN":
                return None
            parent_plan = candidate
        chain.append(match.group("slug"))
        directory = directory.parent
        depth += 1
    if directory.is_symlink() or directory.parent.resolve() != (root / "open").resolve():
        return None
    issue = directory.with_suffix(".md")
    if not issue.is_file():
        return None
    return issue, directory, parent_plan, depth, ".".join(reversed(chain))


def instruction_body_present(text: str, field_names: Sequence[str]) -> bool:
    """True when any line is neither blank, a heading, nor a recognized metadata field.

    Conservative boundary for the empty-instruction-body check: fenced content,
    tables and prose all count as body, so only a pure-metadata record (no
    instruction whatsoever) is flagged. Specific Goal/Done-when headings are not
    required, and semantic meaning is not machine-verified.
    """
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if any(re.match(rf"^{re.escape(name)}:", line) for name in field_names):
            continue
        return True
    return False


def validate_plan_fields(plan: Path, issue: Path, depth: int, parent_plan: Path | None, parent_chain: str) -> list[str]:
    """Check one PLAN record's metadata against its filename and tree position."""
    errors: list[str] = []
    match = PLAN_RE.fullmatch(plan.name)
    if match is None:
        return [f"{plan}:1: task PLAN filename requires <depth>_<order>_<Slug>_PLAN.md"]
    name_depth, order, slug = match.group("depth"), match.group("order"), match.group("slug")
    if not canonical_depth(name_depth):
        errors.append(f"{plan}:1: PLAN depth must be canonical unpadded uppercase hex")
    text = plan.read_text(encoding="utf-8")
    fields = {name: metadata(text, name) for name in (*PLAN_FIELDS, "Parent")}
    for name in PLAN_FIELDS:
        if len(fields[name]) != 1 or not fields[name][0][1]:
            errors.append(f"{plan}:1: task PLAN requires one nonempty {name}:")
    parents = fields["Parent"]
    if depth == 0:
        if parents:
            errors.append(f"{plan}:{parents[0][0]}: root PLAN must not declare Parent:")
    elif len(parents) != 1 or not parents[0][1]:
        errors.append(f"{plan}:1: task PLAN requires one nonempty Parent:")

    def single(name: str) -> tuple[int, str] | None:
        values = fields[name]
        return values[0] if len(values) == 1 and values[0][1] else None

    if (field := single("Issue")) is not None and (plan.parent / field[1]).resolve() != issue.resolve():
        errors.append(f"{plan}:{field[0]}: Issue: must point at the owning issue")
    task = f"{parent_chain}.{slug}" if parent_chain else slug
    if (field := single("Task")) is not None and field[1] != task:
        errors.append(f"{plan}:{field[0]}: Task: must be the root-to-leaf slug chain {task}")
    if (field := single("Depth")) is not None and field[1] != f"0x{name_depth}":
        errors.append(f"{plan}:{field[0]}: Depth: must agree with the filename prefix 0x{name_depth}")
    if int(name_depth, 16) != depth:
        errors.append(f"{plan}:1: PLAN depth must be {depth:#x} inside its parent container")
    if (field := single("Order")) is not None and field[1] != f"0x{order}":
        errors.append(f"{plan}:{field[0]}: Order: must agree with the filename prefix 0x{order}")
    if (field := single("Revision")) is not None and not re.fullmatch(r"[1-9][0-9]*", field[1]):
        errors.append(f"{plan}:{field[0]}: Revision: must be a positive decimal integer")
    if depth > 0 and (field := single("Parent")) is not None:
        if parent_plan is None or (plan.parent / field[1]).resolve() != parent_plan.resolve():
            errors.append(f"{plan}:{field[0]}: Parent: must point at the parent PLAN")
    if (field := single("Owner")) is not None and not attributable(field[1]):
        errors.append(f"{plan}:{field[0]}: Owner: requires a native session identity or unavailable with reason")
    if (field := single("Mode")) is not None and field[1] not in TASK_MODES:
        errors.append(f"{plan}:{field[0]}: Mode: requires Async or Sync")
    if (field := single("Kind")) is not None and field[1] not in RECORD_KINDS:
        errors.append(f"{plan}:{field[0]}: Kind: requires task or bonus")
    if (field := single("RESULT")) is not None and field[1] != f"{plan.name.removesuffix('_PLAN.md')}_RESULT.md":
        errors.append(f"{plan}:{field[0]}: RESULT: must declare the matching sibling {plan.name.removesuffix('_PLAN.md')}_RESULT.md")
    if not instruction_body_present(text, (*PLAN_FIELDS, "Parent")):
        errors.append(f"{plan}:1: task PLAN requires a nonempty instruction body (goal and acceptance evidence)")
    return errors


def validate_status_fields(
    status: Path,
    issue: Path,
    bundle: Path,
    depth: int,
    parent_record: Path | None,
    parent_chain: str,
    is_closed: bool,
) -> tuple[list[str], dict]:
    """Check one canonical STATUS record against its filename and tree position.

    Returns the errors plus the task identity/path used by archives and children.
    """
    errors: list[str] = []
    match = STATUS_RE.fullmatch(status.name)
    if match is None:
        return [f"{status}:1: task STATUS filename requires <depth>_<order>_<Slug>_STATUS.md"], {}
    name_depth, order, slug = match.group("depth"), match.group("order"), match.group("slug")
    if not canonical_depth(name_depth):
        errors.append(f"{status}:1: STATUS depth must be canonical unpadded uppercase hex")
    text = status.read_text(encoding="utf-8")
    block = leading_metadata(text)
    fields = {name: block.get(name, []) for name in (*STATUS_FIELDS, *STATUS_EXTRA_FIELDS)}
    for name in STATUS_FIELDS:
        if len(fields[name]) != 1 or not fields[name][0][1]:
            errors.append(f"{status}:1: task STATUS requires one nonempty {name}:")

    def single(name: str) -> tuple[int, str] | None:
        values = fields[name]
        return values[0] if len(values) == 1 and values[0][1] else None

    if (field := single("Issue")) is not None and (status.parent / field[1]).resolve() != issue.resolve():
        errors.append(f"{status}:{field[0]}: Issue: must point at the owning issue")
    task = f"{parent_chain}.{slug}" if parent_chain else slug
    if (field := single("Task")) is not None and field[1] != task:
        errors.append(f"{status}:{field[0]}: Task: must be the root-to-leaf slug chain {task}")
    if (field := single("Depth")) is not None and field[1] != f"0x{name_depth}":
        errors.append(f"{status}:{field[0]}: Depth: must agree with the filename prefix 0x{name_depth}")
    if int(name_depth, 16) != depth:
        errors.append(f"{status}:1: STATUS depth must be {depth:#x} inside its parent container")
    if (field := single("Order")) is not None and field[1] != f"0x{order}":
        errors.append(f"{status}:{field[0]}: Order: must agree with the filename prefix 0x{order}")
    revision: int | None = None
    if (field := single("Revision")) is not None:
        if not re.fullmatch(r"[1-9][0-9]*", field[1]):
            errors.append(f"{status}:{field[0]}: Revision: must be a positive decimal integer")
        else:
            revision = int(field[1])
    if depth == 0:
        if fields["Parent"]:
            errors.append(f"{status}:{fields['Parent'][0][0]}: root STATUS must not declare Parent:")
    elif len(fields["Parent"]) != 1 or not fields["Parent"][0][1]:
        errors.append(f"{status}:1: task STATUS requires one nonempty Parent:")
    elif parent_record is None or (status.parent / fields["Parent"][0][1]).resolve() != parent_record.resolve():
        errors.append(f"{status}:{fields['Parent'][0][0]}: Parent: must point at the parent task record")
    if (field := single("Owner")) is not None and not attributable(field[1]):
        errors.append(f"{status}:{field[0]}: Owner: requires a native session identity or unavailable with reason")
    if (field := single("Mode")) is not None and field[1] not in TASK_MODES:
        errors.append(f"{status}:{field[0]}: Mode: requires Async or Sync")
    if (field := single("Kind")) is not None and field[1] not in RECORD_KINDS:
        errors.append(f"{status}:{field[0]}: Kind: requires task or bonus")

    contract = section_body(text, "Contract")
    if contract is None:
        errors.append(f"{status}:1: missing STATUS section ## Contract")
    elif not section_evidence(contract):
        errors.append(f"{status}:1: STATUS section ## Contract is empty")
    status_section = section_body(text, "Status")
    if status_section is None:
        errors.append(f"{status}:1: missing STATUS section ## Status")
    elif not section_evidence(status_section):
        errors.append(f"{status}:1: STATUS section ## Status is empty")

    state = single("State")
    consumed_value = single("Consumed")
    consumed: int | None = None
    if consumed_value is None:
        if fields["Consumed"]:
            errors.append(f"{status}:1: task STATUS requires one nonempty Consumed:")
        elif state is None or state[1] != "todo":
            errors.append(f"{status}:1: task STATUS requires one nonempty Consumed:")
    elif not re.fullmatch(r"[1-9][0-9]*", consumed_value[1]):
        errors.append(f"{status}:{consumed_value[0]}: Consumed: must be a positive decimal integer")
    else:
        consumed = int(consumed_value[1])
        if revision is not None and consumed > revision:
            errors.append(f"{status}:{consumed_value[0]}: Consumed: rejects a future STATUS revision")

    if state is not None:
        if state[1] not in RECORD_STATES:
            errors.append(f"{status}:{state[0]}: State: requires todo, InProgress, Done, await or rejected")
        elif state[1] in {"InProgress", "await"}:
            if len(fields["Next"]) != 1 or not fields["Next"][0][1]:
                errors.append(f"{status}:1: nonterminal STATUS requires one nonempty Next:")
        elif state[1] == "Done":
            if consumed is not None and revision is not None and consumed != revision:
                errors.append(f"{status}:1: Done requires the current STATUS revision, consumed {consumed} of {revision}")
            if not section_evidence(status_section):
                errors.append(f"{status}:1: Done requires evidence in the ## Status section")
        if is_closed and state[1] not in TERMINAL_STATES:
            errors.append(f"{status}:1: closed task tree requires a terminal STATUS state")

    if fields["Archive"]:
        archive = single("Archive")
        expected = f"{status.name.removesuffix('_STATUS.md')}_ARCHIVE.md"
        if archive is None:
            errors.append(f"{status}:1: task STATUS requires one nonempty Archive:")
        elif archive[1] != expected:
            errors.append(f"{status}:{archive[0]}: Archive: must declare the matching sibling {expected}")
        elif not (status.parent / expected).is_file():
            errors.append(f"{status}:{archive[0]}: Archive: target {expected} does not exist")

    if depth == 0:
        for name in ("View", "Focus"):
            if len(fields[name]) != 1 or not fields[name][0][1]:
                errors.append(f"{status}:1: root STATUS requires one nonempty {name}:")
        if (field := single("View")) is not None and field[1] not in ROOT_RESULT_MODES:
            errors.append(f"{status}:{field[0]}: View: requires overview or focus")
        if (field := single("Focus")) is not None and not status_focus_target(status, bundle, field[1]):
            errors.append(f"{status}:{field[0]}: Focus: must name an existing STATUS in this issue")
    elif (field := single("Focus")) is not None and not status_focus_target(status, bundle, field[1]):
        errors.append(f"{status}:{field[0]}: Focus: must name an existing STATUS in this issue")
    return errors, {"path": status, "kind": "STATUS", "task": task}


def validate_archive_record(archive: Path, tasks: dict[str, dict]) -> list[str]:
    """Check one ARCHIVE against its owning STATUS and its back-link."""
    errors: list[str] = []
    match = ARCHIVE_RE.fullmatch(archive.name)
    if match is None:
        return [f"{archive}:1: task ARCHIVE filename requires <depth>_<order>_<Slug>_ARCHIVE.md"]
    base = archive.name.removesuffix("_ARCHIVE.md")
    task = tasks.get(base)
    if task is None:
        return [f"{archive}:1: ARCHIVE has no owning task record {base}_STATUS.md"]
    if task["kind"] != "STATUS":
        return [f"{archive}:1: a legacy PLAN/RESULT task cannot have an ARCHIVE"]
    text = archive.read_text(encoding="utf-8")
    block = leading_metadata(text)
    fields = {name: block.get(name, []) for name in ARCHIVE_FIELDS}
    for name in ARCHIVE_FIELDS:
        if len(fields[name]) != 1 or not fields[name][0][1]:
            errors.append(f"{archive}:1: task ARCHIVE requires one nonempty {name}:")
    if (field := fields["Task"]) and len(field) == 1 and field[0][1] != task["task"]:
        errors.append(f"{archive}:{field[0][0]}: Task: must match the STATUS Task {task['task']}")
    if (field := fields["Status"]) and len(field) == 1 and field[0][1]:
        expected = f"{base}_STATUS.md"
        if field[0][1] != expected:
            errors.append(f"{archive}:{field[0][0]}: Status: must declare the matching sibling {expected}")
        elif (archive.parent / expected).resolve() != task["path"].resolve():
            errors.append(f"{archive}:{field[0][0]}: Status: must resolve to the owning STATUS")
    if not instruction_body_present(text, ARCHIVE_FIELDS):
        errors.append(f"{archive}:1: ARCHIVE requires moved history beyond its metadata")
    return errors


def validate_result_record(result: Path, plan: Path, bundle: Path, is_root: bool, is_closed: bool) -> list[str]:
    """Check one RESULT record against its PLAN's current revision and state rules."""
    errors: list[str] = []
    text = result.read_text(encoding="utf-8")
    fields = {name: metadata(text, name) for name in (*RESULT_FIELDS, *RESULT_EXTRA_FIELDS)}
    for name in RESULT_FIELDS:
        if len(fields[name]) != 1 or not fields[name][0][1]:
            errors.append(f"{result}:1: task RESULT requires one nonempty {name}:")

    def single(name: str) -> tuple[int, str] | None:
        values = fields[name]
        return values[0] if len(values) == 1 and values[0][1] else None

    plan_text = plan.read_text(encoding="utf-8")
    plan_task = metadata(plan_text, "Task")
    plan_revision = metadata(plan_text, "Revision")
    if (field := single("Task")) is not None and (len(plan_task) != 1 or field[1] != plan_task[0][1]):
        errors.append(f"{result}:{field[0]}: Task: must match the owning PLAN")
    revision: int | None = None
    if (field := single("Plan revision")) is not None:
        if not re.fullmatch(r"[1-9][0-9]*", field[1]):
            errors.append(f"{result}:{field[0]}: Plan revision: must be a positive decimal integer")
        elif len(plan_revision) == 1 and re.fullmatch(r"[1-9][0-9]*", plan_revision[0][1]):
            revision = int(field[1])
            if revision > int(plan_revision[0][1]):
                errors.append(f"{result}:{field[0]}: Plan revision: rejects a future PLAN revision")
    if (field := single("Execution owner")) is not None and not attributable(field[1]):
        errors.append(f"{result}:{field[0]}: Execution owner: requires a native session identity or unavailable with reason")
    state = single("State")
    if state is not None and state[1] not in RECORD_STATES:
        errors.append(f"{result}:{state[0]}: State: requires todo, InProgress, Done, await or rejected")
    terminal = state is not None and state[1] in TERMINAL_STATES
    if state is not None and not terminal:
        if len(fields["Next"]) != 1 or not fields["Next"][0][1]:
            errors.append(f"{result}:1: nonterminal task RESULT requires one nonempty Next:")
    if is_closed and not terminal:
        errors.append(f"{result}:1: closed task tree requires a terminal RESULT state")
    if state is not None and state[1] == "Done":
        if revision is not None and len(plan_revision) == 1 and revision != int(plan_revision[0][1]):
            errors.append(f"{result}:1: Done requires the current PLAN revision")
        field_names = (*RESULT_FIELDS, *RESULT_EXTRA_FIELDS)
        has_body = any(
            line.strip() and not line.lstrip().startswith("#")
            and not any(re.match(rf"^{re.escape(name)}:", line) for name in field_names)
            for _number, line in visible_lines(text)
        )
        if not has_body:
            errors.append(f"{result}:1: Done requires evidence in the RESULT body")
    if is_root:
        mode = single("Mode")
        if mode is None or mode[1] not in ROOT_RESULT_MODES:
            errors.append(f"{result}:1: root RESULT requires Mode: overview or focus")
        if (field := single("Focus")) is None:
            errors.append(f"{result}:1: root RESULT requires Focus: pointing at a PLAN in this issue")
    focus = single("Focus")
    if focus is not None:
        target = (result.parent / focus[1]).resolve()
        if (
            not target.is_file() or target.is_symlink() or PLAN_RE.fullmatch(target.name) is None
            or bundle.resolve() not in target.parents
        ):
            errors.append(f"{result}:{focus[0]}: Focus: must point at an existing PLAN in this task tree")
    return errors


def validate_input_fields(input_path: Path, task_record: Path, role: str, task_chain: str) -> list[str]:
    """Check one role INPUT against its filename, task record and assignment identity."""
    errors: list[str] = []
    match = ASSIGN_INPUT_RE.fullmatch(input_path.name)
    if match is None:
        return [f"{input_path}:1: assignment INPUT filename requires <order>_<Slug>_INPUT.md"]
    order, slug = match.group("order"), match.group("slug")
    task_field = "Task STATUS" if STATUS_RE.fullmatch(task_record.name) else "Task PLAN"
    other_field = "Task PLAN" if task_field == "Task STATUS" else "Task STATUS"
    field_names = (*INPUT_FIELDS, task_field)
    text = input_path.read_text(encoding="utf-8")
    fields = {name: metadata(text, name) for name in field_names}
    other_values = metadata(text, other_field)
    for name in INPUT_FIELDS:
        if len(fields[name]) != 1 or not fields[name][0][1]:
            errors.append(f"{input_path}:1: assignment INPUT requires one nonempty {name}:")
    if len(fields[task_field]) != 1 or not fields[task_field][0][1]:
        errors.append(f"{input_path}:1: assignment INPUT requires one nonempty {task_field}:")
    if other_values:
        errors.append(
            f"{input_path}:{other_values[0][0]}: INPUT names {other_field} for a "
            f"{'STATUS' if task_field == 'Task STATUS' else 'legacy PLAN'} task; use {task_field}"
        )

    def single(name: str) -> tuple[int, str] | None:
        values = fields[name]
        return values[0] if len(values) == 1 and values[0][1] else None

    if (field := single(task_field)) is not None and (input_path.parent / field[1]).resolve() != task_record.resolve():
        errors.append(f"{input_path}:{field[0]}: {task_field}: must point at the containing task's record")
    assignment = f"{task_chain}.{role}.{slug}"
    if (field := single("Assignment")) is not None and field[1] != assignment:
        errors.append(f"{input_path}:{field[0]}: Assignment: must be {assignment}")
    if (field := single("Order")) is not None and field[1] != f"0x{order}":
        errors.append(f"{input_path}:{field[0]}: Order: must agree with the filename prefix 0x{order}")
    if (field := single("Revision")) is not None and not re.fullmatch(r"[1-9][0-9]*", field[1]):
        errors.append(f"{input_path}:{field[0]}: Revision: must be a positive decimal integer")
    if (field := single("Owner")) is not None and not attributable(field[1]):
        errors.append(f"{input_path}:{field[0]}: Owner: requires a native session identity or unavailable with reason")
    if (field := single("Mode")) is not None and field[1] not in TASK_MODES:
        errors.append(f"{input_path}:{field[0]}: Mode: requires Async or Sync")
    if (field := single("OUTPUT")) is not None and field[1] != f"{order}_{slug}_OUTPUT.md":
        errors.append(f"{input_path}:{field[0]}: OUTPUT: must declare the matching sibling {order}_{slug}_OUTPUT.md")
    if not instruction_body_present(text, field_names):
        errors.append(f"{input_path}:1: assignment INPUT requires a nonempty instruction body (outcome and acceptance evidence)")
    return errors


def validate_output_record(output: Path, input_path: Path, is_closed: bool) -> list[str]:
    """Check one role OUTPUT against its INPUT's current revision and state rules."""
    errors: list[str] = []
    text = output.read_text(encoding="utf-8")
    fields = {name: metadata(text, name) for name in (*OUTPUT_FIELDS, "Next")}
    for name in OUTPUT_FIELDS:
        if len(fields[name]) != 1 or not fields[name][0][1]:
            errors.append(f"{output}:1: assignment OUTPUT requires one nonempty {name}:")

    def single(name: str) -> tuple[int, str] | None:
        values = fields[name]
        return values[0] if len(values) == 1 and values[0][1] else None

    input_text = input_path.read_text(encoding="utf-8")
    input_assignment = metadata(input_text, "Assignment")
    input_revision = metadata(input_text, "Revision")
    if (field := single("Assignment")) is not None and (len(input_assignment) != 1 or field[1] != input_assignment[0][1]):
        errors.append(f"{output}:{field[0]}: Assignment: must match the owning INPUT")
    revision: int | None = None
    if (field := single("Input revision")) is not None:
        if not re.fullmatch(r"[1-9][0-9]*", field[1]):
            errors.append(f"{output}:{field[0]}: Input revision: must be a positive decimal integer")
        elif len(input_revision) == 1 and re.fullmatch(r"[1-9][0-9]*", input_revision[0][1]):
            revision = int(field[1])
            if revision > int(input_revision[0][1]):
                errors.append(f"{output}:{field[0]}: Input revision: rejects a future INPUT revision")
    if (field := single("Execution owner")) is not None and not attributable(field[1]):
        errors.append(f"{output}:{field[0]}: Execution owner: requires a native session identity or unavailable with reason")
    state = single("State")
    if state is not None and state[1] not in RECORD_STATES:
        errors.append(f"{output}:{state[0]}: State: requires todo, InProgress, Done, await or rejected")
    terminal = state is not None and state[1] in TERMINAL_STATES
    if state is not None and not terminal:
        if len(fields["Next"]) != 1 or not fields["Next"][0][1]:
            errors.append(f"{output}:1: nonterminal assignment OUTPUT requires one nonempty Next:")
    if is_closed and not terminal:
        errors.append(f"{output}:1: closed task tree requires a terminal OUTPUT state")
    if state is not None and state[1] == "Done":
        if revision is not None and len(input_revision) == 1 and revision != int(input_revision[0][1]):
            errors.append(f"{output}:1: Done requires the current INPUT revision")
        field_names = (*OUTPUT_FIELDS, "Next")
        has_body = any(
            line.strip() and not line.lstrip().startswith("#")
            and not any(re.match(rf"^{re.escape(name)}:", line) for name in field_names)
            for _number, line in visible_lines(text)
        )
        if not has_body:
            errors.append(f"{output}:1: Done requires evidence in the OUTPUT body")
    return errors


def validate_role_dir(group: Path, role: str, task_record: Path, task_chain: str, is_closed: bool) -> list[str]:
    """Validate one role folder: independent INPUT/OUTPUT assignment pairs."""
    errors: list[str] = []
    inputs: dict[str, Path] = {}
    outputs: dict[str, Path] = {}
    orders: list[tuple[str, Path]] = []
    slugs: list[tuple[str, Path]] = []
    record_links = linked_paths(task_record)
    for entry in sorted(group.iterdir()):
        if entry.is_symlink():
            errors.append(f"{entry}:1: symlink entries are not allowed in a task record tree")
            continue
        if entry.is_dir():
            errors.append(f"{entry}:1: role folders hold only INPUT/OUTPUT pairs and .gitkeep")
            continue
        if entry.name == ".gitkeep":
            continue
        if (match := ASSIGN_INPUT_RE.fullmatch(entry.name)) is not None:
            base = entry.name.removesuffix("_INPUT.md")
            inputs[base] = entry
            orders.append((match.group("order"), entry))
            slugs.append((match.group("slug"), entry))
        elif (match := ASSIGN_OUTPUT_RE.fullmatch(entry.name)) is not None:
            outputs[entry.name.removesuffix("_OUTPUT.md")] = entry
        else:
            errors.append(f"{entry}:1: role folders hold only INPUT/OUTPUT pairs and .gitkeep")
    widths = {len(order) for order, _path in orders}
    if len(widths) > 1:
        errors.append(f"{group}:1: assignment orders must share one width within the role")
    for values, label in ((orders, "order"), (slugs, "slug")):
        seen: set[str] = set()
        for value, path in values:
            if value in seen:
                errors.append(f"{path}:1: duplicate assignment {label} {value} within the role")
            seen.add(value)
    for base, input_path in sorted(inputs.items()):
        errors.extend(validate_input_fields(input_path, task_record, role, task_chain))
        if input_path.resolve() not in record_links:
            errors.append(f"{input_path}:1: assignment INPUT is not linked from its task record")
        output = outputs.get(base)
        if output is not None:
            errors.extend(validate_output_record(output, input_path, is_closed))
    for base, output in sorted(outputs.items()):
        if base not in inputs:
            errors.append(f"{output}:1: OUTPUT has no matching INPUT")
    return errors


def record_match(path: Path) -> re.Match:
    """Grammar match of one already-classified task record filename."""
    match = RECORD_RE.fullmatch(path.name)
    assert match is not None
    return match


def validate_siblings(
    directory: Path,
    statuses: dict[str, Path],
    plans: dict[str, Path],
    results: dict[str, Path],
    archives: dict[str, Path],
    issue: Path,
    bundle: Path,
    depth: int,
    parent_record: Path | None,
    parent_chain: str,
    is_closed: bool,
    references: set[Path],
    at_root: bool,
) -> tuple[list[str], dict[str, dict]]:
    """Validate one directory's task records; return per-stem task info.

    A task holds either a canonical STATUS with an optional ARCHIVE or the legacy
    PLAN/RESULT pair, never both. Sibling order/slug uniqueness and equal order
    width are task-local; role assignments are validated separately.
    """
    errors: list[str] = []
    records = [*statuses.values(), *plans.values()]
    if at_root and len(records) != 1:
        errors.append(f"{directory}:1: task tree companion requires exactly one depth-0 root task record")
    orders = [(record_match(path).group("order"), path) for path in records]
    slugs = [(record_match(path).group("slug"), path) for path in records]
    widths = {len(order) for order, _path in orders}
    if len(widths) > 1:
        errors.append(f"{directory}:1: sibling task orders must share one width")
    for values, label in ((orders, "order"), (slugs, "slug")):
        seen: set[str] = set()
        for value, path in values:
            if value in seen:
                errors.append(f"{path}:1: duplicate sibling {label} {value}")
            seen.add(value)
    tasks: dict[str, dict] = {}
    for stem, status in sorted(statuses.items()):
        status_errors, info = validate_status_fields(status, issue, bundle, depth, parent_record, parent_chain, is_closed)
        errors.extend(status_errors)
        if stem in plans:
            errors.append(f"{status}:1: task has both a STATUS record and a legacy PLAN/RESULT pair")
        if status.resolve() not in references:
            errors.append(f"{status}:1: task STATUS is not linked from its owning issue")
        tasks[stem] = info
    for stem, plan in sorted(plans.items()):
        if stem in statuses:
            continue
        errors.extend(validate_plan_fields(plan, issue, depth, parent_record, parent_chain))
        if plan.resolve() not in references:
            errors.append(f"{plan}:1: task PLAN is not linked from its owning issue")
        slug = record_match(plan).group("slug")
        tasks[stem] = {
            "path": plan,
            "kind": "PLAN",
            "task": f"{parent_chain}.{slug}" if parent_chain else slug,
        }
    for _stem, archive in sorted(archives.items()):
        errors.extend(validate_archive_record(archive, tasks))
    for stem, result in sorted(results.items()):
        if stem in statuses:
            errors.append(f"{result}:1: legacy RESULT belongs to a migrated STATUS task; keep one record")
            continue
        plan = plans.get(stem)
        if plan is None:
            errors.append(f"{result}:1: RESULT has no matching PLAN")
            continue
        errors.extend(validate_result_record(result, plan, bundle, depth == 0, is_closed))
    if is_closed:
        for stem, plan in sorted(plans.items()):
            if stem not in results and stem not in statuses:
                errors.append(f"{plan}:1: closed task tree requires a terminal RESULT for every PLAN")
    return errors, tasks


def validate_task_dir(
    task_dir: Path,
    task_record: Path,
    issue: Path,
    bundle: Path,
    is_closed: bool,
    depth: int,
    chain: str,
    references: set[Path],
) -> list[str]:
    """Validate a canonical task directory: four role folders plus direct subtasks.

    Role folders hold INPUT/OUTPUT assignments (no depth); subtask STATUS records
    (or legacy PLAN/RESULT pairs) are direct children at depth+1, each with its
    own four-folder directory.
    """
    errors: list[str] = []
    role_dirs: dict[str, Path] = {}
    statuses: dict[str, Path] = {}
    plans: dict[str, Path] = {}
    archives: dict[str, Path] = {}
    results: dict[str, Path] = {}
    child_dirs: dict[str, Path] = {}
    for entry in sorted(task_dir.iterdir()):
        if entry.is_symlink():
            errors.append(f"{entry}:1: symlink entries are not allowed in a task record tree")
            continue
        if entry.is_dir():
            if entry.name in ROLE_DIRS:
                role_dirs[entry.name] = entry
            elif entry.name.endswith("_PLAN"):
                errors.append(f"{entry}:1: deprecated _PLAN container in a role-folder layout")
            else:
                child_dirs[entry.name] = entry
            continue
        if (match := RECORD_RE.fullmatch(entry.name)) is not None:
            base = entry.name.removesuffix(f"_{match.group('kind')}.md")
            kind = match.group("kind")
            if kind == "STATUS":
                statuses[base] = entry
            elif kind == "ARCHIVE":
                archives[base] = entry
            elif kind == "PLAN":
                plans[base] = entry
            else:
                results[base] = entry
        else:
            errors.append(f"{entry}:1: task directories hold only role folders, task records and task directories")
    missing = [name for name in ROLE_DIRS if name not in role_dirs]
    if missing:
        errors.append(f"{task_dir}:1: partial role folders: missing {', '.join(missing)}")
    sibling_errors, tasks = validate_siblings(
        task_dir, statuses, plans, results, archives, issue, bundle, depth + 1, task_record, chain, is_closed, references, False,
    )
    errors.extend(sibling_errors)
    for base, child_dir in sorted(child_dirs.items()):
        if base not in tasks:
            errors.append(f"{child_dir}:1: record directory has no same-stem task record")
    for stem, task in sorted(tasks.items()):
        child_dir = child_dirs.get(stem)
        if child_dir is None:
            errors.append(f"{task['path']}:1: subtask requires a same-stem directory with all four role folders")
        else:
            errors.extend(validate_task_dir(child_dir, task["path"], issue, bundle, is_closed, depth + 1, task["task"], references))
    for role in ROLE_DIRS:
        group = role_dirs.get(role)
        if group is not None:
            errors.extend(validate_role_dir(group, role, task_record, chain, is_closed))
    return errors


def validate_record_dir(
    directory: Path,
    issue: Path,
    bundle: Path,
    is_closed: bool,
    depth: int,
    parent_record: Path | None,
    parent_chain: str,
    references: set[Path],
    at_root: bool,
) -> list[str]:
    """Validate one record directory: sibling task records and child containers."""
    errors: list[str] = []
    statuses: dict[str, Path] = {}
    plans: dict[str, Path] = {}
    archives: dict[str, Path] = {}
    results: dict[str, Path] = {}
    containers: list[Path] = []
    legacy_names = {"JOURNAL.md", "HISTORY.md"}
    for entry in sorted(directory.iterdir()):
        if entry.is_symlink():
            if not at_root or entry.is_dir():
                errors.append(f"{entry}:1: symlink entries are not allowed in a task record tree")
            continue
        if entry.is_dir():
            containers.append(entry)
            continue
        if at_root and (entry.name in legacy_names or PROMPT_RE.fullmatch(entry.name) or RESPONSE_RE.fullmatch(entry.name) or NOTE_RE.fullmatch(entry.name)):
            continue
        if (match := RECORD_RE.fullmatch(entry.name)) is not None:
            base = entry.name.removesuffix(f"_{match.group('kind')}.md")
            kind = match.group("kind")
            if kind == "STATUS":
                statuses[base] = entry
            elif kind == "ARCHIVE":
                archives[base] = entry
            elif kind == "PLAN":
                plans[base] = entry
            else:
                results[base] = entry
        elif not at_root:
            errors.append(f"{entry}:1: record containers hold only task records and same-stem directories")
    sibling_errors, tasks = validate_siblings(
        directory, statuses, plans, results, archives, issue, bundle, depth, parent_record, parent_chain, is_closed, references, at_root,
    )
    errors.extend(sibling_errors)
    children: dict[str, Path] = {}
    for container in containers:
        name = container.name
        if name in tasks:
            base = name
        elif name.endswith("_PLAN") and name.removesuffix("_PLAN") in tasks:
            base = name.removesuffix("_PLAN")
            if tasks[base]["kind"] != "PLAN":
                errors.append(f"{container}:1: deprecated _PLAN container names a STATUS task; use {base}/ with all four role folders")
                continue
        else:
            base = name.removesuffix("_PLAN")
            errors.append(f"{container}:1: record directory has no same-stem task record {base}_STATUS.md")
            continue
        if base in children:
            errors.append(f"{container}:1: task has both canonical and deprecated child containers")
        else:
            children[base] = container
    for stem, task in sorted(tasks.items()):
        container = children.get(stem)
        if container is None or container.is_symlink():
            continue
        role_count = sum(1 for name in ROLE_DIRS if (container / name).is_dir())
        if role_count == len(ROLE_DIRS):
            errors.extend(validate_task_dir(container, task["path"], issue, bundle, is_closed, depth, task["task"], references))
        elif role_count:
            errors.append(f"{container}:1: partial role folders: a role-folder task needs all four role folders")
        else:
            errors.extend(validate_record_dir(container, issue, bundle, is_closed, depth + 1, task["path"], task["task"], references, False))
    return errors


def pending_result(root: Path, target: Path) -> bool:
    """Allow only a valid open PLAN's declared, not-yet-written RESULT."""
    if target.exists() or RESULT_RE.fullmatch(target.name) is None:
        return False
    plan = target.with_name(f"{target.name.removesuffix('_RESULT.md')}_PLAN.md")
    context = open_plan_context(plan, root)
    if context is None:
        return False
    issue, _bundle, parent_plan, depth, parent_chain = context
    if validate_plan_fields(plan, issue, depth, parent_plan, parent_chain):
        return False
    declared = metadata(plan.read_text(encoding="utf-8"), "RESULT")
    return len(declared) == 1 and (plan.parent / declared[0][1]).resolve() == target.resolve()


def open_input_context(input_path: Path, root: Path) -> tuple[Path, Path, str, str] | None:
    """Locate an open assignment INPUT: (issue, task PLAN, role, task chain)."""
    if input_path.is_symlink() or not input_path.is_file():
        return None
    role_dir = input_path.parent
    if role_dir.name not in ROLE_DIRS or role_dir.is_symlink():
        return None
    directory = role_dir.parent
    task_plan: Path | None = None
    chain: list[str] = []
    while True:
        if not TASK_DIR_RE.fullmatch(directory.name):
            break
        if directory.is_symlink():
            return None
        found = container_parent_plan(directory)
        if found is None:
            return None
        candidate, match = found
        if task_plan is None:
            task_plan = candidate
        chain.append(match.group("slug"))
        directory = directory.parent
    if task_plan is None or directory.is_symlink() or directory.parent.resolve() != (root / "open").resolve():
        return None
    issue = directory.with_suffix(".md")
    if not issue.is_file():
        return None
    return issue, task_plan, role_dir.name, ".".join(reversed(chain))


def pending_output(root: Path, target: Path) -> bool:
    """Allow only a valid open INPUT's declared, not-yet-written OUTPUT."""
    if target.exists() or ASSIGN_OUTPUT_RE.fullmatch(target.name) is None:
        return False
    input_path = target.with_name(f"{target.name.removesuffix('_OUTPUT.md')}_INPUT.md")
    context = open_input_context(input_path, root)
    if context is None:
        return False
    _issue, task_plan, role, task_chain = context
    if validate_input_fields(input_path, task_plan, role, task_chain):
        return False
    declared = metadata(input_path.read_text(encoding="utf-8"), "OUTPUT")
    return len(declared) == 1 and (input_path.parent / declared[0][1]).resolve() == target.resolve()


def opened_matches_name(name: str, opened: str) -> bool:
    """Accept legacy equality and short-date agreement with the full Opened date.

    Short `y-mm-dd_` filenames must carry the opened date's final year digit and
    its month/day, and the full opened date must be a real calendar date; the
    century is never inferred from the filename.
    """
    shape = OPENED_FULL_RE.fullmatch(opened)
    if shape is None:
        return False
    if SHORT_ISSUE_RE.fullmatch(name):
        year, month, day = shape.group(1), shape.group(2), shape.group(3)
        try:
            date(int(year), int(month), int(day))
        except ValueError:
            return False
        return name.startswith(f"{year[-1]}-{month}-{day}_")
    return name.startswith(opened + "_")


def validate_navigator(issue: Path, is_closed: bool) -> list[str]:
    body = issue.read_text(encoding="utf-8")
    errors: list[str] = []
    lines = list(visible_lines(body))
    if not lines or not re.fullmatch(r"#\s+\S.*", lines[0][1]):
        errors.append(f"{issue}:1: navigator requires a title")
    first_section = next((number for number, line in lines if re.match(r"#{2,6}\s", line)), len(body.splitlines()) + 1)
    if not (ISSUE_RE.fullmatch(issue.name) or SHORT_ISSUE_RE.fullmatch(issue.name)):
        errors.append(f"{issue}:1: issue filename must be <YYYY-MM-DD_HHhMMmSSs>_<kebab-slug>.md or <y-MM-DD>_<UpperCamelCase>.md")
    for field in ("Opened", "Status", "Owner", "Contents"):
        values = metadata(body, field)
        if len(values) != 1 or values[0][0] >= first_section or (field != "Contents" and not values[0][1]):
            errors.append(f"{issue}:1: navigator requires one {field}:")
    opened = metadata(body, "Opened")
    if opened and not opened_matches_name(issue.name, opened[0][1]):
        errors.append(f"{issue}:{opened[0][0]}: Opened: must match the creation prefix")
    status = metadata(body, "Status")
    if status and status[0][1].split(" — ", 1)[0] not in VOCAB:
        errors.append(f"{issue}:{status[0][0]}: Status: must use one controlled token")
    owners = metadata(body, "Owner")
    if owners and not attributable(owners[0][1]):
        errors.append(f"{issue}:{owners[0][0]}: Owner: requires a native session identity or unavailable with reason")
    contents = metadata(body, "Contents")
    jump_links = [normalized[1] for number, target in markdown_links(body) if contents and contents[0][0] <= number < first_section and (normalized := local_destination(target)) is not None and not normalized[0] and normalized[1]]
    if not jump_links:
        errors.append(f"{issue}:1: Contents: requires section anchor links")
    elif any(target not in heading_anchors(body) for target in jump_links):
        errors.append(f"{issue}:{contents[0][0]}: Contents: links to missing issue heading")
    bundle = issue.with_suffix("")
    task_tree = companion_is_task_tree(bundle)
    journal = bundle / "JOURNAL.md"
    if not journal.is_file():
        if not task_tree:
            errors.append(f"{issue}:1: missing companion JOURNAL.md")
    elif journal.resolve() not in linked_paths(issue):
        errors.append(f"{issue}:1: JOURNAL.md is not linked from owning navigator")
    errors.extend(validate_task_slices(issue, body, journal))
    slice_body = "\n".join(line for number, line in lines if number >= first_section)
    if task_tree:
        task_paths = {
            path.resolve()
            for path in iter_record_files(bundle)
            if STATUS_RE.fullmatch(path.name) or PLAN_RE.fullmatch(path.name)
        }
        slices = [paragraph for paragraph in re.split(r"\n\s*\n", slice_body) if STATE_RE.search(paragraph)]
        if not any(
            (issue.parent / normalized[0]).resolve() in task_paths
            for paragraph in slices
            for _line, target in markdown_links(paragraph)
            if (normalized := local_destination(target)) is not None
        ):
            errors.append(f"{issue}:1: navigator requires a task slice with a state marker and a linked task record")
    else:
        slices = [paragraph for paragraph in re.split(r"\n\s*\n", slice_body) if STATE_RE.search(paragraph) and attributable(paragraph)]
        if not any(
            (issue.parent / normalized[0]).resolve() == journal.resolve()
            for paragraph in slices
            for _line, target in markdown_links(paragraph)
            if (normalized := local_destination(target)) is not None
        ):
            errors.append(f"{issue}:1: navigator requires a task slice with state marker, session identity and JOURNAL link")
    if is_closed:
        closed = metadata(body, "Closed")
        if len(closed) != 2 or closed[0][0] >= first_section or not closed[0][1] or closed[0][1] != closed[-1][1] or not body.rstrip().endswith(f"Closed: {closed[-1][1]}"):
            errors.append(f"{issue}:1: closed navigator requires matching header and EOF Closed:")
        if not any(re.fullmatch(r"## Result\s*", line) for _number, line in visible_lines(body)):
            errors.append(f"{issue}:1: closed navigator requires ## Result")
    return errors


def relocated_repository_path(repo: Path, path: Path) -> Path:
    """Map recorded roots and a shared jj checkout without rewriting transcripts."""
    roots: list[str] = []
    pointer = repo / ".jj/repo"
    if pointer.is_file():
        shared = (pointer.parent / pointer.read_text(encoding="utf-8").strip()).resolve()
        if shared.is_dir() and shared.name == "repo" and shared.parent.name == ".jj":
            roots.append(str(shared.parent.parent))
    record = repo / "doc/repository-relocations.json"
    if record.is_file():
        recorded = json.loads(record.read_text(encoding="utf-8"))["previous_roots"]
        if not isinstance(recorded, list) or any(not isinstance(root, str) or not Path(root).is_absolute() for root in recorded):
            raise ValueError(f"{record}: previous_roots must be a list of absolute paths")
        roots.extend(recorded)
    for root in roots:
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        return (repo / relative).resolve()
    return path


def assignment_digest(content: bytes) -> str:
    """Pin the frozen assignment while allowing receipt-bound session/contact headers."""
    payload = []
    header = True
    for line in content.splitlines(keepends=True):
        if re.match(rb"^#{1,6}\s", line):
            header = False
        if header and line.startswith((b"Delegate session:", b"Coordinator session:", b"Coordinator contact:")):
            continue
        payload.append(line)
    return hashlib.sha256(b"".join(payload)).hexdigest()


def issue_opened(issue: Path) -> str:
    """The issue's full `Opened:` timestamp, or "" when absent/unreadable."""
    try:
        values = metadata(issue.read_text(encoding="utf-8"), "Opened")
    except (OSError, UnicodeDecodeError):
        return ""
    return values[0][1] if values else ""


def issue_harvest_stems(issue: Path, opened: str) -> set[str]:
    """Harvest-time stems of one issue: its current stem plus the renamed
    counterpart derived from the full Opened timestamp, so a post-harvest
    rename keeps matching the frozen registry. The century is never inferred
    beyond what the full Opened evidence states."""
    stems = {issue.stem}
    shape = OPENED_FULL_RE.fullmatch(opened) if opened else None
    if shape is None:
        return stems
    stamp = shape.group(0)
    date = stamp[:10]
    if SHORT_ISSUE_RE.fullmatch(issue.name):
        slug = issue.stem.split("_", 1)[1]
        stems.add(f"{stamp}_{slug}")
    else:
        parts = issue.stem.split("_", 2)
        if len(parts) == 3:
            stems.add(f"{shape.group(1)[-1]}-{date[5:]}_{parts[2]}")
    return stems


def harvested_transcript(repo: Path, prompt: Path, issue: Path, owner: Path | None, response: Path | None) -> bool:
    """Recognize an exact completed workspace handoff; never redirect live targets."""
    registry = repo / "doc/transcript-origins.json"
    if owner is None or response is None or not registry.is_file():
        return False
    records = json.loads(registry.read_text(encoding="utf-8"))["harvests"]
    fields = {"issue_stem", "prompt", "source_workdir", "declared_issue", "declared_response", "task_sha256", "response_sha256"}
    if not isinstance(records, list) or any(not isinstance(row, dict) or not fields <= row.keys()
                                           or any(not isinstance(row[field], str) for field in fields) for row in records):
        raise ValueError(f"{registry}: harvests must contain complete transcript origin records")
    opened = issue_opened(issue)
    stems = issue_harvest_stems(issue, opened)
    matches = [row for row in records if row["issue_stem"] in stems and row["prompt"] == prompt.name]
    if len(matches) > 1:
        raise ValueError(f"{registry}: duplicate transcript origin for {issue.stem}/{prompt.name}")
    if not matches:
        return False
    row = matches[0]
    workdir = Path(row["source_workdir"])
    source_issue, source_response = Path(row["declared_issue"]), Path(row["declared_response"])
    # The archive month comes from the full Opened evidence, never the short
    # filename: `6-11-13` must archive under the real `2026-11` month.
    month = opened[:7] if OPENED_FULL_RE.fullmatch(opened) else None
    locations = set()
    for stem in stems:
        locations.add(workdir / "doc/issues/open" / f"{stem}.md")
        if month:
            locations.add(workdir / "doc/issues/closed" / month / f"{stem}.md")
    local_report = prompt.parent / response.name
    return (workdir.is_absolute() and source_issue in locations and owner == source_issue
            and response == source_response and source_response.parent == source_issue.with_suffix("")
            and local_report.is_file() and not local_report.is_symlink()
            and row["task_sha256"] == assignment_digest(prompt.read_bytes())
            and row["response_sha256"] == hashlib.sha256(local_report.read_bytes()).hexdigest())


def validate_prompt(prompt: Path, issue: Path, is_closed: bool) -> list[str]:
    text = prompt.read_text(encoding="utf-8")
    errors: list[str] = []
    raw_lines = text.splitlines()
    cursor = 0
    while cursor < len(raw_lines) and raw_lines[cursor].startswith("Delegate session:"):
        value = raw_lines[cursor].removeprefix("Delegate session:").strip()
        if not session_header(value, pending=not is_closed):
            errors.append(f"{prompt}:{cursor + 1}: invalid Delegate session metadata")
        cursor += 1
    if cursor == 0:
        errors.append(f"{prompt}:1: PROMPT must begin with Delegate session metadata")
    for field in ("Coordinator session", "Coordinator workdir", "Coordinator contact"):
        line = raw_lines[cursor] if cursor < len(raw_lines) else ""
        value = line.removeprefix(f"{field}:").strip() if line.startswith(f"{field}:") else ""
        valid = bool(value)
        if field == "Coordinator session":
            valid = session_header(value)
        elif field == "Coordinator workdir":
            valid = Path(value).is_absolute()
        if not valid:
            errors.append(f"{prompt}:{cursor + 1}: invalid leading {field} metadata")
        cursor += 1
    boundary = first_heading_line(text)
    ownership = ownership_fields(text, boundary)
    if len(ownership) != 1 or not ownership[0][1]:
        errors.append(f"{prompt}:1: PROMPT requires exactly one nonempty Issue: or Owning issue:")
    for field in ("Role", "Scope", "Model"):
        values = metadata(text, field, boundary)
        if len(values) != 1 or not values[0][1]:
            errors.append(f"{prompt}:1: PROMPT requires one nonempty {field}:")
    skills = metadata(text, "Skill", boundary) + [
        (number, value.strip())
        for number, values in metadata(text, "Skills", boundary)
        for value in values.split(";")
    ]
    if not skills or any(not value for _number, value in skills):
        errors.append(f"{prompt}:1: PROMPT requires one or more nonempty Skill:")
    for number, value in skills:
        if value and "SKILL.md" not in value:
            errors.append(f"{prompt}:{number}: Skill: must name a SKILL.md")
    model = metadata(text, "Model", boundary)
    if model and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]*", model[0][1]):
        errors.append(f"{prompt}:{model[0][0]}: Model: requires a model identifier")
    effort = metadata(text, "Reasoning effort", boundary)
    if len(effort) != 1 or not effort[0][1] or effort_token(effort[0][1]) is None:
        errors.append(f"{prompt}:{effort[0][0] if effort else 1}: Reasoning effort: requires an effort token")
    responders = metadata(text, "Responders", boundary)
    if responders and not responder_tags(text):
        errors.append(f"{prompt}:{responders[0][0]}: Responders: requires unique comma-separated kebab tags and a read-only role")
    metadata_lines = {
        number
        for field in PROMPT_METADATA_FIELDS
        for number, _value in metadata(text, field, None if field in {"RESPONSE", "Report", "Response path"} else boundary)
    }
    if not any(
        line.strip() and not line.lstrip().startswith("#")
        for number, line in visible_lines(text)
        if number not in metadata_lines
    ):
        errors.append(f"{prompt}:1: PROMPT requires a nonempty assigned body")
    expected_owners = {issue.resolve()}
    expected_bundles = {issue.with_suffix("").resolve()}
    if is_closed:
        historical_roots = {issue_root(issue, True)}
        workdirs = metadata(text, "Coordinator workdir", boundary)
        if len(workdirs) == 1 and Path(workdirs[0][1]).is_absolute():
            historical_roots.add(Path(workdirs[0][1]) / "doc/issues")
        for historical_root in historical_roots:
            for location in (Path("open"), Path("closed") / issue.parent.name):
                original = historical_root / location / issue.name
                expected_owners.add(original.resolve())
                expected_bundles.add(original.with_suffix("").resolve())
    owner = (prompt.parent / ownership[0][1]).resolve() if len(ownership) == 1 and ownership[0][1] else None
    repo = issue_root(issue, is_closed).parent.parent
    response = declared_response(prompt)
    if harvested_transcript(repo, prompt, issue, owner, response):
        owner = issue.resolve()
        response = (prompt.parent / response.name).resolve()
    elif owner is not None:
        owner = relocated_repository_path(repo, owner)
    if owner not in expected_owners:
        errors.append(f"{prompt}:{ownership[0][0] if ownership else 1}: PROMPT does not name its owning issue")
    targets = metadata(text, "RESPONSE") or metadata(text, "Report") or metadata(text, "Response path")
    if len(targets) != 1 or not targets[0][1]:
        errors.append(f"{prompt}:1: PROMPT requires one nonempty RESPONSE:")
    if response is not None:
        response = relocated_repository_path(repo, response)
    prompt_match = PROMPT_RE.fullmatch(prompt.name)
    response_match = RESPONSE_RE.fullmatch(response.name) if response is not None else None
    if response is None or response.parent not in expected_bundles or prompt_match is None or response_match is None or response_match.group("slug") != prompt_match.group("slug"):
        errors.append(f"{prompt}:{targets[0][0] if targets else 1}: PROMPT does not name its matching local response target")
    return errors


def validate_response(response: Path) -> list[str]:
    text = response.read_text(encoding="utf-8")
    lines = list(visible_lines(text))
    errors: list[str] = []
    if not lines or not re.fullmatch(r"Scope:\s*\S+\s+—\s+standing produced:\s*\S.*", lines[0][1]):
        errors.append(f"{response}:1: RESPONSE must begin with nonempty Scope/standing metadata")
    quotes = {
        number for number, line in lines
        if re.match(r"^\s*>\s*\S", line)
        or APPLIED_RULE_RE.search(line)
    }
    if not quotes:
        errors.append(f"{response}:1: RESPONSE requires a quoted applied key rule")
    if not any(number > 1 and number not in quotes and line.strip() and not line.lstrip().startswith("#") for number, line in lines):
        errors.append(f"{response}:1: RESPONSE requires a nonempty report body")
    return errors


def pending_response(root: Path, target: Path) -> bool:
    """Allow only an owned open PROMPT's declared, not-yet-written RESPONSE."""
    if target.exists() or not RESPONSE_RE.fullmatch(target.name):
        return False
    issue = target.parent.with_suffix(".md")
    if issue.parent.resolve() != (root / "open").resolve() or not issue.is_file():
        return False
    for prompt in target.parent.glob("*_PROMPT-*.md"):
        if not response_matches(prompt, target) or validate_prompt(prompt, issue, False):
            continue
        return True
    return False


def validate_companion(issue: Path, bundle: Path, is_closed: bool) -> list[str]:
    errors: list[str] = []
    references = linked_paths(issue)
    task_tree = companion_is_task_tree(bundle)
    for name in ("JOURNAL.md", "HISTORY.md"):
        source = bundle / name
        if source.is_file():
            if source.resolve() not in references:
                errors.append(f"{source}:1: {name} is not linked from owning issue")
            references.update(linked_paths(source))
            if name == "JOURNAL.md" and not task_tree and not any(attributable(line) for _number, line in visible_lines(source.read_text(encoding="utf-8"))):
                errors.append(f"{source}:1: JOURNAL requires a session signature or unavailable identity with reason")
    if task_tree:
        references |= record_link_closure(issue, bundle)
        errors.extend(validate_record_dir(bundle, issue, bundle, is_closed, 0, None, "", references, True))
    prompts: dict[str, Path] = {}
    responses: dict[str, Path] = {}
    valid_responses: set[str] = set()
    for artifact in sorted(bundle.iterdir()):
        if artifact.is_dir():
            if not task_tree:
                errors.append(f"{artifact}:1: nested or symlink entries are not allowed in an issue companion")
            continue
        if artifact.is_symlink():
            errors.append(f"{artifact}:1: nested or symlink entries are not allowed in an issue companion")
            continue
        if artifact.name in {"JOURNAL.md", "HISTORY.md"}:
            continue
        if task_tree and RECORD_RE.fullmatch(artifact.name):
            continue
        is_prompt = PROMPT_RE.fullmatch(artifact.name) is not None
        is_response = RESPONSE_RE.fullmatch(artifact.name) is not None
        is_note = NOTE_RE.fullmatch(artifact.name) is not None
        if not (is_prompt or is_response or is_note):
            errors.append(f"{artifact}:1: companion entries must be JOURNAL.md, HISTORY.md, PROMPT, RESPONSE, item-note markdown or STATUS/ARCHIVE/PLAN/RESULT task records")
            continue
        if artifact.resolve() not in references:
            errors.append(f"{artifact}:1: {'item note' if is_note else 'transcript'} is not linked from owning issue, JOURNAL.md or HISTORY.md")
        if is_prompt:
            prompts[artifact.name] = artifact
            errors.extend(validate_prompt(artifact, issue, is_closed))
        elif is_response:
            responses[artifact.name] = artifact
            response_errors = validate_response(artifact)
            errors.extend(response_errors)
            if not response_errors:
                valid_responses.add(artifact.name)
    for response in responses.values():
        candidates = [prompt for prompt in prompts.values() if response_matches(prompt, response)]
        if not candidates:
            errors.append(f"{response}:1: RESPONSE has no matching prompt")
            continue
    if is_closed:
        for prompt in prompts.values():
            target = declared_response(prompt)
            if target is None:
                continue
            tags = responder_tags(prompt.read_text(encoding="utf-8"))
            expected = [(f"{target.stem}-{tag}.md", f"responder '{tag}'") for tag in tags] if tags else [(target.name, "declared target")]
            for name, label in expected:
                if name not in responses:
                    errors.append(f"{prompt}:1: closed issue PROMPT has no response: missing {label} {name}")
                elif name not in valid_responses:
                    errors.append(f"{prompt}:1: closed issue PROMPT has no valid response: {label} {name}")
    return errors


def validate_issue_root(root: Path) -> list[str]:
    errors: list[str] = []
    closed = root / "closed"
    if closed.is_dir() and not closed.is_symlink():
        for entry in sorted(closed.iterdir()):
            if entry.is_symlink() and re.fullmatch(r"\d{4}-\d{2}", entry.name):
                errors.append(f"{entry}:1: closed month must not be a symlink")
    locations = issue_locations(root)
    for location, is_closed in locations:
        for issue in sorted(location.glob("*.md")):
            if issue.is_symlink() or not issue.is_file():
                errors.append(f"{issue}:1: current navigator must be a regular file")
                continue
            errors.extend(validate_navigator(issue, is_closed))
        for bundle in sorted(path for path in location.iterdir() if path.is_dir()):
            issue = location / f"{bundle.name}.md"
            if bundle.is_symlink():
                errors.append(f"{bundle}:1: companion must not be a symlink")
            elif not issue.is_file():
                errors.append(f"{bundle}:1: orphan companion has no sibling {issue.name}")
            else:
                errors.extend(validate_companion(issue, bundle, is_closed))
    companions = {bundle.resolve() for location, _closed in locations for bundle in location.iterdir() if bundle.is_dir() and not bundle.is_symlink() and (location / f"{bundle.name}.md").is_file()}
    containers = {location.resolve() for location, _closed in locations}

    def inside_companion(path: Path) -> bool:
        resolved = path.resolve()
        return any(resolved == companion or companion in resolved.parents for companion in companions)

    for directory, subdirs, names in os.walk(root, followlinks=False):
        parent = Path(directory)
        if inside_companion(parent):
            subdirs[:] = []
            continue
        subdirs[:] = [name for name in subdirs if name not in {".direnv", "target", "node_modules", "__pycache__"} and not (parent / name).is_symlink() and not (parent == root and re.fullmatch(r"\d{4}-\d{2}", name)) and not inside_companion(parent / name)]
        for name in names:
            is_note = NOTE_RE.fullmatch(name) is not None
            if not (PROMPT_RE.fullmatch(name) or RESPONSE_RE.fullmatch(name) or RECORD_RE.fullmatch(name) or ASSIGN_INPUT_RE.fullmatch(name) or ASSIGN_OUTPUT_RE.fullmatch(name) or is_note):
                continue
            if parent.resolve() in companions or (is_note and parent.resolve() in containers):
                continue
            errors.append(f"{parent / name}:1: transcript, item note, task record or assignment is outside an issue companion directory")
    return errors


def validate_repository(repo: Path) -> list[str]:
    root = repo / "doc/issues"
    if root.is_symlink() or not root.is_dir() or ((root / "open").exists() and not (root / "open").is_dir()):
        return [f"{root}:1: invalid issue root or open container"]
    if (root / "open").is_symlink() or (root / "closed").is_symlink():
        return [f"{root}:1: issue containers must not be symlinks"]
    return validate_issue_root(root)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validation is always read-only")
    parser.add_argument("repository", nargs="?", default=".", type=Path)
    args = parser.parse_args(argv)
    errors = validate_repository(args.repository.resolve())
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("ok: current issue navigators, companions and transcripts (doc/issues)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
