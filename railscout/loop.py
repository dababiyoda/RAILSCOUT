"""One closed-loop cycle, status, and retention compaction."""

from __future__ import annotations

from datetime import timedelta

from .inbox import ingest
from .refinery import refine_pending
from .returns import read_return_acks
from .store import Store
from .wire import fmt_time, parse_time, utc_now


def cycle(outbox_root, state_dir, research_dir=None, return_ack_dir=None, mind=None, now=None) -> dict:
    """Ingest + ack, absorb + refine every pending idea, then read return acks."""
    now = now or utc_now()
    return {
        "ingest": ingest(outbox_root, state_dir, now=now),
        "refine": refine_pending(state_dir, research_dir=research_dir, mind=mind),
        "return_acks": read_return_acks(return_ack_dir, state_dir),
        "execution_authority": False,
    }


def status(state_dir) -> dict:
    with Store(state_dir) as st:
        counts: dict[str, int] = {}
        for m in st.messages.values():
            counts[m["status"]] = counts.get(m["status"], 0) + 1
        return {
            "journal_events": st.events,
            "messages": len(st.messages),
            "latest_ack_status": dict(sorted(counts.items())),
            "accepted": sum(1 for m in st.messages.values() if m["accepted"]),
            "purged": sum(1 for m in st.messages.values() if m["purged"]),
            "mechanisms": len(st.mechanisms),
            "negative_evidence": len(st.negative),
            "refinements": len(st.refinements),
            "strengthened": sum(1 for r in st.refinements.values()
                                if "strengthened_opportunity" in r["refinement"]),
            "return_acks": len(st.return_acks),
            "awaiting_return_ack": sorted(set(st.refinements) - set(st.return_acks)),
            "execution_authority": False,
        }


def compact(state_dir, now) -> dict:
    """Purge message bodies older than their retention_days.

    Hashes, dispositions, acks, mechanisms, negative evidence and issued
    refinements are kept. Journal first, then unlink; a crash in between
    is finished by the next compact (or ingest/refine never reads a purged
    body because the journal already says it is gone).
    """
    moment = parse_time(now) if isinstance(now, str) else now
    summary = {"purged": [], "finished_interrupted_purges": [], "now": fmt_time(moment)}
    with Store(state_dir) as st:
        summary["finished_interrupted_purges"] = st.recover_purges()
        for mid in sorted(st.messages):
            m = st.messages[mid]
            if not m["accepted"] or m["purged"]:
                continue
            if parse_time(m["received_at"]) + timedelta(days=m["retention_days"]) <= moment:
                st.append({"type": "purge", "message_id": mid, "purged_at": fmt_time(moment)})
                path = st.body_path(mid)
                if path.exists():
                    path.unlink()
                summary["purged"].append(mid)
    return summary
