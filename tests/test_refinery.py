import json

from adapters.contract_validation import validate_contract
from conftest import make_message, write_message

from railscout import wire
from railscout.inbox import ingest
from railscout.refinery import (
    STAGES,
    build_corpus,
    categorize,
    refine,
    refine_pending,
    tokens,
    validate_candidate,
)
from railscout.store import Store

SECOND_SOURCE = {"url": "https://beta.example.org/clinic-survey",
                 "claim": "survey: dental clinics report missed appointment no-shows as top revenue leak"}


def _returns(dirs):
    return {p.stem: json.loads(p.read_text()) for p in (dirs["state"] / "returns").glob("*.json")}


def _run(dirs, now, *msgs, research=None, mind=None):
    for m in msgs:
        write_message(dirs["outbox"], m)
    ingest(dirs["outbox"], dirs["state"], now=now)
    return refine_pending(dirs["state"], research_dir=research, mind=mind)


def test_text_primitives():
    assert tokens("The Dental clinics, no-shows!") == {"dental", "clinics", "shows"}
    assert categorize("only one independent source") == ["evidence"]
    assert categorize("gross margin too thin") == ["margin"]
    assert categorize("no buyer has budget") == ["buyer"]
    assert categorize("regulatory approval pending") == []


def test_killed_single_source_idea_is_strengthened_by_second_domain_from_another_idea(dirs, now):
    killed = make_message("dental-recall")  # REJECTED/KILL, one source on alpha.example.com
    other = make_message("clinic-staffing", disposition="DEFERRED", buyer="dental group operations managers",
                         problem="front desk staff turnover", one_liner="temp staffing for dental clinics",
                         reasons=["capital intensive"], reconsider_when=["cheaper labor supply"],
                         evidence=[SECOND_SOURCE])
    out = _run(dirs, now, killed, other)
    rid = wire.refinement_id(killed["message_id"])
    ref = _returns(dirs)[rid]
    assert ref["message_type"] == "railscout.refinement.v1" and ref["execution_authority"] is False
    assert [s["stage"] for s in ref["stages"]] == list(STAGES)
    assert ref["validation"]["passed"] is True
    seed = ref["strengthened_opportunity"]
    domains = {wire_domain(e["url"]) for e in seed["evidence"]}
    assert {"alpha.example.com", "beta.example.org"} <= domains
    assert seed["lineage"]["parent_message_id"] == killed["message_id"]
    assert ref["improvement"]["addressed_blockers"] == killed["reasons"]
    assert ref["improvement"]["new_evidence"] == [SECOND_SOURCE["url"]]
    packet = ref["strengthened_packet"]
    validate_contract(packet, "opportunity-packet")
    assert packet["created_by"] == wire.CREATED_BY and packet["packet_id"] != killed["message_id"]
    assert packet["evidence_refs"] == sorted(wire.evidence_ref(e["url"]) for e in seed["evidence"])
    assert ref["source_sha256"] == wire.sha256_hex(killed)
    assert any(i["refinement_id"] == rid and i["strengthened"] for i in out["issued"])


def wire_domain(url):
    from railscout.refinery import domain
    return domain(url)


def test_no_matching_evidence_is_an_honest_failure(dirs, now):
    lonely = make_message("lonely-idea", buyer="lighthouse keepers", problem="fog horn maintenance",
                          one_liner="fog horn service", edge="", why_now="",
                          evidence=[{"url": "https://only.example.com/a", "claim": "fog horns break"}])
    _run(dirs, now, lonely)
    ref = _returns(dirs)[wire.refinement_id(lonely["message_id"])]
    assert "strengthened_opportunity" not in ref and "strengthened_packet" not in ref
    assert ref["validation"]["passed"] is False
    assert ref["improvement"]["unresolved_blockers"] == lonely["reasons"]
    assert ref["negative_evidence"][0]["source_message_id"] == lonely["message_id"]


def test_evidence_not_in_corpus_fails_validation_even_from_mind(dirs, now):
    """The only route to a second domain is an invented URL: it must not validate."""
    lonely = make_message("lonely-idea", buyer="lighthouse keepers", problem="fog horn maintenance",
                          one_liner="fog horn service", edge="", why_now="",
                          evidence=[{"url": "https://only.example.com/a", "claim": "fog horns break"}])
    invented = {"url": "https://invented.example.net/proof", "claim": "fog horn keepers pay monthly"}

    def mind(context):
        opp = dict(context["base"]["opportunity"])
        opp["evidence"] = opp["evidence"] + [invented]
        return [{"operators": ["invent"], "opportunity": opp}]
    _run(dirs, now, lonely, mind=mind)
    ref = _returns(dirs)[wire.refinement_id(lonely["message_id"])]
    assert "strengthened_opportunity" not in ref
    mind_cand = [c for c in ref["candidates"] if c["candidate_id"] == "mind-1"][0]
    assert mind_cand["passed"] is False and "evidence_in_corpus" in mind_cand["why"]
    assert mind_cand["addressed_blockers"] == []  # an invented source addresses nothing
    checks = {c["name"]: c for c in ref["validation"]["checks"]}
    assert checks["evidence_in_corpus"]["passed"] is False
    assert invented["url"] in checks["evidence_in_corpus"]["detail"]


