"""Governed source register for the extended-learning resource corpus.

This register is deliberately separate from ``data/manifest.json``. It records
source identity, hash, potential role, audience confidence, rights/approval
state, extraction/visual-review status, and coverage so that reviewers can
approve sources without silently ingesting them.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from bioglow.manifest import classify, sha256_file

SCHEMA_VERSION = "1.0"
REGISTER_ID = "extended-learning-resources"
SOURCE_ROOT = "docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources"
AUDIENCES = frozenset({"coach", "learner", "mixed", "caregiver"})
CONFIDENCES = frozenset({"low", "medium", "high", "unknown"})
TEXT_EXTRACTION_STATUSES = frozenset(
    {"complete", "partial", "not_extracted", "unknown"}
)
OCR_STATUSES = frozenset(
    {"not_run", "complete", "partial", "failed", "not_applicable"}
)
IMAGE_LAYER_STATUSES = frozenset(
    {"not_extracted", "extracted", "partial", "failed", "not_applicable"}
)
SAFETY_STATES = frozenset(
    {"owner_confirmed_child_safe", "needs_review", "not_reviewed"}
)
OWNER_APPROVAL = {
    "reviewer": "owner",
    "date": "2026-12-05",
    "scope": "all 57 Extended-Learning-Resources sources",
    "statement": (
        "Owner confirms permitted use and that the sources meet the child "
        "safety standard. Content, audience, and semantic review remain pending."
    ),
}
SOURCE_FORMATS = frozenset({"pdf", "pptx", "xlsx"})
SOURCE_SCHEMA_VERSIONS = frozenset({"1.0", "1.1"})
SOURCE_FAMILY_TYPES = frozenset({"web", "api"})
SOURCE_FAMILY_KINDS = frozenset({"link", "supplemental"})
SOURCE_AUTHORITY_ROLES = frozenset({"supplemental"})
RIGHTS_STATES = frozenset({"approved", "pending", "not_permitted", "unknown"})
RIGHTS_BASES = frozenset(
    {
        "open_license",
        "free_access",
        "official_program",
        "api_terms",
        "permission",
        "unknown",
    }
)
REDISTRIBUTION_STATES = frozenset(
    {"allowed", "allowed_with_conditions", "not_allowed", "unknown"}
)
ADAPTATION_STATES = frozenset(
    {"allowed", "allowed_with_conditions", "permission_required", "unknown"}
)
APPROVAL_STATES = frozenset(
    {"candidate", "approved_for_processing", "approved", "retired"}
)
SOURCE_REVIEW_STATES = frozenset({"needs_review", "reviewed", "unknown"})
SNAPSHOT_STORAGE_MODES = frozenset(
    {"metadata_only", "private_cache", "tracked"}
)
HASH_RE = re.compile(r"^[0-9a-f]{64}$")

# T-063 records pre-processing governance state. T-068 (extraction) and T-069
# (visual descriptions) are the authoritative processing outcomes. Keeping both
# explicit prevents the register's untouched `not_run`/`not_extracted` fields
# from being mistaken for current processing results.
PROCESSING_OUTCOMES = {
    "register_statuses_are_pre_processing": True,
    "extraction_artifact": "data/ontology/extended-learning-extraction.json",
    "visual_descriptions_artifact": (
        "data/ontology/extended-learning-visual-descriptions.json"
    ),
    "authority": (
        "Processing outcomes are recorded in the extraction and "
        "visual-description artifacts; those artifacts supersede the "
        "register's ocr_status and image_layer_status fields, which retain "
        "the pre-processing governance snapshot."
    ),
}

RELATED_GROUPS = (
    ("ELR-034", "ELR-056"),
    ("ELR-050", "ELR-051", "ELR-031", "ELR-054", "ELR-055"),
    (
        "ELR-043",
        "ELR-048",
        "ELR-054",
        "ELR-029",
        "ELR-045",
        "ELR-046",
        "ELR-047",
        "ELR-049",
        "ELR-036",
        "ELR-037",
        "ELR-038",
        "ELR-044",
    ),
    tuple(f"ELR-{number:03d}" for number in range(19, 29)),
    ("ELR-002", "ELR-018"),
    ("ELR-003", "ELR-004", "ELR-005"),
    ("ELR-006", "ELR-007"),
    ("ELR-008", "ELR-009"),
    ("ELR-010", "ELR-011"),
    ("ELR-012", "ELR-013"),
    ("ELR-014", "ELR-015", "ELR-016"),
)


class SourceRegisterError(ValueError):
    """Raised when a governed source register fails validation."""


@dataclass(frozen=True)
class RegisterAudience:
    declared: str | None
    inferred: str
    confidence: str
    review_state: str


@dataclass(frozen=True)
class RegisteredSource:
    source_id: str
    path: str
    sha256: str
    size: int
    format: str
    kind: str
    counts: dict[str, Any]
    aliases: tuple[str, ...]
    duplicate_of: str | None
    related_to: tuple[str, ...]
    audience: RegisterAudience
    authority: str
    source_role: str
    rights_state: str
    approval_state: str
    provenance_state: str
    safety_state: str
    approval_evidence: dict[str, Any]
    extraction_method: str
    text_extraction_status: str
    ocr_status: str
    image_layer_status: str
    visual_review_status: str
    meaningful_unit_count: int
    grouped_variant_count: int
    coverage_status: str
    residual_scope: dict[str, Any]
    disposition: str
    disposition_rationale: str
    review_state: str


@dataclass(frozen=True)
class SourceFamily:
    source_id: str
    title: str
    publisher: str
    canonical_url: str
    source_type: str
    source_kind: str
    authority_role: str
    rights_state: str
    rights_basis: str
    license_id: str | None
    attribution: str | None
    redistribution: str
    adaptation: str
    approval_state: str
    review_state: str
    audience: RegisterAudience
    scope: tuple[str, ...]
    snapshot_ids: tuple[str, ...]
    related_sources: tuple[str, ...]


@dataclass(frozen=True)
class Snapshot:
    snapshot_id: str
    source_id: str
    url: str
    retrieved_at: str
    http_status: int
    media_type: str
    content_hash: str
    storage: str
    rights_state: str
    approval_state: str
    review_state: str
    locator: dict[str, Any]


@dataclass(frozen=True)
class SourceRegister:
    schema_version: str
    register_id: str
    scope: str
    manifest_policy: dict[str, Any]
    sources: tuple[RegisteredSource, ...]
    summary: dict[str, Any]
    processing_outcomes: dict[str, Any]
    source_families: tuple[SourceFamily, ...] = ()
    snapshots: tuple[Snapshot, ...] = ()


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _safe_relative_path(path: str) -> bool:
    if not path or path.startswith(("/", "\\")):
        return False
    if re.match(r"^[A-Za-z]:", path):
        return False
    parsed = urlparse(path)
    if parsed.scheme:
        return False
    return ".." not in Path(path).parts


def _audience(raw: Any, source_id: str, problems: list[str]) -> RegisterAudience:
    data = _as_dict(raw)
    declared = data.get("declared")
    if declared == "unknown":
        declared = None
    if declared is not None and declared not in AUDIENCES:
        problems.append(f"source {source_id!r}: invalid audience {declared!r}")
    confidence = str(data.get("confidence", ""))
    if confidence not in CONFIDENCES:
        problems.append(
            f"source {source_id!r}: invalid audience confidence {confidence!r}"
        )
    inferred = str(data.get("inferred", ""))
    review_state = str(data.get("review_state", ""))
    if not inferred:
        problems.append(f"source {source_id!r}: missing inferred audience")
    if not review_state:
        problems.append(f"source {source_id!r}: missing audience review_state")
    return RegisterAudience(
        declared=declared if declared is None else str(declared),
        inferred=inferred,
        confidence=confidence,
        review_state=review_state,
    )


def _source(raw: dict[str, Any], problems: list[str]) -> RegisteredSource:
    source_id = str(raw.get("source_id", ""))
    if not source_id:
        problems.append("source: missing source_id")
    if raw.get("snapshot_ids"):
        problems.append(
            f"source {source_id!r}: local source must not declare snapshot_ids"
        )
    if raw.get("canonical_url"):
        problems.append(
            f"source {source_id!r}: local source must not declare canonical_url"
        )
    path = str(raw.get("path", ""))
    if not _safe_relative_path(path):
        problems.append(f"source {source_id!r}: unsafe path {path!r}")
    digest = str(raw.get("sha256", ""))
    if not HASH_RE.match(digest):
        problems.append(f"source {source_id!r}: invalid sha256")
    size = raw.get("size")
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        problems.append(f"source {source_id!r}: invalid size")
    source_format = str(raw.get("format", ""))
    if source_format not in SOURCE_FORMATS:
        problems.append(f"source {source_id!r}: invalid format {source_format!r}")
    aliases = tuple(str(alias) for alias in _as_list(raw.get("aliases")))
    for alias in aliases:
        if not _safe_relative_path(alias):
            problems.append(f"source {source_id!r}: unsafe alias {alias!r}")
    duplicate_of = raw.get("duplicate_of")
    if duplicate_of is not None:
        duplicate_of = str(duplicate_of)
    related_to = tuple(str(item) for item in _as_list(raw.get("related_to")))
    text_extraction_status = str(raw.get("text_extraction_status", ""))
    if text_extraction_status not in TEXT_EXTRACTION_STATUSES:
        problems.append(
            f"source {source_id!r}: invalid text extraction status "
            f"{text_extraction_status!r}"
        )
    ocr_status = str(raw.get("ocr_status", ""))
    if ocr_status not in OCR_STATUSES:
        problems.append(
            f"source {source_id!r}: invalid OCR status {ocr_status!r}"
        )
    image_layer_status = str(raw.get("image_layer_status", ""))
    if image_layer_status not in IMAGE_LAYER_STATUSES:
        problems.append(
            f"source {source_id!r}: invalid image-layer status "
            f"{image_layer_status!r}"
        )
    meaningful = raw.get("meaningful_unit_count")
    grouped = raw.get("grouped_variant_count")
    for label, value in (
        ("meaningful_unit_count", meaningful),
        ("grouped_variant_count", grouped),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            problems.append(f"source {source_id!r}: invalid {label}")
    approval_state = str(raw.get("approval_state", ""))
    review_state = str(raw.get("review_state", ""))
    rights_state = str(raw.get("rights_state", ""))
    safety_state = str(raw.get("safety_state", ""))
    approval_evidence = _as_dict(raw.get("approval_evidence"))
    if safety_state not in SAFETY_STATES:
        problems.append(
            f"source {source_id!r}: invalid safety_state {safety_state!r}"
        )
    if approval_state == "approved" and review_state != "reviewed":
        problems.append(
            f"source {source_id!r}: approved source must have reviewed state"
        )
    if rights_state == "approved" and not approval_evidence:
        problems.append(
            f"source {source_id!r}: rights approval requires evidence"
        )
    if approval_state == "approved_for_processing" and rights_state != "approved":
        problems.append(
            f"source {source_id!r}: processing approval requires rights approval"
        )
    return RegisteredSource(
        source_id=source_id,
        path=path,
        sha256=digest,
        size=size if isinstance(size, int) else 0,
        format=source_format,
        kind=str(raw.get("kind", "")),
        counts=_as_dict(raw.get("counts")),
        aliases=aliases,
        duplicate_of=duplicate_of,
        related_to=related_to,
        audience=_audience(raw.get("audience"), source_id, problems),
        authority=str(raw.get("authority", "")),
        source_role=str(raw.get("source_role", "")),
        rights_state=str(raw.get("rights_state", "")),
        approval_state=approval_state,
        provenance_state=str(raw.get("provenance_state", "")),
        safety_state=safety_state,
        approval_evidence=approval_evidence,
        extraction_method=str(raw.get("extraction_method", "")),
        text_extraction_status=text_extraction_status,
        ocr_status=ocr_status,
        image_layer_status=image_layer_status,
        visual_review_status=str(raw.get("visual_review_status", "")),
        meaningful_unit_count=meaningful if isinstance(meaningful, int) else 0,
        grouped_variant_count=grouped if isinstance(grouped, int) else 0,
        coverage_status=str(raw.get("coverage_status", "")),
        residual_scope=_as_dict(raw.get("residual_scope")),
        disposition=str(raw.get("disposition", "")),
        disposition_rationale=str(raw.get("disposition_rationale", "")),
        review_state=review_state,
    )


def _safe_https_url(url: str, *, canonical: bool) -> bool:
    if not url:
        return False
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    if parsed.fragment:
        return False
    if canonical and parsed.query:
        return False
    return ".." not in Path(parsed.path).parts


def _source_family(
    raw: dict[str, Any], problems: list[str]
) -> SourceFamily:
    source_id = str(raw.get("source_id", ""))
    title = str(raw.get("title", ""))
    publisher = str(raw.get("publisher", ""))
    canonical_url = str(raw.get("canonical_url", ""))
    source_type = str(raw.get("source_type", ""))
    source_kind = str(raw.get("source_kind", ""))
    authority_role = str(raw.get("authority_role", ""))
    rights_state = str(raw.get("rights_state", ""))
    rights_basis = str(raw.get("rights_basis", ""))
    redistribution = str(raw.get("redistribution", ""))
    adaptation = str(raw.get("adaptation", ""))
    approval_state = str(raw.get("approval_state", ""))
    review_state = str(raw.get("review_state", ""))
    if not source_id:
        problems.append("source family: missing source_id")
    if not title:
        problems.append(f"source family {source_id!r}: missing title")
    if not publisher:
        problems.append(f"source family {source_id!r}: missing publisher")
    if raw.get("path"):
        problems.append(
            f"source family {source_id!r}: web source must not declare a path"
        )
    if not _safe_https_url(canonical_url, canonical=True):
        problems.append(
            f"source family {source_id!r}: unsafe canonical_url "
            f"{canonical_url!r}"
        )
    for label, value, allowed in (
        ("source_type", source_type, SOURCE_FAMILY_TYPES),
        ("source_kind", source_kind, SOURCE_FAMILY_KINDS),
        ("authority_role", authority_role, SOURCE_AUTHORITY_ROLES),
        ("rights_state", rights_state, RIGHTS_STATES),
        ("rights_basis", rights_basis, RIGHTS_BASES),
        ("redistribution", redistribution, REDISTRIBUTION_STATES),
        ("adaptation", adaptation, ADAPTATION_STATES),
        ("approval_state", approval_state, APPROVAL_STATES),
        ("review_state", review_state, SOURCE_REVIEW_STATES),
    ):
        if value not in allowed:
            problems.append(
                f"source family {source_id!r}: invalid {label} {value!r}"
            )
    return SourceFamily(
        source_id=source_id,
        title=str(raw.get("title", "")),
        publisher=str(raw.get("publisher", "")),
        canonical_url=canonical_url,
        source_type=str(raw.get("source_type", "")),
        source_kind=str(raw.get("source_kind", "")),
        authority_role=str(raw.get("authority_role", "")),
        rights_state=str(raw.get("rights_state", "")),
        rights_basis=str(raw.get("rights_basis", "")),
        license_id=(
            str(raw["license_id"]) if raw.get("license_id") is not None else None
        ),
        attribution=(
            str(raw["attribution"]) if raw.get("attribution") is not None else None
        ),
        redistribution=str(raw.get("redistribution", "")),
        adaptation=str(raw.get("adaptation", "")),
        approval_state=str(raw.get("approval_state", "")),
        review_state=str(raw.get("review_state", "")),
        audience=_audience(raw.get("audience"), source_id, problems),
        scope=tuple(str(item) for item in _as_list(raw.get("scope"))),
        snapshot_ids=tuple(
            str(item) for item in _as_list(raw.get("snapshot_ids"))
        ),
        related_sources=tuple(
            str(item) for item in _as_list(raw.get("related_sources"))
        ),
    )


def _safe_utc_timestamp(value: str) -> bool:
    if not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.utcoffset() == timedelta(0)


def _snapshot(raw: dict[str, Any], problems: list[str]) -> Snapshot:
    snapshot_id = str(raw.get("snapshot_id", ""))
    source_id = str(raw.get("source_id", ""))
    url = str(raw.get("url", ""))
    retrieved_at = str(raw.get("retrieved_at", ""))
    media_type = str(raw.get("media_type", ""))
    content_hash = str(raw.get("content_hash", ""))
    storage = str(raw.get("storage", ""))
    rights_state = str(raw.get("rights_state", ""))
    approval_state = str(raw.get("approval_state", ""))
    review_state = str(raw.get("review_state", ""))
    http_status_raw = raw.get("http_status")
    http_status = (
        http_status_raw
        if isinstance(http_status_raw, int)
        and not isinstance(http_status_raw, bool)
        else 0
    )
    if not snapshot_id:
        problems.append("snapshot: missing snapshot_id")
    if not source_id:
        problems.append(f"snapshot {snapshot_id!r}: missing source_id")
    if not _safe_https_url(url, canonical=False):
        problems.append(f"snapshot {snapshot_id!r}: unsafe url {url!r}")
    if not _safe_utc_timestamp(retrieved_at):
        problems.append(
            f"snapshot {snapshot_id!r}: invalid retrieved_at {retrieved_at!r}"
        )
    if not 100 <= http_status <= 599:
        problems.append(
            f"snapshot {snapshot_id!r}: invalid http_status {http_status!r}"
        )
    if not media_type:
        problems.append(f"snapshot {snapshot_id!r}: missing media_type")
    if not HASH_RE.match(content_hash):
        problems.append(f"snapshot {snapshot_id!r}: invalid content_hash")
    for label, value, allowed in (
        ("storage", storage, SNAPSHOT_STORAGE_MODES),
        ("rights_state", rights_state, RIGHTS_STATES),
        ("approval_state", approval_state, APPROVAL_STATES),
        ("review_state", review_state, SOURCE_REVIEW_STATES),
    ):
        if value not in allowed:
            problems.append(
                f"snapshot {snapshot_id!r}: invalid {label} {value!r}"
            )
    return Snapshot(
        snapshot_id=snapshot_id,
        source_id=source_id,
        url=url,
        retrieved_at=retrieved_at,
        http_status=http_status,
        media_type=media_type,
        content_hash=content_hash,
        storage=storage,
        rights_state=rights_state,
        approval_state=approval_state,
        review_state=review_state,
        locator=_as_dict(raw.get("locator")),
    )


def _summary(
    sources: tuple[RegisteredSource, ...],
    source_families: tuple[SourceFamily, ...] = (),
    snapshots: tuple[Snapshot, ...] = (),
) -> dict[str, Any]:
    by_format: dict[str, int] = {}
    for source in sources:
        by_format[source.format] = by_format.get(source.format, 0) + 1
    summary: dict[str, Any] = {
        "total_sources": len(sources),
        "formats": dict(sorted(by_format.items())),
        "approved_sources": sum(
            1 for source in sources if source.approval_state == "approved"
        ),
        "rights_pending_sources": sum(
            1
            for source in sources
            if source.rights_state != "approved"
        ),
        "rights_approved_sources": sum(
            1 for source in sources if source.rights_state == "approved"
        ),
        "processing_approved_sources": sum(
            1
            for source in sources
            if source.approval_state == "approved_for_processing"
        ),
        "safety_confirmed_sources": sum(
            1
            for source in sources
            if source.safety_state == "owner_confirmed_child_safe"
        ),
        "visual_review_incomplete_sources": sum(
            1
            for source in sources
            if "not_visually_reviewed" in source.visual_review_status
            or source.visual_review_status in {"unreviewed", "unknown"}
        ),
        "ocr_not_run_sources": sum(
            1 for source in sources if source.ocr_status == "not_run"
        ),
        "image_layers_not_extracted_sources": sum(
            1
            for source in sources
            if source.image_layer_status == "not_extracted"
        ),
        "meaningful_unit_count": sum(
            source.meaningful_unit_count for source in sources
        ),
        "grouped_variant_count": sum(
            source.grouped_variant_count for source in sources
        ),
        "related_groups": sum(1 for _ in RELATED_GROUPS),
        "residual_source_gaps": sum(
            1 for source in sources if source.residual_scope
        ),
    }
    if source_families or snapshots:
        summary.update(
            {
                "total_source_families": len(source_families),
                "total_snapshots": len(snapshots),
                "snapshots_by_storage": dict(
                    sorted(
                        {
                            storage: sum(
                                1
                                for snapshot in snapshots
                                if snapshot.storage == storage
                            )
                            for storage in {
                                snapshot.storage for snapshot in snapshots
                            }
                        }.items()
                    )
                ),
            }
        )
    return summary


def load_source_register(path: Path) -> SourceRegister:
    """Load and validate a governed source register."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise SourceRegisterError("Source register must contain a JSON object.")
    problems: list[str] = []
    schema_version = str(raw.get("schema_version", ""))
    register_id = str(raw.get("register_id", ""))
    scope = str(raw.get("scope", ""))
    if not schema_version:
        problems.append("missing schema_version")
    if not register_id:
        problems.append("missing register_id")
    if not scope:
        problems.append("missing scope")
    policy = _as_dict(raw.get("manifest_policy"))
    if policy.get("mutates_manifest") is not False:
        problems.append("manifest_policy.mutates_manifest must be false")
    if str(policy.get("source_approval", "")).casefold() in {"approved", "granted"}:
        problems.append("manifest_policy.source_approval must not grant approval")

    source_dicts = _as_list(raw.get("sources"))
    family_dicts = _as_list(raw.get("source_families"))
    snapshot_dicts = _as_list(raw.get("snapshots"))
    if not source_dicts and not family_dicts:
        problems.append("missing sources or source_families")
    sources = tuple(
        _source(_as_dict(item), problems) for item in source_dicts
    )
    source_families = tuple(
        _source_family(_as_dict(item), problems) for item in family_dicts
    )
    snapshots = tuple(
        _snapshot(_as_dict(item), problems) for item in snapshot_dicts
    )
    if schema_version not in SOURCE_SCHEMA_VERSIONS:
        problems.append(f"unsupported schema_version {schema_version!r}")
    if schema_version == "1.0" and (source_families or snapshots):
        problems.append(
            "source_families and snapshots require schema_version 1.1"
        )
    family_ids = [family.source_id for family in source_families]
    snapshot_ids = [snapshot.snapshot_id for snapshot in snapshots]
    for label, values in (
        ("source family source_id", family_ids),
        ("snapshot_id", snapshot_ids),
    ):
        seen: set[str] = set()
        for value in values:
            if value in seen:
                problems.append(f"duplicate {label} {value!r}")
            seen.add(value)
    families_by_id = {
        family.source_id: family for family in source_families
    }
    snapshots_by_id = {
        snapshot.snapshot_id: snapshot for snapshot in snapshots
    }
    for family in source_families:
        for snapshot_id in family.snapshot_ids:
            snapshot = snapshots_by_id.get(snapshot_id)
            if snapshot is None:
                problems.append(
                    f"source family {family.source_id!r}: dangling "
                    f"snapshot_id {snapshot_id!r}"
                )
            elif snapshot.source_id != family.source_id:
                problems.append(
                    f"source family {family.source_id!r}: snapshot "
                    f"{snapshot_id!r} belongs to {snapshot.source_id!r}"
                )
        for related in family.related_sources:
            if related not in families_by_id:
                problems.append(
                    f"source family {family.source_id!r}: dangling "
                    f"related_source {related!r}"
                )
        actual_snapshots = {
            snapshot.snapshot_id
            for snapshot in snapshots
            if snapshot.source_id == family.source_id
        }
        if actual_snapshots != set(family.snapshot_ids):
            problems.append(
                f"source family {family.source_id!r}: snapshot_ids do not "
                "match its snapshots"
            )
    for snapshot in snapshots:
        snapshot_family = families_by_id.get(snapshot.source_id)
        if snapshot_family is None:
            problems.append(
                f"snapshot {snapshot.snapshot_id!r}: unknown source_id "
                f"{snapshot.source_id!r}"
            )
            continue
        if snapshot.storage == "tracked":
            if snapshot_family.rights_basis != "open_license":
                problems.append(
                    f"snapshot {snapshot.snapshot_id!r}: tracked storage "
                    "requires an open-licence source"
                )
            if snapshot_family.redistribution not in {
                "allowed",
                "allowed_with_conditions",
            }:
                problems.append(
                    f"snapshot {snapshot.snapshot_id!r}: tracked storage "
                    "requires redistribution permission"
                )
    ids = [source.source_id for source in sources]
    seen_ids: set[str] = set()
    for source_id in ids:
        if source_id in seen_ids:
            problems.append(f"duplicate source_id {source_id!r}")
        seen_ids.add(source_id)
    id_set = set(ids)
    by_id = {source.source_id: source for source in sources}
    by_hash: dict[str, str] = {}
    for source in sources:
        if source.duplicate_of is not None and source.duplicate_of not in id_set:
            problems.append(
                f"source {source.source_id!r}: dangling duplicate_of "
                f"{source.duplicate_of!r}"
            )
        for related in source.related_to:
            if related not in id_set:
                problems.append(
                    f"source {source.source_id!r}: dangling related_to "
                    f"{related!r}"
                )
            elif related != source.source_id:
                back = by_id[related].related_to
                if source.source_id not in back:
                    problems.append(
                        f"source {source.source_id!r}: related_to {related!r} "
                        "is not symmetric"
                    )
        if source.sha256 in by_hash:
            canonical = by_hash[source.sha256]
            if source.duplicate_of != canonical:
                problems.append(
                    f"source {source.source_id!r}: duplicate hash without "
                    f"duplicate_of {canonical!r}"
                )
            if source.path not in by_id[canonical].aliases:
                problems.append(
                    f"source {source.source_id!r}: duplicate path missing from "
                    f"canonical aliases"
                )
        else:
            by_hash[source.sha256] = source.source_id
            if source.duplicate_of is not None:
                problems.append(
                    f"source {source.source_id!r}: duplicate_of set on a "
                    "first-seen hash"
                )
        if (
            source.rights_state == "approved"
            and source.approval_state
            not in {"approved", "approved_for_processing"}
        ):
            problems.append(
                f"source {source.source_id!r}: rights approved without a "
                "matching source/processing approval"
            )
    if problems:
        raise SourceRegisterError("; ".join(problems))
    processing_outcomes = (
        _as_dict(raw.get("processing_outcomes")) or dict(PROCESSING_OUTCOMES)
    )
    return SourceRegister(
        schema_version=schema_version,
        register_id=register_id,
        scope=scope,
        manifest_policy=policy,
        sources=tuple(sorted(sources, key=lambda item: item.source_id)),
        summary=_summary(
            sources,
            tuple(sorted(source_families, key=lambda item: item.source_id)),
            tuple(sorted(snapshots, key=lambda item: item.snapshot_id)),
        ),
        processing_outcomes=processing_outcomes,
        source_families=tuple(
            sorted(source_families, key=lambda item: item.source_id)
        ),
        snapshots=tuple(sorted(snapshots, key=lambda item: item.snapshot_id)),
    )


