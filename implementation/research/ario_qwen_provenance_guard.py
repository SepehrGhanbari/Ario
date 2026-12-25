"""Fail-closed structural provenance checks for memory-backed Qwen replies.

This validates citation shape and source inventory, not semantic entailment. It cannot
prove that every sentence derived from memory has been cited; that remains a
separate review requirement.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


FAST_MEMORY_ISSUE_ONLY_MARKER = "[ARIO_FAST_MEMORY_ISSUE_ONLY]"
FAST_MEMORY_ABLATION_ON_MARKER = "[ARIO_FAST_MEMORY_ABLATION_ON]"
FAST_MEMORY_ABLATION_OFF_MARKER = "[ARIO_FAST_MEMORY_ABLATION_OFF]"

_REQUIRED_HEADINGS = (
    "منابع حافظه و ادعاهای صریح",
    "استنباط مستقل",
    "نقد و محدودیت‌ها",
    "مجهولات (UNKNOWN)",
)
_EXPLICIT_SOURCE_RE = re.compile(
    r"(?m)^\\[QWEN comment_id=([1-9][0-9]*) "
    r"epistemic_status=([A-Z][A-Z0-9_]*)[^\\]]*\\]"
)
_RECALLED_EVENT_RE = re.compile(
    r"(?m)^### Recalled dialogue event · comment ([1-9][0-9]*) · "
    r"(OWNER / EXTERNAL_TESTIMONY|QWEN / INTERNAL_HYPOTHESIS)\\s*$"
)
_CITATION_RE = re.compile(
    r"\\[source: comment_id=([1-9][0-9]*); "
    r"epistemic_status=([A-Z][A-Z0-9_]*)\\]"
)
_SOURCE_ENTRY_RE = re.compile(
    r"(?m)^\\s*[-*]\\s+"
    r"\\[source: comment_id=([1-9][0-9]*); "
    r"epistemic_status=([A-Z][A-Z0-9_]*)\\] "
    r"(USED|NOT_USED):\\s*([^\\n]+)\\s*$"
)
_RAW_COMMENT_ID_RE = re.compile(r"comment_id\\s*=\\s*([1-9][0-9]*)")


@dataclass(frozen=True)
class MemorySource:
    comment_id: int
    epistemic_status: str


@dataclass(frozen=True)
class ProvenanceValidation:
    valid: bool
    errors: tuple[str, ...]
    sources: tuple[MemorySource, ...]


def memory_guard_required(prompt: str) -> bool:
    """Guard only the two opt-in memory research routes; keep ordinary Qwen untouched."""
    has_on = FAST_MEMORY_ABLATION_ON_MARKER in prompt
    has_off = FAST_MEMORY_ABLATION_OFF_MARKER in prompt
    if has_off and not has_on:
        return False
    return has_on or FAST_MEMORY_ISSUE_ONLY_MARKER in prompt


def _collect_sources(prompt: str, cognitive_context: str) -> tuple[dict[int, str], list[str]]:
    sources: dict[int, str] = {}
    errors: list[str] = []

    for match in _EXPLICIT_SOURCE_RE.finditer(prompt):
        comment_id = int(match.group(1))
        status = match.group(2)
        # An explicit record status is the narrowest status supplied for this
        # handoff. If the same event is also in cognitive memory, retain this
        # explicit status rather than silently replacing it with a role label.
        sources.setdefault(comment_id, status)

    if "[QWEN comment_id=" in prompt and not sources:
        errors.append("HOLD_MEMORY_RECORD_HEADER_MALFORMED")

    if FAST_MEMORY_ISSUE_ONLY_MARKER in prompt:
        role_status = {
            "OWNER / EXTERNAL_TESTIMONY": "EXTERNAL_TESTIMONY",
            "QWEN / INTERNAL_HYPOTHESIS": "INTERNAL_HYPOTHESIS",
        }
        for match in _RECALLED_EVENT_RE.finditer(cognitive_context):
            comment_id = int(match.group(1))
            sources.setdefault(comment_id, role_status[match.group(2)])

    return sources, errors


def validate_memory_response(
    response: str,
    prompt: str,
    cognitive_context: str = "",
) -> ProvenanceValidation:
    """Validate required sections, complete source inventory, and exact status labels.

    This is a structural gate only. It does not assess whether a paraphrase is
    entailed by its cited record or detect uncited semantic dependence.
    """
    source_map, errors = _collect_sources(prompt, cognitive_context)
    sources = tuple(
        MemorySource(comment_id, status)
        for comment_id, status in sorted(source_map.items())
    )
    if not sources:
        errors.append("HOLD_MEMORY_SOURCES_MISSING")

    if not isinstance(response, str) or not response.strip():
        errors.append("HOLD_PROVENANCE_RESPONSE_EMPTY")
        return ProvenanceValidation(False, tuple(dict.fromkeys(errors)), sources)

    heading_matches = list(re.finditer(r"(?m)^##\\s+(.+?)\\s*$", response))
    section_positions: dict[str, list[tuple[int, int]]] = {
        heading: [] for heading in _REQUIRED_HEADINGS
    }
    for index, match in enumerate(heading_matches):
        heading = match.group(1).strip()
        if heading in section_positions:
            end = heading_matches[index + 1].start() if index + 1 < len(heading_matches) else len(response)
            section_positions[heading].append((match.end(), end))

    for heading, positions in section_positions.items():
        if not positions:
            errors.append("HOLD_PROVENANCE_SECTION_MISSING")
        elif len(positions) > 1:
            errors.append("HOLD_PROVENANCE_SECTION_DUPLICATE")
        elif not response[positions[0][0]:positions[0][1]].strip():
            errors.append("HOLD_PROVENANCE_SECTION_EMPTY")

    source_bounds = section_positions[_REQUIRED_HEADINGS[0]]
    inventory: dict[int, tuple[str, str]] = {}
    if len(source_bounds) == 1:
        source_text = response[source_bounds[0][0]:source_bounds[0][1]]
        for match in _SOURCE_ENTRY_RE.finditer(source_text):
            comment_id = int(match.group(1))
            status = match.group(2)
            usage = match.group(3)
            detail = match.group(4).strip()
            if comment_id in inventory:
                errors.append("HOLD_MEMORY_SOURCE_INVENTORY_DUPLICATE")
            inventory[comment_id] = (status, usage)
            if not detail:
                errors.append("HOLD_MEMORY_SOURCE_DESCRIPTION_MISSING")
        if not inventory:
            errors.append("HOLD_MEMORY_SOURCE_INVENTORY_MISSING")

    expected_ids = set(source_map)
    actual_ids = set(inventory)
    if expected_ids != actual_ids:
        errors.append("HOLD_MEMORY_SOURCE_INVENTORY_MISMATCH")

    for comment_id, (status, usage) in inventory.items():
        expected_status = source_map.get(comment_id)
        if expected_status is not None and status != expected_status:
            errors.append("HOLD_MEMORY_SOURCE_STATUS_MISMATCH")
        if comment_id not in expected_ids:
            errors.append("HOLD_UNREGISTERED_SOURCE_CITATION")

    if inventory and not any(usage == "USED" for _, usage in inventory.values()):
        errors.append("HOLD_MEMORY_SOURCE_NOT_USED")

    citation_ranges: list[tuple[int, int]] = []
    for match in _CITATION_RE.finditer(response):
        citation_ranges.append(match.span())
        comment_id = int(match.group(1))
        status = match.group(2)
        expected_status = source_map.get(comment_id)
        if expected_status is None:
            errors.append("HOLD_UNREGISTERED_SOURCE_CITATION")
        elif status != expected_status:
            errors.append("HOLD_MEMORY_SOURCE_STATUS_MISMATCH")

    for raw_match in _RAW_COMMENT_ID_RE.finditer(response):
        if not any(start <= raw_match.start() and raw_match.end() <= end
                   for start, end in citation_ranges):
            errors.append("HOLD_UNQUALIFIED_COMMENT_ID")
            break

    unique_errors = tuple(dict.fromkeys(errors))
    return ProvenanceValidation(not unique_errors, unique_errors, sources)