def test_validate_candidate_rejects_url_outside_corpus_directly():
    msg = make_message("dental-recall")
    corpus = build_corpus({msg["message_id"]: msg})
    base = {"opportunity": msg["opportunity"], "evidence": msg["opportunity"]["evidence"],
            "business_form": "Service"}
    cand = {"candidate_id": "x", "opportunity": dict(msg["opportunity"], evidence=msg["opportunity"]["evidence"]
                                                     + [{"url": "https://nowhere.example.io/x", "claim": "c"}]),
            "business_form": "Service", "mechanism_id": None}
    blockers = [{"blocker": r, "categories": categorize(r)} for r in msg["reasons"]]
    res = validate_candidate(cand, base=base, blockers=blockers, corpus=corpus, negative=[],
                             source_packet=msg["packet"], rid="r")
    assert res["passed"] is False and res["addressed"] == []


def test_accepted_ideas_give_mechanisms_only(dirs, now):
    go = make_message("dental-billing", disposition="ACCEPTED", reasons=[], reconsider_when=[],
                      edge="dental billing vendor partnerships resell reminders")
    sup = make_message("dental-suppressed", disposition="SUPPRESSED")
    out = _run(dirs, now, go, sup)
    assert out["issued"] == [] and _returns(dirs) == {}
    assert set(out["absorbed"]) == {go["message_id"], sup["message_id"]}
    with Store(dirs["state"]) as st:
        kinds = {m["kind"] for m in st.mechanisms.values() if m["source_message_id"] == go["message_id"]}
        assert {"edge", "demand", "timing"} <= kinds
        assert not [e for e in st.negative.values() if e["source_message_id"] == go["message_id"]]


def test_margin_and_buyer_mutations_and_recombination(dirs, now):
    target = make_message("dental-recall", reasons=["gross margin too thin for a service",
                                                    "no buyer budget owner identified"],
                          reconsider_when=["margin improves via software delivery"],
                          evidence=[{"url": "https://alpha.example.com/a", "claim": "dental no-shows"},
                                    {"url": "https://gamma.example.net/b", "claim": "dental recall demand"}])
    donor = make_message("dental-billing", disposition="ACCEPTED", reasons=[], reconsider_when=[],
                         buyer="dental group practice managers", problem="dental recall billing leakage",
                         edge="dental billing vendor integrations",
                         evidence=[{"url": "https://delta.example.com/c", "claim": "billing"}])
    _run(dirs, now, target, donor)
    ref = _returns(dirs)[wire.refinement_id(target["message_id"])]
    ids = {c["candidate_id"] for c in ref["candidates"]}
    assert {"mutate-form", "mutate-buyer", "mutate-combined"} <= ids
    assert any(c["candidate_id"].startswith("recombine-") for c in ref["candidates"])
    assert ref["validation"]["passed"] is True
    seed = ref["strengthened_opportunity"]
    assert seed["buyer"] == "dental group practice managers"
    assert ref["strengthened_packet"]["possible_business_form"] == "Software subscription"
    assert set(ref["improvement"]["addressed_blockers"]) == set(target["reasons"])
    assert "dental-billing" in seed["edge"]
    assert any(m["source_idea"] == "dental-billing" for m in ref["mechanisms"])


def test_unmet_reconsider_condition_blocks_replay(dirs, now):
    killed = make_message("dental-recall", reconsider_when=["state regulation changes in 2027"])
    other = make_message("clinic-staffing", disposition="DEFERRED", evidence=[SECOND_SOURCE],
                         reasons=["capital intensive"], reconsider_when=["cheaper labor"])
    _run(dirs, now, killed, other)
    ref = _returns(dirs)[wire.refinement_id(killed["message_id"])]
    assert "strengthened_opportunity" not in ref
    failed = {c["name"] for c in ref["validation"]["checks"] if not c["passed"]}
    assert failed == {"not_negative_evidence_replay"}


def test_research_dir_feeds_corpus(dirs, now, tmp_path):
    research = tmp_path / "research"
    research.mkdir()
    (research / "report.json").write_text(json.dumps({"results": [
        {"url": "https://kernel-search.example.edu/r1", "title": "Dental clinics no-shows study",
         "snippet": "missed appointment revenue losses"}]}))
    (research / "broken.json").write_text("{nope")
    lonely = make_message("dental-recall")
    _run(dirs, now, lonely, research=research)
    ref = _returns(dirs)[wire.refinement_id(lonely["message_id"])]
    assert ref["improvement"]["new_evidence"] == ["https://kernel-search.example.edu/r1"]


def test_refine_is_pure_and_deterministic():
    a = make_message("dental-recall")
    b = make_message("clinic-staffing", evidence=[SECOND_SOURCE])
    bodies = {a["message_id"]: a, b["message_id"]: b}
    corpus = build_corpus(bodies)
    r1 = refine(a, wire.sha256_hex(a), corpus=corpus, library=[], negative=[], ideas=[])
    r2 = refine(a, wire.sha256_hex(a), corpus=corpus, library=[], negative=[], ideas=[])
    assert wire.canonical(r1) == wire.canonical(r2)
