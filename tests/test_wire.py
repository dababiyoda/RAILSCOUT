import copy

import pytest
from conftest import make_message

from railscout import wire


def test_canonical_is_sorted_compact_ascii():
    assert wire.canonical({"b": 1, "a": "é"}) == b'{"a":"\\u00e9","b":1}'
    with pytest.raises(ValueError):
        wire.canonical({"x": float("nan")})


def test_sha_and_refinement_id_are_deterministic():
    msg = make_message("dental-recall")
    assert wire.sha256_hex(msg) == wire.sha256_hex(copy.deepcopy(msg))
    rid = wire.refinement_id(msg["message_id"])
    assert rid == wire.refinement_id(msg["message_id"])
    assert wire.is_uuid(rid) and rid != wire.refinement_id(make_message("other")["message_id"])


def test_same_sha_tolerates_prefix():
    h = "ab" * 32
    assert wire.same_sha(h, "sha256:" + h) and not wire.same_sha(h, "cd" * 32) and not wire.same_sha("", "")


def test_valid_message_passes():
    msg = make_message("dental-recall")
    assert wire.validate_disposition(msg) is msg


def test_restricted_is_refused_first():
    msg = make_message("secret-idea", data_class="restricted")
    msg["packet"] = "not even a packet"
    with pytest.raises(wire.RestrictedMessage, match="restricted data refused"):
        wire.validate_disposition(msg)


@pytest.mark.parametrize("mutate, reason", [
    (lambda m: m.update(message_type="other"), "message_type"),
    (lambda m: m.update(message_id="not-a-uuid"), "message_id"),
    (lambda m: m.update(execution_authority=True), "execution_authority"),
    (lambda m: m.update(disposition="MAYBE"), "disposition"),
    (lambda m: m.update(retention_days=True), "retention_days"),
    (lambda m: m.update(retention_days=-1), "retention_days"),
    (lambda m: m.update(reasons="one"), "reasons"),
    (lambda m: m.update(data_class="public"), "data_class"),
    (lambda m: m["opportunity"].update(evidence=[{"url": 1}]), "evidence"),
    (lambda m: m["provenance"].pop("run"), "provenance.run"),
    (lambda m: m["packet"].pop("pain_owner"), "Kernel-valid"),
    (lambda m: m["packet"].update(packet_id="00000000-0000-0000-0000-000000000000"), "packet_id"),
])
def test_invalid_messages_are_rejected_with_reason(mutate, reason):
    msg = make_message("dental-recall")
    mutate(msg)
    with pytest.raises(wire.InvalidMessage, match=reason):
        wire.validate_disposition(msg)
