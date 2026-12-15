"""Durable RailScout state: an append-only JSONL journal replayed on open.

Layout under ``state_dir``::

    journal.jsonl            every state change, one canonical JSON event per line
    .lock                    fcntl lock; one writer at a time
    bodies/<message_id>.json accepted message bodies (purged after retention)
    acks/<message_id>.json   message 2, a projection of the journal
    returns/<refinement_id>.json  message 3, a projection of the journal

The journal is the source of truth. Ack and return files are projections
rewritten from it by ``recover_*`` whenever they are missing or differ, so
a crash between "journal" and "file" never loses a receipt. A line that is
not a valid event (including a torn final line) raises ``CorruptJournal``
with its line number: nothing is silently skipped.
"""

from __future__ import annotations

import fcntl
import os
from pathlib import Path

from .wire import canonical, parse

EVENT_TYPES = ("receipt", "absorbed", "refinement", "return_ack", "purge")


class CorruptJournal(RuntimeError):
    def __init__(self, line_no: int, detail: str):
        super().__init__(f"journal line {line_no}: {detail}")
        self.line_no = line_no


def atomic_write_bytes(path, data: bytes) -> bool:
    """Write ``data`` to ``path`` via a temp file + fsync + os.replace.

    Returns False (and writes nothing) if the file already holds exactly
    ``data``; True if it was written.
    """
    path = Path(path)
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    _fsync_dir(path.parent)
    return True


def _fsync_dir(directory: Path) -> None:
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


