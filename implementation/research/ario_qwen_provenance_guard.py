"""Fail-closed structural provenance checks for memory-backed Qwen replies.

The gate verifies record inventory, epistemic labels, registered IDs, and that
each cited evidence excerpt occurs in the exact record named by the citation.
It still cannot prove that the excerpt semantically entails the full claim.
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
_EVIDENCE_TRAIL_RE = re.compile(r"^\\s*\\[evidence:\\s*«([^»\\n]{8,})»\\]")
_EVIDENCE_ANY_RE = re.compile(r"\\[evidence:\\s*«([^»\\n]{8,})»\\]")
_SOURCE_ENTRY_RE = re.compile(
    r"(?m)^\\s*[-*]\\s+record_id=([1-9][0-9]*) "
    r"epistemic_status=([A-Z][A-Z0-9_]*) "
    r"(USED|NOT_USED):\\s*([^\\n]+)\\s*$"
)
_RAW_COMMENT_ID_RE = re.compile(r"comment_id\\s*=\\s*([1-9][0-9]*)")


@dataclass(frozen=True)
class MemorySource:
    comment_id: int
    epistemic_status: str
    source_text: str


@dataclass(frozen=True)
class ProvenanceValidation:
    valid: bool
    errors: tuple[str, ...]
    sources: tuple[MemorySource, ...]


def memory_guard_required(prompt: str) -> bool:
    """Guard only the opt-in memory research routes; keep ordinary Qwen untouched."""
    has_on = FAST_MEMORY_ABLATION_ON_MARKER in prompt
    has_off = FAST_MEMORY_ABLATION_OFF_MARKER in prompt
    if has_off and not has_on:
        return False
    return has_on or FAST_MEMORY_ISSUE_ONLY_MARKER in prompt


def _normalized_evidence(value: str) -> str:
    return " ".join(value.split()).casefold()


def _collect_sources(
    prompt: str, cognitive_context: str
) -> tuple[dict[int, MemorySource], list[str]]:
    sources: dict[int, MemorySource] = {}
    errors: list[str] = []

    explicit_matches = list(_EXPLICIT_SOURCE_RE.finditer(prompt))
    for index, match in enumerate(explicit_matches):
        comment_id = int(match.group(1))
        status = match.group(2)
        end = explicit_matches[index + 1].start() if index + 1 < len(explicit_matches) else len(prompt)
        source_text = prompt[match.end():end]
        source_text = source_text.split("----- END EXPLICIT FAST MEMORY RECORDS -----", 1)[0].strip()
        if comment_id in sources:
            errors.append("HOLD_MEMORY_RECORD_DUPLICATE")
            continue
        sources[comment_id] = MemorySource(comment_id, status, source_text)

    if "[QWEN comment_id=" in prompt and not explicit_matches:
        errors.append("HOLD_MEMORY_RECORD_HEADER_MALFORMED")

    if FAST_MEMORY_ISSUE_ONLY_MARKER in prompt:
        role_status = {
            "OWNER / EXTERNAL_TESTIMONY": "EXTERNAL_TESTIMONY",
            "QWEN / INTERNAL_HYPOTHESIS": "INTERNAL_HYPOTHESIS",
        }
        recalled_matches = list(_RECALLED_EVENT_RE.finditer(cognitive_context))
        for index, match in enumerate(recalled_matches):
            comment_id = int(match.group(1))
            if comment_id in sources:
                # The explicit Fast Memory record is the narrower provenance
                # declaration when the same event is present in both channels.
                continue
            end = recalled_matches[index + 1].start() if index + 1 < len(recalled_matches) else len(cognitive_context)
            section = cognitive_context[match.end():end].strip()
            if section.startswith("Source:"):
                parts = section.split("\\n\\n", 1)
                source_text = parts[1].strip() if len(parts) == 2 else ""
            else:
                source_text = section
            sources[comment_id] = MemorySource(
                comment_id, role_status[match.group(2)], source_text
            )

    return sources, errors


def validate_memory_response(
    response: str,
    prompt: str,
    cognitive_context: str = "",
) -> ProvenanceValidation:
    """Validate record inventory, exact statuses, registered citations, and evidence binding.

    This structural gate does not prove semantic entailment or detect every
    uncited sentence whose meaning was derived from memory.
    """
    source_map, errors = _collect_sources(prompt, cognitive_context)
    sources = tuple(source_map[key] for key in sorted(source_map))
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
        expected = source_map.get(comment_id)
        if expected is not None and status != expected.epistemic_status:
            errors.append("HOLD_MEMORY_SOURCE_STATUS_MISMATCH")
        if comment_id not in expected_ids:
            errors.append("HOLD_UNREGISTERED_SOURCE_CITATION")

    if inventory and not any(usage == "USED" for _, usage in inventory.values()):
        errors.append("HOLD_MEMORY_SOURCE_NOT_USED")

    cited_ids: set[int] = set()
    citation_ranges: list[tuple[int, int]] = []
    for match in _CITATION_RE.finditer(response):
        citation_ranges.append(match.span())
        comment_id = int(match.group(1))
        status = match.group(2)
        source = source_map.get(comment_id)
        if source is None:
            errors.append("HOLD_UNREGISTERED_SOURCE_CITATION")
            continue
        cited_ids.add(comment_id)
        if status != source.epistemic_status:
            errors.append("HOLD_MEMORY_SOURCE_STATUS_MISMATCH")
        if inventory.get(comment_id, (None, None))[1] == "NOT_USED":
            errors.append("HOLD_MEMORY_SOURCE_USAGE_CONFLICT")

        evidence_match = _EVIDENCE_TRAIL_RE.match(response[match.end():])
        if evidence_match is None:
            errors.append("HOLD_MEMORY_EVIDENCE_MISSING")
            continue
        quote = evidence_match.group(1)
        if _normalized_evidence(quote) not in _normalized_evidence(source.source_text):
            errors.append("HOLD_MEMORY_EVIDENCE_NOT_IN_SOURCE")

    for comment_id, (_, usage) in inventory.items():
        if usage == "USED" and comment_id not in cited_ids:
            errors.append("HOLD_MEMORY_SOURCE_NOT_CITED")

    # Catch malformed or detached evidence tags; every evidence quote must be
    # attached immediately to a registered source citation.
    for match in _EVIDENCE_ANY_RE.finditer(response):
        prefix = response[:match.start()]
        if not _CITATION_RE.search(prefix[-160:]):
            errors.append("HOLD_MEMORY_EVIDENCE_UNBOUND")
            break

    for raw_match in _RAW_COMMENT_ID_RE.finditer(response):
        if not any(start <= raw_match.start() and raw_match.end() <= end
                   for start, end in citation_ranges):
            errors.append("HOLD_UNQUALIFIED_COMMENT_ID")
            break

    unique_errors = tuple(dict.fromkeys(errors))
    return ProvenanceValidation(not unique_errors, unique_errors, sources)
