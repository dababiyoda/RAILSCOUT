"""Hand-built message-1 fixtures in the contract v1 format."""

from __future__ import annotations

import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

UAT_NS = uuid.UUID("5b1e7d2c-3a8f-4c61-9e0b-7f2d4a6c8e10")
NOW = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)


def _sha(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def make_message(idea, *, run="run-1", disposition="REJECTED", reasons=None, reconsider_when=None,
                 buyer="independent dental clinic owners",
                 problem="missed appointment no-shows cost dental clinics revenue every week",
                 one_liner="automated recall reminders for dental clinics",
                 edge="existing relationships with dental billing vendors",
                 why_now="clinic staffing shortages since 2025",
                 evidence=None, data_class="internal", retention_days=30, verdict=None,
                 business_form="Service"):
    """Build message 1 with a Kernel-valid packet the way UAT's _packet does."""
    mid = str(uuid.uuid5(UAT_NS, f"{run}:{idea}"))
    reasons = ["only one independent source supports demand"] if reasons is None else reasons
    reconsider_when = (["a second independent source corroborates demand"]
                       if reconsider_when is None else reconsider_when)
    evidence = ([{"url": "https://alpha.example.com/dental-no-shows",
                  "claim": "dental clinics lose revenue to missed appointment no-shows"}]
                if evidence is None else evidence)
    packet = {
        "packet_id": mid, "schema_version": "1.0",
        "created_by": "spiffe://uniimente.internal/wealthmachine/uat",
        "created_at": "2026-12-01T00:00:00Z",
        "observed_failure": problem, "affected_actors": [buyer], "pain_owner": buyer,
        "budget_owner": buyer, "governing_bottleneck": (reasons or ["none"])[0],
        "missing_proof": "; ".join(reasons) or "none", "smallest_intervention": "pilot",
        "cheapest_decisive_test": "find one paying buyer under the cash cap",
        "possible_business_form": business_form, "capital_requirement_usd": 0,
        "key_risks": reasons or ["unassessed"], "wedge_to_control_path": edge,
        "evidence_refs": sorted({_sha(e["url"]) for e in evidence}),
    }
    return {
        "message_type": "uat.idea_disposition.v1", "message_id": mid, "idea": idea,
        "disposition": disposition, "verdict": verdict or {"REJECTED": "KILL", "ACCEPTED": "GO",
                                                           "DEFERRED": "PARK"}.get(disposition, disposition),
        "reasons": reasons, "reconsider_when": reconsider_when,
        "research_questions": [f"Resolve or route around: {r}" for r in reasons],
        "opportunity": {"name": idea, "one_liner": one_liner, "buyer": buyer,
                        "recurring_paid_problem": problem, "edge": edge, "why_now": why_now,
                        "evidence": evidence},
        "packet": packet,
        "provenance": {"organ": "wealthmachine/uat", "run": run, "mission_id": None,
                       "created_at": "2026-12-01T00:00:00Z", "lineage": None},
        "data_class": data_class, "retention_days": retention_days, "execution_authority": False,
    }


def write_message(outbox, msg, run=None, name=None):
    run = run or msg["provenance"]["run"]
    d = Path(outbox) / run
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{name or msg['idea']}.json"
    path.write_text(json.dumps(msg, indent=2))
    return path


@pytest.fixture
def dirs(tmp_path):
    out = tmp_path / "uat" / "railscout-outbox"
    out.mkdir(parents=True)
    return {"outbox": out, "state": tmp_path / "state", "root": tmp_path}


@pytest.fixture
def now():
    return NOW
