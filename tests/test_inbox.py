import json

import pytest
from conftest import make_message, write_message

from railscout import inbox, wire
from railscout.inbox import ingest
from railscout.store import Store


def _ack(dirs, mid):
    return json.loads((dirs["state"] / "acks" / f"{mid}.json").read_text())


def test_accepts_and_acks(dirs, now):
    msg = make_message("dental-recall")
    write_message(dirs["outbox"], msg)
    out = ingest(dirs["outbox"], dirs["state"], now=now)
    assert out["accepted"] == [msg["message_id"]]
    ack = _ack(dirs, msg["message_id"])
    assert ack == {"message_id": msg["message_id"], "sha256": wire.sha256_hex(msg), "status": "accepted",
                   "reason": "", "received_at": "2026-12-15T12:00:00Z"}
    assert (dirs["state"] / "bodies" / f"{msg['message_id']}.json").exists()


def test_ignores_index_and_tmp_files(dirs, now):
    run = dirs["outbox"] / "run-1"
    run.mkdir()
    (run / "index.json").write_text("[]")
    (run / ".idea.json.123.tmp").write_text("{")
    (run / "idea.json.tmp").write_text("{")
    assert ingest(dirs["outbox"], dirs["state"], now=now)["rejected"] == []


def test_duplicate_delivery_is_not_reprocessed(dirs, now):
    msg = make_message("dental-recall")
    write_message(dirs["outbox"], msg)
    ingest(dirs["outbox"], dirs["state"], now=now)
    second = ingest(dirs["outbox"], dirs["state"], now=now)
    assert second["duplicate"] == [msg["message_id"]] and second["accepted"] == []
    assert _ack(dirs, msg["message_id"])["status"] == "duplicate"
    third = ingest(dirs["outbox"], dirs["state"], now=now)
    assert third["unchanged"] == 1 and third["duplicate"] == []
    with Store(dirs["state"]) as st:
        assert st.events == 2  # accepted once, duplicate once, then stable


def test_conflicting_redelivery_is_reported_not_processed(dirs, now):
    msg = make_message("dental-recall")
    path = write_message(dirs["outbox"], msg)
    ingest(dirs["outbox"], dirs["state"], now=now)
    original_body = (dirs["state"] / "bodies" / f"{msg['message_id']}.json").read_bytes()
    msg["reasons"] = ["changed after the fact"]
    path.write_text(json.dumps(msg))
    out = ingest(dirs["outbox"], dirs["state"], now=now)
    assert out["conflict"] == [msg["message_id"]]
    ack = _ack(dirs, msg["message_id"])
    assert ack["status"] == "conflict" and ack["sha256"] == wire.sha256_hex(msg)
    assert (dirs["state"] / "bodies" / f"{msg['message_id']}.json").read_bytes() == original_body


def test_restricted_data_refused_and_never_stored(dirs, now):
    msg = make_message("secret-idea", data_class="restricted")
    write_message(dirs["outbox"], msg)
    out = ingest(dirs["outbox"], dirs["state"], now=now)
    assert out["rejected"] == [msg["message_id"]]
    ack = _ack(dirs, msg["message_id"])
    assert ack["status"] == "rejected" and "restricted data refused" in ack["reason"]
    assert not list((dirs["state"] / "bodies").iterdir())
    assert b"secret-idea" not in (dirs["state"] / "journal.jsonl").read_bytes()


def test_invalid_and_unparseable_files_are_quarantined(dirs, now):
    bad = make_message("bad-idea")
    bad["execution_authority"] = True
    write_message(dirs["outbox"], bad)
    (dirs["outbox"] / "run-1" / "garbage.json").write_text("{not json")
    out = ingest(dirs["outbox"], dirs["state"], now=now)
    assert bad["message_id"] in out["rejected"] and len(out["rejected"]) == 2
    assert "execution_authority" in _ack(dirs, bad["message_id"])["reason"]
    quarantined = [m for m in out["rejected"] if m.startswith("quarantine-")]
    assert "unparseable" in _ack(dirs, quarantined[0])["reason"]
    # A rejected id can later arrive valid and be accepted.
    write_message(dirs["outbox"], make_message("bad-idea"))
    assert ingest(dirs["outbox"], dirs["state"], now=now)["accepted"] == [bad["message_id"]]


def test_crash_between_journal_and_ack_recovers(dirs, now, monkeypatch):
    msg = make_message("dental-recall")
    write_message(dirs["outbox"], msg)

    def crash(st, mid):
        raise SystemExit("simulated crash after journaling, before ack")
    monkeypatch.setattr(inbox, "write_ack", crash)
    with pytest.raises(SystemExit):
        ingest(dirs["outbox"], dirs["state"], now=now)
    assert not (dirs["state"] / "acks" / f"{msg['message_id']}.json").exists()
    monkeypatch.undo()

    out = ingest(dirs["outbox"], dirs["state"], now=now)
    assert out["reacked"] == [msg["message_id"]]
    assert out["accepted"] == []  # never processed twice
    with Store(dirs["state"]) as st:
        assert st.messages[msg["message_id"]]["accepted"]
    assert _ack(dirs, msg["message_id"])["sha256"] == wire.sha256_hex(msg)


def test_crash_before_journal_leaves_no_receipt(dirs, now, monkeypatch):
    msg = make_message("dental-recall")
    write_message(dirs["outbox"], msg)

    def crash(self, event):
        raise SystemExit("crash before journal")
    monkeypatch.setattr(Store, "append", crash)
    with pytest.raises(SystemExit):
        ingest(dirs["outbox"], dirs["state"], now=now)
    monkeypatch.undo()
    assert ingest(dirs["outbox"], dirs["state"], now=now)["accepted"] == [msg["message_id"]]