class Store:
    """Use as a context manager: ``with Store(state_dir) as st: ...``."""

    def __init__(self, state_dir):
        self.root = Path(state_dir)
        self.journal = self.root / "journal.jsonl"
        self.acks_dir = self.root / "acks"
        self.returns_dir = self.root / "returns"
        self.bodies_dir = self.root / "bodies"
        self._lock = None
        self._reset()

    def _reset(self) -> None:
        self.messages: dict[str, dict] = {}
        self.mechanisms: dict[str, dict] = {}
        self.negative: dict[tuple, dict] = {}
        self.refinements: dict[str, dict] = {}
        self.return_acks: dict[str, dict] = {}
        self.events = 0

    # -- lifecycle -----------------------------------------------------
    def __enter__(self) -> "Store":
        for d in (self.root, self.acks_dir, self.returns_dir, self.bodies_dir):
            d.mkdir(parents=True, exist_ok=True)
        self._lock = open(self.root / ".lock", "a+")
        fcntl.flock(self._lock.fileno(), fcntl.LOCK_EX)
        try:
            self.replay()
        except BaseException:
            self._unlock()
            raise
        return self

    def __exit__(self, *exc) -> None:
        self._unlock()

    def _unlock(self) -> None:
        if self._lock is not None:
            fcntl.flock(self._lock.fileno(), fcntl.LOCK_UN)
            self._lock.close()
            self._lock = None

    # -- journal -------------------------------------------------------
    def replay(self) -> None:
        self._reset()
        if not self.journal.exists():
            return
        data = self.journal.read_bytes()
        lines = data.split(b"\n")
        if lines and lines[-1] == b"":
            lines.pop()
        elif lines:
            raise CorruptJournal(len(lines), "torn final line (no terminating newline)")
        for number, line in enumerate(lines, start=1):
            try:
                event = parse(line)
            except ValueError as exc:
                raise CorruptJournal(number, f"not valid JSON ({exc})") from exc
            if not isinstance(event, dict) or event.get("type") not in EVENT_TYPES:
                raise CorruptJournal(number, "not a known journal event")
            try:
                self._apply(event)
            except (KeyError, TypeError, ValueError) as exc:
                raise CorruptJournal(number, f"malformed {event['type']} event ({exc})") from exc

    def append(self, event: dict) -> None:
        if event.get("type") not in EVENT_TYPES:
            raise ValueError("unknown event type")
        line = canonical(event) + b"\n"
        new = not self.journal.exists()
        with open(self.journal, "ab") as fh:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())
        if new:
            _fsync_dir(self.root)
        self._apply(event)

    def _apply(self, event: dict) -> None:
        self.events += 1
        kind = event["type"]
        if kind == "receipt":
            ack = event["ack"]
            mid = ack["message_id"]
            m = self.messages.setdefault(mid, {"message_id": mid, "accepted": False,
                                               "purged": False, "absorbed": False})
            m["ack"] = ack
            m["status"] = ack["status"]
            if ack["status"] == "accepted":
                meta = event["meta"]
                m.update(accepted=True, sha256=ack["sha256"], received_at=ack["received_at"],
                         source=event.get("source"), disposition=meta["disposition"],
                         idea=meta["idea"], retention_days=int(meta["retention_days"]))
        elif kind == "absorbed":
            self.messages[event["source_message_id"]]["absorbed"] = True
            self._register(event["mechanisms"], event["negative_evidence"])
        elif kind == "refinement":
            ref = event["refinement"]
            self.refinements[ref["refinement_id"]] = {"refinement": ref, "sha256": event["sha256"]}
            self._register(ref["mechanisms"], ref["negative_evidence"])
        elif kind == "return_ack":
            self.return_acks[event["refinement_id"]] = event
        elif kind == "purge":
            self.messages[event["message_id"]]["purged"] = True
            self.messages[event["message_id"]]["purged_at"] = event["purged_at"]

    def _register(self, mechanisms, negative) -> None:
        for mech in mechanisms:
            self.mechanisms.setdefault(mech["mechanism_id"], mech)
        for entry in negative:
            self.negative.setdefault((entry["source_message_id"], entry["claim"]), entry)

    # -- bodies --------------------------------------------------------
    def body_path(self, message_id: str) -> Path:
        return self.bodies_dir / f"{message_id}.json"

    def write_body(self, message_id: str, body: dict) -> None:
        atomic_write_bytes(self.body_path(message_id), canonical(body))

    def read_body(self, message_id: str):
        """Return the accepted body, or None if it was purged by retention."""
        m = self.messages.get(message_id)
        if not m or not m["accepted"] or m["purged"]:
            return None
        path = self.body_path(message_id)
        if not path.exists():
            raise RuntimeError(f"body for {message_id} is journaled but missing on disk")
        return parse(path.read_bytes())

    def live_bodies(self) -> dict[str, dict]:
        out = {}
        for mid in sorted(self.messages):
            body = self.read_body(mid)
            if body is not None:
                out[mid] = body
        return out

    # -- projections ---------------------------------------------------
    def recover_acks(self) -> list[str]:
        """Rewrite every ack file that is missing or differs from the journal."""
        fixed = []
        for mid in sorted(self.messages):
            if atomic_write_bytes(self.acks_dir / f"{mid}.json", canonical(self.messages[mid]["ack"])):
                fixed.append(mid)
        return fixed

    def recover_returns(self) -> list[str]:
        """Rewrite every return file that is missing or differs from the journal."""
        fixed = []
        for rid in sorted(self.refinements):
            if atomic_write_bytes(self.returns_dir / f"{rid}.json",
                                  canonical(self.refinements[rid]["refinement"])):
                fixed.append(rid)
        return fixed

    def recover_purges(self) -> list[str]:
        """Delete bodies whose purge is journaled (crash after journal, before unlink)."""
        removed = []
        for mid in sorted(self.messages):
            path = self.body_path(mid)
            if self.messages[mid]["purged"] and path.exists():
                path.unlink()
                removed.append(mid)
        return removed

    # -- views ---------------------------------------------------------
    def library(self) -> list[dict]:
        return [self.mechanisms[k] for k in sorted(self.mechanisms)]

    def negative_list(self) -> list[dict]:
        return [self.negative[k] for k in sorted(self.negative)]
