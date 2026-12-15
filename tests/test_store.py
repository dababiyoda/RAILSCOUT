import fcntl

import pytest

from railscout.store import CorruptJournal, Store, atomic_write_bytes


def _receipt(mid="m1"):
    return {"type": "receipt", "source": "r/x.json",
            "ack": {"message_id": mid, "sha256": "ab" * 32, "status": "accepted", "reason": "",
                    "received_at": "2026-12-15T00:00:00Z"},
            "meta": {"disposition": "REJECTED", "idea": "x", "retention_days": 1}}


def test_append_then_replay(tmp_path):
    with Store(tmp_path) as st:
        st.append(_receipt())
    with Store(tmp_path) as st:
        assert st.messages["m1"]["accepted"] and st.messages["m1"]["sha256"] == "ab" * 32
        assert st.events == 1


def test_corrupt_line_raises_with_line_number(tmp_path):
    with Store(tmp_path) as st:
        st.append(_receipt("m1"))
        st.append(_receipt("m2"))
    lines = (tmp_path / "journal.jsonl").read_bytes().split(b"\n")
    lines[1] = b'{"type": "receipt", broken'
    (tmp_path / "journal.jsonl").write_bytes(b"\n".join(lines))
    with pytest.raises(CorruptJournal, match="journal line 2") as exc:
        Store(tmp_path).__enter__()
    assert exc.value.line_no == 2


def test_unknown_event_and_torn_tail_raise(tmp_path):
    (tmp_path / "journal.jsonl").write_bytes(b'{"type":"mystery"}\n')
    with pytest.raises(CorruptJournal, match="line 1"):
        Store(tmp_path).__enter__()
    (tmp_path / "journal.jsonl").write_bytes(b'{"type":"purge","message_id":"m","purged_at":"t"}')
    with pytest.raises(CorruptJournal, match="torn"):
        Store(tmp_path).__enter__()


def test_lock_is_exclusive(tmp_path):
    with Store(tmp_path):
        with open(tmp_path / ".lock", "a+") as other:
            with pytest.raises(BlockingIOError):
                fcntl.flock(other.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_atomic_write_is_idempotent(tmp_path):
    target = tmp_path / "d" / "f.json"
    assert atomic_write_bytes(target, b"{}") is True
    assert atomic_write_bytes(target, b"{}") is False
    assert atomic_write_bytes(target, b"[]") is True and target.read_bytes() == b"[]"
    assert not [p for p in target.parent.iterdir() if p.name.endswith(".tmp")]
