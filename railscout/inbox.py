"""Receive message 1 from the UAT outbox and acknowledge it (message 2).

Order of operations for every delivery is: body file (accepted only),
then journal, then ack file. A crash at any point is recovered on the next
``ingest``: journaled receipts without a matching ack file are re-acked
before the outbox is scanned again.
"""

from __future__ import annotations

from pathlib import Path

from .store import Store, atomic_write_bytes
from .wire import (
    InvalidMessage,
    RestrictedMessage,
    canonical,
    fmt_time,
    is_uuid,
    parse,
    sha256_bytes,
    sha256_hex,
    utc_now,
    validate_disposition,
)

RESTRICTED = object()


def scan(outbox_root) -> list[Path]:
    """``<outbox_root>/*/*.json`` except index.json and temporary files, sorted."""
    root = Path(outbox_root)
    if not root.is_dir():
        return []
    found = []
    for path in sorted(root.glob("*/*.json")):
        name = path.name
        if name == "index.json" or name.startswith(".") or ".tmp" in name or not path.is_file():
            continue
        found.append(path)
    return found


def _quarantine_id(raw: bytes) -> str:
    return "quarantine-" + sha256_bytes(raw)[:32]


def _classify(st: Store, path: Path, root: Path):
    """Return (message_id, sha256, status, reason, body_or_None)."""
    raw = path.read_bytes()
    rel = str(path.relative_to(root))
    try:
        msg = parse(raw)
    except ValueError as exc:
        return _quarantine_id(raw), sha256_bytes(raw), "rejected", f"{rel}: unparseable JSON ({exc})", None
    sha = sha256_hex(msg)
    mid = msg.get("message_id") if isinstance(msg, dict) else None
    if not is_uuid(mid):
        return _quarantine_id(raw), sha, "rejected", f"{rel}: missing or invalid message_id", None
    known = st.messages.get(mid)
    if known and known["accepted"]:
        if sha == known["sha256"]:
            return mid, sha, "duplicate", "already received with identical content; not reprocessed", None
        return (mid, sha, "conflict",
                f"content differs from accepted sha256 {known['sha256']}; not processed", None)
    try:
        validate_disposition(msg)
    except RestrictedMessage as exc:
        # Record nothing from a restricted delivery beyond id, hash and refusal,
        # not even its file name (which carries the idea slug).
        return mid, sha, "rejected", str(exc), RESTRICTED
    except InvalidMessage as exc:
        return mid, sha, "rejected", f"{rel}: {exc}", None
    return mid, sha, "accepted", "", msg


def write_ack(st: Store, message_id: str) -> bool:
    return atomic_write_bytes(st.acks_dir / f"{message_id}.json",
                              canonical(st.messages[message_id]["ack"]))


def ingest(outbox_root, state_dir, now=None) -> dict:
    """Scan the outbox, journal and acknowledge every delivery.

    Returns ``{accepted, duplicate, conflict, rejected, unchanged, reacked}``
    where the first four are lists of message ids, ``unchanged`` counts
    deliveries whose ack already reflected them, and ``reacked`` lists ids
    whose ack file was rewritten during crash recovery.
    """
    now = now or utc_now()
    root = Path(outbox_root)
    summary = {"accepted": [], "duplicate": [], "conflict": [], "rejected": [],
               "unchanged": 0, "reacked": []}
    with Store(state_dir) as st:
        summary["reacked"] = st.recover_acks()
        for path in scan(root):
            mid, sha, status, reason, body = _classify(st, path, root)
            prev = (st.messages.get(mid) or {}).get("ack")
            if prev and (prev["status"], prev["sha256"], prev["reason"]) == (status, sha, reason):
                summary["unchanged"] += 1
                continue
            ack = {"message_id": mid, "sha256": sha, "status": status, "reason": reason,
                   "received_at": fmt_time(now)}
            source = None if body is RESTRICTED else str(path.relative_to(root))
            event = {"type": "receipt", "ack": ack, "source": source}
            if status == "accepted":
                event["meta"] = {"disposition": body["disposition"], "idea": body["idea"],
                                 "retention_days": body["retention_days"]}
                st.write_body(mid, body)
            st.append(event)
            write_ack(st, mid)
            summary[status].append(mid)
    return summary