def _related_map() -> dict[str, tuple[str, ...]]:
    related: dict[str, set[str]] = {}
    for group in RELATED_GROUPS:
        for source_id in group:
            related.setdefault(source_id, set()).update(
                other for other in group if other != source_id
            )
    return {key: tuple(sorted(value)) for key, value in related.items()}


def _residual_scope(resource: dict[str, Any]) -> dict[str, Any]:
    coverage = _as_dict(resource.get("semantic_unit_coverage"))
    residual = _as_dict(
        coverage.get("residual_scope_not_individually_unitized")
    )
    return {
        key: value
        for key, value in residual.items()
        if value not in (None, [], {})
    }


def build_source_register(
    root: Path, research_register_path: Path
) -> SourceRegister:
    """Build the governed register from source bytes and research metadata."""
    root = Path(root)
    research = json.loads(
        Path(research_register_path).read_text(encoding="utf-8")
    )
    related = _related_map()
    sources: list[RegisteredSource] = []
    problems: list[str] = []
    hash_to_source: dict[str, str] = {}
    for item in research.get("resources", []):
        if not isinstance(item, dict):
            continue
        source_id = str(item.get("id", ""))
        relative = str(item.get("relative_path", ""))
        file_path = root / relative
        if not file_path.is_file():
            problems.append(f"source {source_id!r}: file not found {relative!r}")
            continue
        actual_hash = sha256_file(file_path)
        expected_hash = str(item.get("sha256", ""))
        if actual_hash != expected_hash:
            problems.append(
                f"source {source_id!r}: file hash no longer matches research"
            )
        canonical = hash_to_source.get(actual_hash)
        duplicate_of = canonical
        if canonical is None:
            hash_to_source[actual_hash] = source_id
        coverage = _as_dict(item.get("semantic_unit_coverage"))
        audience = _as_dict(item.get("audience"))
        declared = audience.get("controlled_value")
        if declared == "unknown":
            declared = None
        disposition = _as_dict(item.get("disposition"))
        visual = _as_dict(item.get("visual_review"))
        sources.append(
            RegisteredSource(
                source_id=source_id,
                path=relative,
                sha256=actual_hash,
                size=file_path.stat().st_size,
                format=str(item.get("format", "")),
                kind=classify(file_path),
                counts=_as_dict(item.get("counts")),
                aliases=(),
                duplicate_of=duplicate_of,
                related_to=related.get(source_id, ()),
                audience=RegisterAudience(
                    declared=declared,
                    inferred=str(audience.get("inferred_audience", "unknown")),
                    confidence=str(audience.get("confidence", "unknown")),
                    review_state=str(
                        audience.get("review_state", "inferred_needs_owner_review")
                    ),
                ),
                authority=str(
                    _as_dict(item.get("authority_source_role")).get("authority", "")
                ),
                source_role=str(
                    _as_dict(item.get("authority_source_role")).get("source_role", "")
                ),
                rights_state="approved",
                approval_state="approved_for_processing",
                provenance_state="owner_approved",
                safety_state="owner_confirmed_child_safe",
                approval_evidence=dict(OWNER_APPROVAL),
                extraction_method=str(item.get("extraction_method", "unknown")),
                text_extraction_status=(
                    "complete"
                    if coverage.get("meaningful_unit_count")
                    else "unknown"
                ),
                ocr_status="not_run",
                image_layer_status="not_extracted",
                visual_review_status=str(
                    visual.get("status", "not_visually_reviewed")
                ),
                meaningful_unit_count=int(
                    coverage.get("meaningful_unit_count") or 0
                ),
                grouped_variant_count=int(
                    coverage.get("grouped_variant_count") or 0
                ),
                coverage_status=str(
                    coverage.get(
                        "coverage_status",
                        "explicit_residuals_and_review_states",
                    )
                ),
                residual_scope=_residual_scope(item),
                disposition=str(disposition.get("status", "needs_review")),
                disposition_rationale=str(disposition.get("rationale", "")),
                review_state="needs_review",
            )
        )
    if problems:
        raise SourceRegisterError("; ".join(problems))
    if len(sources) != len(research.get("resources", [])):
        raise SourceRegisterError(
            "not all research resources were included in the register"
        )
    # Canonical hash records gain aliases for duplicate paths.
    canonical_paths: dict[str, list[str]] = {}
    for source in sources:
        if source.duplicate_of is not None:
            canonical_paths.setdefault(source.duplicate_of, []).append(source.path)
    updated: list[RegisteredSource] = []
    for source in sources:
        aliases = tuple(canonical_paths.get(source.source_id, ()))
        updated.append(replace(source, aliases=aliases))
    sources = updated
    return SourceRegister(
        schema_version=SCHEMA_VERSION,
        register_id=REGISTER_ID,
        scope=SOURCE_ROOT,
        manifest_policy={
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        sources=tuple(sorted(sources, key=lambda item: item.source_id)),
        summary=_summary(tuple(sources)),
        processing_outcomes=dict(PROCESSING_OUTCOMES),
    )


def register_to_dict(register: SourceRegister) -> dict[str, Any]:
    data: dict[str, Any] = {
        "schema_version": register.schema_version,
        "register_id": register.register_id,
        "scope": register.scope,
        "manifest_policy": register.manifest_policy,
        "sources": [asdict(source) for source in register.sources],
        "summary": register.summary,
        "processing_outcomes": register.processing_outcomes,
    }
    if (
        register.source_families
        or register.snapshots
        or register.schema_version not in {"1.0", ""}
    ):
        data["source_families"] = [
            asdict(family) for family in register.source_families
        ]
        data["snapshots"] = [asdict(snapshot) for snapshot in register.snapshots]
    return data


def write_source_register(register: SourceRegister, path: Path) -> None:
    """Write the governed register deterministically without timestamps."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            register_to_dict(register),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
