"""Message 3 out (refinements) and message 4 in (UAT's return acks)."""

from __future__ import annotations

from pathlib import Path

from .store import Store, atomic_write_bytes
from .wire import ACK_STATUSES, canonical, is_uuid, parse, same_sha


def write_return(st: Store, refinement: dict) -> bool:
    """Write ``returns/<refinement_id>.json`` atomically.

    Idempotent: the bytes are canonical JSON, so the same refinement always
    produces byte-identical output, and an identical existing file is left
    untouched. Returns True only if the file was (re)written.
    """
    return atomic_write_bytes(st.returns_dir / f"{refinement['refinement_id']}.json",
                              canonical(refinement))


def read_return_acks(uat_return_ack_dir, state_dir) -> dict:
    """Record message-4 acks found in ``uat_return_ack_dir``.

    Each file is ``<refinement_id>.json`` shaped like message 2. The id may
    be under ``refinement_id`` or ``message_id``; it must match the file
    name. An ack is recorded once per distinct (status, sha256, reason).
    """
    summary = {"recorded": [], "unchanged": 0, "unknown": [], "sha_mismatch": [], "invalid": []}
    root = Path(uat_return_ack_dir) if uat_return_ack_dir else None
    with Store(state_dir) as st:
        if root is None or not root.is_dir():
            return summary
        for path in sorted(root.glob("*.json")):
            if path.name.startswith(".") or ".tmp" in path.name or not path.is_file():
                continue
            try:
                ack = parse(path.read_bytes())
            except ValueError:
                summary["invalid"].append(path.name)
                continue
            if not isinstance(ack, dict):
                summary["invalid"].append(path.name)
                continue
            rid = ack.get("refinement_id", ack.get("message_id"))
            if not is_uuid(rid) or path.stem != rid or ack.get("status") not in ACK_STATUSES \
                    or not isinstance(ack.get("sha256"), str):
                summary["invalid"].append(path.name)
                continue
            known = st.refinements.get(rid)
            if known is None:
                summary["unknown"].append(rid)
                continue
            matches = same_sha(ack["sha256"], known["sha256"])
            if not matches:
                summary["sha_mismatch"].append(rid)
            prev = st.return_acks.get(rid)
            fields = {"status": ack["status"], "sha256": ack["sha256"],
                      "reason": str(ack.get("reason") or ""), "received_at": str(ack.get("received_at") or "")}
            if prev and all(prev[k] == v for k, v in fields.items()):
                summary["unchanged"] += 1
                continue
            st.append({"type": "return_ack", "refinement_id": rid, "sha_matches": matches, **fields})
            summary["recorded"].append(rid)
    return summary

