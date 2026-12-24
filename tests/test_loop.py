import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

from conftest import make_message, write_message

from railscout import wire
from railscout.loop import compact, cycle, status
from railscout.store import Store

SECOND = {"url": "https://beta.example.org/clinic-survey",
          "claim": "dental clinics report missed appointment no-shows as a revenue leak"}
REPO = Path(__file__).resolve().parents[1]


def _populate(outbox):
    write_message(outbox, make_message("dental-recall"))
    write_message(outbox, make_message("clinic-staffing", disposition="DEFERRED", evidence=[SECOND],
                                       reasons=["capital intensive"], reconsider_when=["cheaper labor"]))
    write_message(outbox, make_message("dental-billing", disposition="ACCEPTED", reasons=[],
                                       reconsider_when=[]))
    write_message(outbox, make_message("secret", data_class="restricted"))


def _snapshot(state):
    return {f"{d}/{p.name}": p.read_bytes() for d in ("acks", "returns", "bodies")
            for p in sorted((state / d).glob("*.json"))} | {"journal": (state / "journal.jsonl").read_bytes()}


def test_two_independent_runs_are_byte_identical(tmp_path, now):
    snaps = []
    for n in (1, 2):
        outbox = tmp_path / f"o{n}"
        _populate(outbox)
        cycle(outbox, tmp_path / f"s{n}", now=now)
        snaps.append(_snapshot(tmp_path / f"s{n}"))
    assert snaps[0] == snaps[1]
    assert any(k.startswith("returns/") for k in snaps[0])


def test_rerun_is_idempotent(dirs, now):
    _populate(dirs["outbox"])
    first = cycle(dirs["outbox"], dirs["state"], now=now)
    assert len(first["refine"]["issued"]) == 2  # REJECTED + DEFERRED; not ACCEPTED, not restricted
    returns = {p: p.read_bytes() for p in (dirs["state"] / "returns").glob("*.json")}
    mtimes = {p: p.stat().st_mtime_ns for p in returns}
    second = cycle(dirs["outbox"], dirs["state"], now=now)
    assert second["refine"]["issued"] == [] and second["refine"]["absorbed"] == []
    assert {p: p.read_bytes() for p in returns} == returns
    assert {p: p.stat().st_mtime_ns for p in returns} == mtimes


def test_missing_return_file_is_recovered_byte_identical(dirs, now):
    _populate(dirs["outbox"])
    cycle(dirs["outbox"], dirs["state"], now=now)
    path = sorted((dirs["state"] / "returns").glob("*.json"))[0]
    original = path.read_bytes()
    path.unlink()
    out = cycle(dirs["outbox"], dirs["state"], now=now)
    assert out["refine"]["recovered_returns"] == [path.stem]
    assert path.read_bytes() == original
    assert wire.sha256_bytes(original) == wire.sha256_hex(json.loads(original))


def test_return_acks_recorded_and_sha_checked(dirs, now, tmp_path):
    _populate(dirs["outbox"])
    cycle(dirs["outbox"], dirs["state"], now=now)
    acks = tmp_path / "uat" / "railscout-return-acks"
    acks.mkdir(parents=True)
    paths = sorted((dirs["state"] / "returns").glob("*.json"))
    good, bad = paths[0].stem, paths[1].stem
    (acks / f"{good}.json").write_text(json.dumps({
        "message_id": good, "sha256": "sha256:" + wire.sha256_bytes(paths[0].read_bytes()),
        "status": "accepted", "reason": "", "received_at": "2026-12-15T13:00:00Z"}))
    (acks / f"{bad}.json").write_text(json.dumps({
        "refinement_id": bad, "sha256": "00" * 32, "status": "conflict", "reason": "x",
        "received_at": "2026-12-15T13:00:00Z"}))
    (acks / "00000000-0000-4000-8000-000000000000.json").write_text(json.dumps({
        "message_id": "00000000-0000-4000-8000-000000000000", "sha256": "x", "status": "accepted"}))
    out = cycle(dirs["outbox"], dirs["state"], return_ack_dir=acks, now=now)["return_acks"]
    assert sorted(out["recorded"]) == sorted([good, bad])
    assert out["sha_mismatch"] == [bad] and out["unknown"] == ["00000000-0000-4000-8000-000000000000"]
    again = cycle(dirs["outbox"], dirs["state"], return_ack_dir=acks, now=now)["return_acks"]
    assert again["recorded"] == [] and again["unchanged"] == 2
    st = status(dirs["state"])
    assert st["return_acks"] == 2 and st["awaiting_return_ack"] == []


def test_retention_compaction_purges_bodies_keeps_hashes(dirs, now):
    write_message(dirs["outbox"], make_message("short-lived", retention_days=1, disposition="ACCEPTED",
                                               reasons=[], reconsider_when=[]))
    write_message(dirs["outbox"], make_message("long-lived", retention_days=30))
    cycle(dirs["outbox"], dirs["state"], now=now)
    assert compact(dirs["state"], now + timedelta(hours=1))["purged"] == []
    out = compact(dirs["state"], wire.fmt_time(now + timedelta(days=2)))
    with Store(dirs["state"]) as st:
        short = [m for m in st.messages.values() if m["idea"] == "short-lived"][0]
        assert out["purged"] == [short["message_id"]]
        assert short["purged"] and short["sha256"] and short["disposition"] == "ACCEPTED"
        assert st.read_body(short["message_id"]) is None
        assert st.mechanisms  # derived knowledge survives
    assert not (dirs["state"] / "bodies" / f"{short['message_id']}.json").exists()
    assert (dirs["state"] / "acks" / f"{short['message_id']}.json").exists()
    assert compact(dirs["state"], now + timedelta(days=40))["purged"] != []
    assert status(dirs["state"])["purged"] == 2


def test_purge_before_refinement_is_reported(dirs, now):
    write_message(dirs["outbox"], make_message("dental-recall", retention_days=0))
    from railscout.inbox import ingest
    from railscout.refinery import refine_pending
    ingest(dirs["outbox"], dirs["state"], now=now)
    compact(dirs["state"], now)
    out = refine_pending(dirs["state"])
    assert out["issued"] == [] and len(out["purged_before_refinement"]) == 1


def test_cli_cycle_status_compact(dirs):
    _populate(dirs["outbox"])
    env = dict(os.environ, PYTHONPATH=str(REPO))

    def run(*args):
        proc = subprocess.run([sys.executable, "-m", "railscout", *args], env=env, check=True,
                              capture_output=True, text=True)
        return json.loads(proc.stdout)
    out = run("cycle", "--outbox", str(dirs["outbox"]), "--state", str(dirs["state"]))
    assert len(out["ingest"]["accepted"]) == 3 and len(out["ingest"]["rejected"]) == 1
    assert out["execution_authority"] is False
    st = run("status", "--state", str(dirs["state"]))
    assert st["refinements"] == 2 and st["strengthened"] >= 1
    assert run("compact", "--state", str(dirs["state"]), "--now", "2099-01-01T00:00:00Z")["purged"]
