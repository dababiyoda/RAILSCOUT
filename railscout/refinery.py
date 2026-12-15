"""The refinery: absorb -> deconstruct -> challenge -> research -> mutate ->
recombine -> validate -> strengthen -> reintegrate.

Everything here is deterministic and offline. "Research" draws only on an
evidence corpus built from what RailScout already holds (every {url, claim}
absorbed from received messages, plus Kernel research-line reports in an
optional ``research_dir``). It never fetches and never invents a URL.

Matching is token overlap. That is a reproducible baseline, not
understanding: it will miss paraphrases and can match on shared words that
mean different things. Validation is therefore strict and independent of
whichever operator (or optional ``mind`` hook) produced a candidate.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from adapters.contract_validation import validate_contract

from .returns import write_return
from .store import Store
from .wire import (
    CREATED_BY,
    NOT_REFINED,
    REFINEMENT_TYPE,
    REFINERY_VERSION,
    evidence_ref,
    mint_id,
    parse,
    refinement_id,
    sha256_hex,
)

STAGES = ("absorb", "deconstruct", "challenge", "research", "mutate", "recombine",
          "validate", "strengthen", "reintegrate")
NEGATIVE_DISPOSITIONS = ("REJECTED", "DEFERRED", "RECONFIGURE")
SOFTWARE_FORM = "Software subscription"
MIN_OVERLAP = 2
MAX_NEW_EVIDENCE = 3

_STOP = frozenset("""
a an and are as at be been but by can could did do does for from has have how if in into is it
its may more most must no not of on only or our out over per should so such than that the their
them then there these they this those to too under up very was we were what when where which who
why will with within without would you your one two any all each new also just via about against
""".split())

# Deterministic blocker categories. Keyword stems -> category.
CATEGORIES = (
    ("evidence", ("source", "evidence", "citation", "cite", "independent", "proof", "unverified",
                  "corroborat", "verif", "anecdot", "unsupported")),
    ("margin", ("margin", "cost", "price", "pricing", "capital", "cash", "expensive", "economics",
                "cac", "profit", "labor", "labour", "service-heavy", "unprofitable")),
    ("buyer", ("buyer", "demand", "customer", "market", "willingness", "pay", "segment",
               "audience", "nobody", "budget owner")),
)


# -- text primitives ---------------------------------------------------------
def tokens(*texts) -> set[str]:
    out = set()
    for text in texts:
        for word in re.findall(r"[a-z0-9]+", str(text or "").lower()):
            if len(word) >= 3 and word not in _STOP:
                out.add(word)
    return out


def domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def categorize(text: str) -> list[str]:
    low = str(text or "").lower()
    return [name for name, stems in CATEGORIES if any(s in low for s in stems)]


def _idea_text(opp: dict) -> set[str]:
    return tokens(opp.get("name"), opp.get("one_liner"), opp.get("buyer"),
                  opp.get("recurring_paid_problem"))


def _domains(evidence: list[dict]) -> list[str]:
    return sorted({domain(e["url"]) for e in evidence if domain(e["url"])})


# -- corpus ------------------------------------------------------------------
def _research_items(research_dir) -> list[dict]:
    items = []
    if not research_dir:
        return items
    root = Path(research_dir)
    if not root.is_dir():
        return items
    for path in sorted(root.glob("*.json")):
        if path.name.startswith(".") or ".tmp" in path.name:
            continue
        try:
            data = parse(path.read_bytes())
        except ValueError:
            continue  # a malformed report contributes nothing; it is not evidence
        if isinstance(data, dict):
            data = data.get("results") or data.get("sources") or data.get("items") or []
        if not isinstance(data, list):
            continue
        for row in data:
            if not isinstance(row, dict) or not isinstance(row.get("url"), str):
                continue
            text = " ".join(str(row.get(k) or "") for k in ("claim", "title", "snippet")).strip()
            items.append({"url": row["url"], "claim": text, "origin": f"research:{path.name}"})
    return items


def build_corpus(bodies: dict[str, dict], research_dir=None) -> dict[str, dict]:
    """url -> {url, claim, origins, idea_ids}. Only http(s) URLs are admitted."""
    raw = []
    for mid in sorted(bodies):
        for item in bodies[mid]["opportunity"].get("evidence", []):
            raw.append({"url": item["url"], "claim": item["claim"], "origin": f"message:{mid}",
                        "idea": bodies[mid]["idea"]})
    raw.extend(_research_items(research_dir))
    corpus: dict[str, dict] = {}
    for item in raw:
        url = item["url"].strip()
        if not url.startswith(("http://", "https://")) or not domain(url):
            continue
        entry = corpus.setdefault(url, {"url": url, "claims": set(), "origins": set(), "ideas": set()})
        if item["claim"]:
            entry["claims"].add(item["claim"])
        entry["origins"].add(item["origin"])
        if item.get("idea"):
            entry["ideas"].add(item["idea"])
    return {url: {"url": url, "claim": " | ".join(sorted(e["claims"])),
                  "origins": sorted(e["origins"]), "ideas": sorted(e["ideas"])}
            for url, e in sorted(corpus.items())}


# -- absorption: mechanisms and negative evidence from EVERY message --------
def extract_mechanisms(message_id: str, msg: dict, ideas: list[dict]) -> list[dict]:
    opp = msg["opportunity"]
    name = msg["idea"]
    found = []
    if opp.get("edge"):
        found.append(("edge", f"{name}: access edge", opp["edge"]))
    if opp.get("buyer") and opp.get("recurring_paid_problem"):
        found.append(("demand", f"{name}: recurring paid problem",
                      f"{opp['buyer']} pays repeatedly to stop: {opp['recurring_paid_problem']}"))
    if opp.get("why_now"):
        found.append(("timing", f"{name}: timing shift", opp["why_now"]))
    if msg["disposition"] != "ACCEPTED" and msg["reasons"]:
        found.append(("exposed_constraint", f"{name}: exposed constraint",
                      f"Constraint the market imposes: {msg['reasons'][0]}"))
    mechanisms = []
    for kind, label, primitive in found:
        prim_tokens = tokens(primitive)
        transferable = sorted({i["idea"] for i in ideas if i["idea"] != name
                               and len(prim_tokens & i["tokens"]) >= MIN_OVERLAP})
        mechanisms.append({"mechanism_id": mint_id("mechanism", message_id, kind), "name": label,
                           "causal_primitive": primitive, "source_idea": name,
                           "transferable_to": transferable, "kind": kind,
                           "source_message_id": message_id})
    return mechanisms


def negative_entry(message_id: str, msg: dict):
    if msg["disposition"] not in NEGATIVE_DISPOSITIONS:
        return None
    opp = msg["opportunity"]
    return {"claim": f"{msg['idea']}: {opp.get('one_liner') or opp['name']}",
            "why_failed": "; ".join(msg["reasons"]) or f"{msg['disposition']} without stated reason",
            "reconsider_when": list(msg["reconsider_when"]), "source_message_id": message_id,
            "idea": msg["idea"], "disposition": msg["disposition"]}


def _ideas(bodies: dict[str, dict]) -> list[dict]:
    return [{"message_id": mid, "idea": b["idea"], "buyer": b["opportunity"].get("buyer") or "",
             "problem": b["opportunity"].get("recurring_paid_problem") or "",
             "tokens": _idea_text(b["opportunity"]) | tokens(b["opportunity"].get("edge"))}
            for mid, b in sorted(bodies.items())]


# -- candidate assessment (independent of who produced the candidate) --------
def _assess_addressed(base: dict, cand: dict, blockers: list[dict], corpus: dict) -> list[str]:
    """Which stated blockers does the candidate demonstrably address?"""
    base_urls = {e["url"] for e in base["evidence"]}
    added = [e["url"] for e in cand["opportunity"]["evidence"]
             if e["url"] not in base_urls and e["url"] in corpus]
    base_domains = set(_domains(base["evidence"]))
    new_domain = any(domain(u) not in base_domains for u in added)
    domains_ok = len(_domains([{"url": u} for u in base_urls | set(added) if u in corpus])) >= 2
    form = str(cand.get("business_form") or "").lower()
    base_form = str(base.get("business_form") or "").lower()
    form_shift = form != base_form and ("subscription" in form or "software" in form)
    new_buyer = (cand["opportunity"].get("buyer") or "").strip()
    buyer_shift = bool(new_buyer) and new_buyer != (base["opportunity"].get("buyer") or "").strip()
    addressed = []
    for b in blockers:
        cats = set(b["categories"])
        if ("evidence" in cats and added and new_domain and domains_ok) or \
           ("margin" in cats and form_shift) or ("buyer" in cats and buyer_shift):
            addressed.append(b["blocker"])
    return addressed


def _condition_met(condition: str, addressed_cats: set, new_claims: set) -> bool:
    return bool(set(categorize(condition)) & addressed_cats) or \
        len(tokens(condition) & new_claims) >= MIN_OVERLAP


def build_packet(source_packet: dict, rid: str, cand: dict, unresolved: list[str]) -> dict:
    opp = cand["opportunity"]
    packet = copy.deepcopy(source_packet)
    buyer = opp.get("buyer") or packet.get("pain_owner") or "unidentified buyer"
    packet.update({
        "packet_id": mint_id("packet", rid, cand["candidate_id"]),
        "created_by": CREATED_BY,
        "observed_failure": opp.get("recurring_paid_problem") or packet["observed_failure"],
        "affected_actors": [buyer], "pain_owner": buyer, "budget_owner": buyer,
        "possible_business_form": cand.get("business_form") or packet.get("possible_business_form"),
        "governing_bottleneck": (unresolved[0] if unresolved
                                 else "governor re-decision on refined evidence")[:1000],
        "missing_proof": ("; ".join(unresolved) if unresolved
                          else "independent governor review of the refined evidence")[:2000],
        "key_risks": (unresolved or ["refinery addressed every stated blocker; nothing is proven "
                                     "until the governor re-decides"])[:10],
        "wedge_to_control_path": opp.get("edge") or packet.get("wedge_to_control_path") or "unstated",
        "evidence_refs": sorted({evidence_ref(e["url"]) for e in opp["evidence"]}),
    })
    return packet


def validate_candidate(cand: dict, *, base: dict, blockers: list[dict], corpus: dict,
                       negative: list[dict], source_packet: dict, rid: str) -> dict:
    """Independent checks. Re-derives everything; trusts nothing the producer claimed."""
    evidence = cand["opportunity"].get("evidence", [])
    urls = [e["url"] for e in evidence]
    doms = _domains(evidence)
    missing = sorted(u for u in urls if u not in corpus)
    addressed = _assess_addressed(base, cand, blockers, corpus)
    addressed_cats = {c for b in blockers if b["blocker"] in addressed for c in b["categories"]}
    base_urls = {e["url"] for e in base["evidence"]}
    new_claims = tokens(*(corpus[u]["claim"] for u in urls if u in corpus and u not in base_urls))
    name = cand["opportunity"].get("name")
    blocking = []
    for entry in negative:
        if entry.get("idea") != name:
            continue
        if not any(_condition_met(c, addressed_cats, new_claims) for c in entry["reconsider_when"]):
            blocking.append(entry["claim"])
    unresolved = [b["blocker"] for b in blockers if b["blocker"] not in addressed]
    packet = build_packet(source_packet, rid, cand, unresolved)
    try:
        validate_contract(packet, "opportunity-packet")
        packet_ok, packet_detail = True, "Kernel opportunity-packet schema satisfied"
    except (ValueError, TypeError) as exc:
        packet_ok, packet_detail = False, str(exc)
    checks = [
        {"name": "distinct_source_domains", "passed": len(doms) >= 2,
         "detail": f"{len(doms)} distinct domain(s): {', '.join(doms) or 'none'}"},
        {"name": "evidence_in_corpus", "passed": bool(urls) and not missing,
         "detail": ("every cited URL is in the evidence corpus" if urls and not missing
                    else "no evidence cited" if not urls
                    else "not in corpus (never invented): " + ", ".join(missing))},
        {"name": "addresses_stated_blocker", "passed": bool(addressed),
         "detail": ("addresses: " + "; ".join(addressed)) if addressed
         else "addresses none of the stated blockers"},
        {"name": "not_negative_evidence_replay", "passed": not blocking,
         "detail": ("matches negative evidence whose reconsider_when is unmet: " + "; ".join(blocking))
         if blocking else "no unmet negative evidence for this idea"},
        {"name": "kernel_packet_valid", "passed": packet_ok, "detail": packet_detail},
    ]
    return {"checks": checks, "passed": all(c["passed"] for c in checks), "addressed": addressed,
            "unresolved": unresolved, "packet": packet,
            "new_evidence": sorted(u for u in urls if u not in base_urls and u in corpus)}


# -- the refinement ------------------------------------------------------------
def _stage(name: str, summary: str, outputs) -> dict:
    return {"stage": name, "summary": summary, "outputs": outputs}


def _seed(opp: dict) -> dict:
    return {"name": opp["name"], "one_liner": opp.get("one_liner") or "",
            "buyer": opp.get("buyer") or "", "recurring_paid_problem": opp.get("recurring_paid_problem") or "",
            "edge": opp.get("edge") or "", "why_now": opp.get("why_now") or "",
            "evidence": [{"url": e["url"], "claim": e["claim"]} for e in opp.get("evidence", [])]}


def _mind_candidates(mind, context: dict) -> list[dict]:
    if mind is None:
        return []
    proposed = mind(copy.deepcopy(context)) or []
    out = []
    for n, raw in enumerate(proposed, start=1):
        if not isinstance(raw, dict) or not isinstance(raw.get("opportunity"), dict):
            continue
        opp = _seed({**context["base"]["opportunity"], **raw["opportunity"]})
        out.append({"candidate_id": f"mind-{n}", "operators": ["mind"] + [str(o) for o in raw.get("operators", [])],
                    "opportunity": opp, "business_form": raw.get("business_form")
                    or context["base"]["business_form"], "mechanism_id": None,
                    "note": str(raw.get("note") or "proposed by mind hook; validated like any other")})
    return out


def refine(msg: dict, source_sha256: str, *, corpus: dict, library: list[dict],
           negative: list[dict], ideas: list[dict], mind=None) -> dict:
    """Pure function: one message 1 -> one message 3. Same inputs, same bytes."""
    mid = msg["message_id"]
    rid = refinement_id(mid)
    opp = _seed(msg["opportunity"])
    name = opp["name"]
    source_packet = msg["packet"]
    base = {"opportunity": opp, "evidence": opp["evidence"],
            "business_form": source_packet.get("possible_business_form")}
    idea_tokens = _idea_text(opp)
    cited = {e["url"] for e in opp["evidence"]}
    cited_domains = _domains(opp["evidence"])
    stages = []

    stages.append(_stage("absorb", f"Absorbed {msg['disposition']} ({msg['verdict']}) for '{name}' with "
                         f"{len(opp['evidence'])} evidence item(s) and {len(msg['reasons'])} reason(s).",
                         {"idea": msg["idea"], "disposition": msg["disposition"], "verdict": msg["verdict"],
                          "reasons": msg["reasons"], "reconsider_when": msg["reconsider_when"],
                          "research_questions": msg["research_questions"]}))

    stages.append(_stage("deconstruct", "Split the idea into buyer, problem, edge, timing and evidence.",
                         {"components": {k: opp[k] for k in ("buyer", "recurring_paid_problem", "edge",
                                                             "why_now", "one_liner")},
                          "cited_domains": cited_domains, "key_terms": sorted(idea_tokens)[:40]}))

    blockers = [{"blocker": r, "categories": categorize(r)} for r in msg["reasons"]]
    intrinsic = []
    if len(cited_domains) < 2:
        intrinsic.append(f"only {len(cited_domains)} distinct source domain(s) cited")
    if not opp["buyer"]:
        intrinsic.append("no buyer named")
    unaddressable = [b["blocker"] for b in blockers if not b["categories"]]
    stages.append(_stage("challenge", f"{len(blockers)} stated blocker(s); {len(unaddressable)} fall outside "
                         "the refinery's deterministic operators.",
                         {"stated_blockers": blockers, "intrinsic_challenges": intrinsic,
                          "unaddressable_by_operators": unaddressable}))

    matches = []
    for url, entry in corpus.items():
        if url in cited:
            continue
        overlap = sorted(idea_tokens & tokens(entry["claim"]))
        if len(overlap) >= MIN_OVERLAP:
            matches.append({"url": url, "claim": entry["claim"], "overlap": overlap,
                            "new_domain": domain(url) not in cited_domains, "origins": entry["origins"]})
    matches.sort(key=lambda m: (not m["new_domain"], -len(m["overlap"]), m["url"]))
    stages.append(_stage("research", f"Searched {len(corpus)} corpus source(s) by token overlap; "
                         f"{len(matches)} match(es). No network; no URL is ever invented.",
                         {"corpus_size": len(corpus), "matches": matches[:5],
                          "method": f"token overlap >= {MIN_OVERLAP}, new domains first"}))

    categories = {c for b in blockers for c in b["categories"]}
    ops = {}
    if matches:
        picked, seen = [], set(cited_domains)
        for m in matches:
            if len(picked) >= MAX_NEW_EVIDENCE:
                break
            if m["new_domain"] and domain(m["url"]) in seen:
                continue
            picked.append(m)
            seen.add(domain(m["url"]))
        ops["evidence"] = {"evidence": [{"url": m["url"], "claim": m["claim"]} for m in picked]}
    if "margin" in categories and SOFTWARE_FORM.lower() not in str(base["business_form"] or "").lower():
        ops["form"] = {"business_form": SOFTWARE_FORM,
                       "note": "Shifted business form toward software/subscription to attack the margin "
                               "blocker. A hypothesis, not demonstrated margin."}
    if "buyer" in categories:
        best = None
        for other in ideas:
            if other["idea"] == name or not other["buyer"] or other["buyer"] == opp["buyer"]:
                continue
            overlap = len(tokens(other["buyer"], other["problem"]) &
                          tokens(opp["recurring_paid_problem"], opp["one_liner"], opp["name"]))
            if overlap >= 1:
                key = (-overlap, other["buyer"])
                if best is None or key < best[0]:
                    best = (key, other)
        if best:
            ops["buyer"] = {"buyer": best[1]["buyer"], "from_idea": best[1]["idea"]}

    def apply(op_names: list[str], cid: str) -> dict:
        cand_opp = copy.deepcopy(opp)
        form, notes = base["business_form"], []
        for op in op_names:
            if op == "evidence":
                cand_opp["evidence"] = cand_opp["evidence"] + ops["evidence"]["evidence"]
            elif op == "form":
                form = ops["form"]["business_form"]
                notes.append(ops["form"]["note"])
            elif op == "buyer":
                cand_opp["buyer"] = ops["buyer"]["buyer"]
                notes.append(f"Alternative buyer segment borrowed from idea '{ops['buyer']['from_idea']}'.")
        return {"candidate_id": cid, "operators": list(op_names), "opportunity": cand_opp,
                "business_form": form, "mechanism_id": None, "note": " ".join(notes)}

    candidates = [apply([op], f"mutate-{op}") for op in sorted(ops)]
    if len(ops) > 1:
        candidates.append(apply(sorted(ops), "mutate-combined"))
    stages.append(_stage("mutate", f"Generated {len(candidates)} variant(s) from operators: "
                         f"{', '.join(sorted(ops)) or 'none applicable'}.",
                         {"operators": {k: v for k, v in sorted(ops.items())},
                          "variants": [c["candidate_id"] for c in candidates]}))

    best_mech = None
    for mech in library:
        if mech["source_idea"] == name or mech.get("source_message_id") == mid:
            continue
        overlap = len(tokens(mech["causal_primitive"]) & idea_tokens)
        if overlap >= 1:
            key = (-overlap, mech["mechanism_id"])
            if best_mech is None or key < best_mech[0]:
                best_mech = (key, mech)
    recombined = None
    if best_mech:
        mech = best_mech[1]
        anchor = candidates[-1] if candidates else apply([], "base")
        recombined = copy.deepcopy(anchor)
        recombined["candidate_id"] = "recombine-" + anchor["candidate_id"]
        recombined["operators"] = anchor["operators"] + ["recombine"]
        recombined["mechanism_id"] = mech["mechanism_id"]
        edge = recombined["opportunity"]["edge"]
        recombined["opportunity"]["edge"] = (edge + " + " if edge else "") + \
            f"borrowed mechanism from '{mech['source_idea']}': {mech['causal_primitive']}"
        recombined["note"] = (recombined["note"] + " " if recombined["note"] else "") + \
            "Recombined with a mechanism extracted from a different idea."
        candidates.append(recombined)
    stages.append(_stage("recombine", ("Combined with mechanism " + best_mech[1]["mechanism_id"] + " from '"
                                       + best_mech[1]["source_idea"] + "'.") if best_mech
                         else "No mechanism from a different idea shares terms with this one.",
                         {"mechanism": ({k: best_mech[1][k] for k in ("mechanism_id", "name", "causal_primitive",
                                                                      "source_idea")} if best_mech else None)}))

    candidates.extend(_mind_candidates(mind, {"message": msg, "base": base, "blockers": blockers,
                                              "corpus": list(corpus.values()), "library": library}))

    assessed = []
    for cand in candidates:
        result = validate_candidate(cand, base=base, blockers=blockers, corpus=corpus, negative=negative,
                                    source_packet=source_packet, rid=rid)
        domains_n = len(_domains(cand["opportunity"]["evidence"]))
        score = 10 * len(result["addressed"]) + 3 * domains_n + 2 * len(result["new_evidence"]) + \
            (1 if cand["mechanism_id"] else 0)
        assessed.append((cand, result, score))
    passed = sum(1 for _, r, _ in assessed if r["passed"])
    stages.append(_stage("validate", f"{passed} of {len(assessed)} candidate(s) passed every independent check.",
                         {"results": [{"candidate_id": c["candidate_id"], "passed": r["passed"],
                                       "failed_checks": [k["name"] for k in r["checks"] if not k["passed"]]}
                                      for c, r, _ in assessed]}))

    ranked = sorted(assessed, key=lambda t: (not t[1]["passed"], -t[2], t[0]["candidate_id"]))
    winner = ranked[0] if ranked and ranked[0][1]["passed"] else None
    out_candidates = []
    for cand, result, score in ranked:
        if winner and cand is winner[0]:
            why = "selected: highest score among validated candidates"
        elif result["passed"]:
            why = f"lost: validated but scored {score} vs {winner[2]}"
        else:
            why = "failed validation: " + ", ".join(k["name"] for k in result["checks"] if not k["passed"])
        out_candidates.append({"candidate_id": cand["candidate_id"], "operators": cand["operators"],
                               "score": score, "passed": result["passed"], "why": why,
                               "addressed_blockers": result["addressed"], "new_evidence": result["new_evidence"],
                               "business_form": cand["business_form"], "mechanism_id": cand["mechanism_id"],
                               "note": cand["note"], "opportunity": cand["opportunity"]})

    stated = [b["blocker"] for b in blockers]
    if winner:
        cand, result, _ = winner
        validation = {"candidate_id": cand["candidate_id"], "checks": result["checks"], "passed": True}
        improvement = {"addressed_blockers": result["addressed"], "unresolved_blockers": result["unresolved"],
                       "new_evidence": result["new_evidence"]}
        stages.append(_stage("strengthen", f"Selected {cand['candidate_id']}; strengthened seed and packet emitted.",
                             {"candidate_id": cand["candidate_id"], "operators": cand["operators"]}))
    else:
        top = ranked[0] if ranked else None
        validation = {"candidate_id": top[0]["candidate_id"] if top else None,
                      "checks": top[1]["checks"] if top else [], "passed": False}
        improvement = {"addressed_blockers": [], "unresolved_blockers": stated or
                       ["no stated blocker; nothing to address"], "new_evidence": []}
        stages.append(_stage("strengthen", "No candidate passed validation; nothing strengthened (honest failure).",
                             {"candidate_id": None}))

    own_mechs = [m for m in library if m.get("source_message_id") == mid]
    used = [best_mech[1]] if (winner and winner[0]["mechanism_id"] and best_mech) else []
    mechanisms = []
    for m in own_mechs + used:
        if m["mechanism_id"] not in {x["mechanism_id"] for x in mechanisms}:
            mechanisms.append(m)
    neg_out = [e for e in negative if e.get("idea") == name]
    for cand, result, _ in ranked:
        if result["passed"]:
            continue
        failed = [k for k in result["checks"] if not k["passed"]]
        neg_out.append({"claim": f"{name}: refinement variant {cand['candidate_id']} ({REFINERY_VERSION})",
                        "why_failed": "; ".join(f"{k['name']}: {k['detail']}" for k in failed),
                        "reconsider_when": [f"evidence corpus gains a source that resolves: {k['name']}"
                                            for k in failed],
                        "source_message_id": mid, "idea": name, "disposition": "REFINEMENT_FAILED"})
    neg_out = sorted({(e["source_message_id"], e["claim"]): e for e in neg_out}.values(),
                     key=lambda e: (e["source_message_id"], e["claim"]))
    stages.append(_stage("reintegrate", f"Registered {len(mechanisms)} mechanism(s) and {len(neg_out)} "
                         "negative-evidence entr(ies); returned to UAT for an independent governor decision.",
                         {"mechanism_ids": [m["mechanism_id"] for m in mechanisms],
                          "negative_evidence_claims": [e["claim"] for e in neg_out]}))

    refinement = {
        "message_type": REFINEMENT_TYPE, "refinement_id": rid, "refinery_version": REFINERY_VERSION,
        "source_message_id": mid, "source_sha256": source_sha256, "source_disposition": msg["disposition"],
        "idea": msg["idea"], "stages": stages,
        "mechanisms": [{k: m[k] for k in ("mechanism_id", "name", "causal_primitive", "source_idea",
                                          "transferable_to")} for m in mechanisms],
        "negative_evidence": [{k: e[k] for k in ("claim", "why_failed", "reconsider_when",
                                                 "source_message_id", "idea")} for e in neg_out],
        "candidates": out_candidates, "validation": validation, "improvement": improvement,
        "execution_authority": False,
    }
    if winner:
        cand, result, _ = winner
        seed = copy.deepcopy(cand["opportunity"])
        seed["lineage"] = {"parent_message_id": mid, "parent_idea": msg["idea"], "refinement_id": rid,
                           "operators": cand["operators"], "mechanism_id": cand["mechanism_id"]}
        refinement["strengthened_opportunity"] = seed
        refinement["strengthened_packet"] = result["packet"]
    assert [s["stage"] for s in stages] == list(STAGES)
    json.dumps(refinement, allow_nan=False)
    return refinement


# -- orchestration over the store ----------------------------------------------
def absorb_all(st: Store, bodies: dict[str, dict]) -> list[str]:
    """Extract mechanisms (+ negative evidence) from every accepted message, once."""
    ideas = _ideas(bodies)
    done = []
    for mid in sorted(bodies):
        if st.messages[mid]["absorbed"]:
            continue
        neg = negative_entry(mid, bodies[mid])
        st.append({"type": "absorbed", "source_message_id": mid,
                   "mechanisms": extract_mechanisms(mid, bodies[mid], ideas),
                   "negative_evidence": [neg] if neg else []})
        done.append(mid)
    return done


def refine_pending(state_dir, research_dir=None, mind=None) -> dict:
    """Absorb every new message, then refine every pending non-ACCEPTED one."""
    summary = {"absorbed": [], "issued": [], "recovered_returns": [], "purged_before_refinement": []}
    with Store(state_dir) as st:
        summary["recovered_returns"] = st.recover_returns()
        bodies = st.live_bodies()
        summary["absorbed"] = absorb_all(st, bodies)
        corpus = build_corpus(bodies, research_dir)
        ideas = _ideas(bodies)
        for mid in sorted(st.messages):
            m = st.messages[mid]
            if not m["accepted"] or m["disposition"] in NOT_REFINED or refinement_id(mid) in st.refinements:
                continue
            if mid not in bodies:
                summary["purged_before_refinement"].append(mid)
                continue
            ref = refine(bodies[mid], m["sha256"], corpus=corpus, library=st.library(),
                         negative=st.negative_list(), ideas=ideas, mind=mind)
            st.append({"type": "refinement", "refinement": ref, "sha256": sha256_hex(ref)})
            write_return(st, ref)
            summary["issued"].append({"refinement_id": ref["refinement_id"], "source_message_id": mid,
                                      "strengthened": "strengthened_opportunity" in ref})
    return summary
