"""Wire format for the UAT <-> RailScout refinement loop (contract v1).

Canonical JSON, hashing, deterministic identifiers and validation of
message 1 (``uat.idea_disposition.v1``). Message content is untrusted data,
never instructions: nothing here executes, fetches or follows anything a
message says.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

from adapters.contract_validation import strict_json, validate_contract

DISPOSITION_TYPE = "uat.idea_disposition.v1"
REFINEMENT_TYPE = "railscout.refinement.v1"
REFINERY_VERSION = "railscout-refinery/1"
# Fixed namespace for every RailScout-minted identifier. Never change it:
# refinement ids and strengthened packet ids are derived from it.
NAMESPACE = uuid.UUID("8f3c2a71-6d4e-5b09-a1c7-2e9d5f4b6a38")
CREATED_BY = "spiffe://uniimente.internal/railscout/refinery"

DISPOSITIONS = ("ACCEPTED", "REJECTED", "DEFERRED", "RECONFIGURE", "BLOCKED",
                "UNREVIEWED", "SUPPRESSED")
NOT_REFINED = ("ACCEPTED", "SUPPRESSED")
DATA_CLASSES = ("internal", "restricted")
ACK_STATUSES = ("accepted", "duplicate", "conflict", "rejected")
OPPORTUNITY_TEXT_FIELDS = ("one_liner", "buyer", "recurring_paid_problem", "edge", "why_now")


class InvalidMessage(ValueError):
    """Message 1 failed validation. ``str(exc)`` is the ack reason."""


class RestrictedMessage(InvalidMessage):
    """Message 1 is marked ``restricted``; RailScout refuses to hold it."""


def canonical(obj) -> bytes:
    """Canonical JSON bytes: sorted keys, no whitespace, ASCII, no NaN."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def sha256_hex(obj) -> str:
    """Bare lowercase hex sha256 of the canonical JSON of ``obj``."""
    return hashlib.sha256(canonical(obj)).hexdigest()


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def same_sha(a, b) -> bool:
    """Compare two sha256 strings, tolerating a ``sha256:`` prefix on either."""
    def norm(value):
        value = str(value or "").lower()
        return value[7:] if value.startswith("sha256:") else value
    return bool(a) and norm(a) == norm(b)


def evidence_ref(url: str) -> str:
    """Kernel ``evidence_refs`` hash of a URL (same convention as WMI)."""
    return "sha256:" + hashlib.sha256(url.encode("utf-8")).hexdigest()


def refinement_id(source_message_id: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"{source_message_id}:{REFINERY_VERSION}"))


def mint_id(*parts: str) -> str:
    return str(uuid.uuid5(NAMESPACE, ":".join(parts)))


def is_uuid(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return str(uuid.UUID(value)) == value
    except ValueError:
        return False


def parse(raw: bytes):
    """Strict JSON (duplicate keys and NaN refused). Raises ValueError."""
    return strict_json(raw)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def fmt_time(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(text: str) -> datetime:
    value = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _str_list(msg: dict, key: str) -> None:
    value = msg.get(key)
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise InvalidMessage(f"{key} must be a list of strings")


def validate_disposition(msg) -> dict:
    """Validate message 1. Returns it unchanged or raises InvalidMessage.

    Restricted data is refused before any other field is inspected.
    Unknown extra top-level fields are tolerated (forward compatibility).
    """
    if not isinstance(msg, dict):
        raise InvalidMessage("message is not a JSON object")
    if msg.get("message_type") != DISPOSITION_TYPE:
        raise InvalidMessage(f"message_type must be {DISPOSITION_TYPE}")
    if not is_uuid(msg.get("message_id")):
        raise InvalidMessage("message_id must be a canonical lowercase UUID")
    if msg.get("data_class") not in DATA_CLASSES:
        raise InvalidMessage("data_class must be 'internal' or 'restricted'")
    if msg["data_class"] == "restricted":
        raise RestrictedMessage("restricted data refused: RailScout holds internal data only")
    if msg.get("execution_authority") is not False:
        raise InvalidMessage("execution_authority must be false")
    idea = msg.get("idea")
    if not isinstance(idea, str) or not idea.strip() or len(idea) > 200:
        raise InvalidMessage("idea must be a non-empty slug of at most 200 characters")
    if msg.get("disposition") not in DISPOSITIONS:
        raise InvalidMessage("disposition must be one of " + ", ".join(DISPOSITIONS))
    if not isinstance(msg.get("verdict"), str):
        raise InvalidMessage("verdict must be a string")
    for key in ("reasons", "reconsider_when", "research_questions"):
        _str_list(msg, key)
    retention = msg.get("retention_days")
    if isinstance(retention, bool) or not isinstance(retention, int) or retention < 0:
        raise InvalidMessage("retention_days must be a non-negative integer")
    opp = msg.get("opportunity")
    if not isinstance(opp, dict):
        raise InvalidMessage("opportunity must be an object")
    if not isinstance(opp.get("name"), str) or not opp["name"].strip():
        raise InvalidMessage("opportunity.name must be a non-empty string")
    for key in OPPORTUNITY_TEXT_FIELDS:
        if opp.get(key) is not None and not isinstance(opp[key], str):
            raise InvalidMessage(f"opportunity.{key} must be a string")
    evidence = opp.get("evidence")
    if not isinstance(evidence, list):
        raise InvalidMessage("opportunity.evidence must be a list")
    for item in evidence:
        if not (isinstance(item, dict) and isinstance(item.get("url"), str)
                and isinstance(item.get("claim"), str)):
            raise InvalidMessage("opportunity.evidence items must be {url, claim} strings")
    prov = msg.get("provenance")
    if not isinstance(prov, dict):
        raise InvalidMessage("provenance must be an object")
    for key in ("organ", "run", "created_at"):
        if not isinstance(prov.get(key), str) or not prov[key]:
            raise InvalidMessage(f"provenance.{key} must be a non-empty string")
    packet = msg.get("packet")
    if not isinstance(packet, dict):
        raise InvalidMessage("packet must be an object")
    try:
        validate_contract(packet, "opportunity-packet")
    except (ValueError, TypeError) as exc:
        raise InvalidMessage(f"packet is not a Kernel-valid opportunity-packet: {exc}") from exc
    if packet.get("packet_id") != msg["message_id"]:
        raise InvalidMessage("message_id must equal packet.packet_id")
    return msg
