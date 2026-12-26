# RailScout

## Intended purpose (provisional)

RailScout is UNIIMENTE's recurring market and regenerative-infrastructure discovery organ: a business-building research refinery, not just a packet appraiser, a document-producing chatbot, or a single business. Its intended effect is to discover market friction, develop lawful infrastructure wedges, and improve the system through evidence and feedback.

The aim is to move from research into business designs and real-world validation, not to confuse a persuasive document or an internal score with an accepted product, a buyer, or revenue. Lawful value creation and human authority remain constraints, not afterthoughts.

### Intended operating loop

An intended cycle starts with a goal, bottleneck and market friction; gathers traceable evidence and separates facts from assumptions; maps participants, incentives and constraints; generates, challenges and ranks business configurations; selects a bounded next action; seeks external evidence within authorized limits; and records outcomes, negative knowledge and the next action. Repeated cycles should improve designs, methods and reusable assets, not merely produce more papers.

The founder described research agents producing papers that agents use to fact-check, improve and redesign business plans. The proof loop is part of RailScout itself, not a separate side project. Runs should preserve provenance, counterevidence, decisions, outcomes and learning for the next run; the currently authorized cadence and active wedge still need reconciliation.

This is a provisional synthesis, not an exhaustive review or proof of deployment. See the [founder-intent handoff](https://github.com/dababiyoda/uniimente-kernel/issues/96) and the [dated source brief](docs/FOUNDER_SOURCE_AND_CODED_SLICE_2026-09-26.md). The bounded appraiser below is a useful slice, not the complete discovery-to-validation-to-learning system.

## Codex planning guide

Start with the [full RailScout handoff](docs/RAILSCOUT_CODEX.md) for founder corrections, evidence limits, the operating loop, custom architecture, component and license review, parallel workstreams and acceptance tests. The founder has superseded all historical Notion-based plans. RailScout owns its workflow, records and operator experience. Existing user data stays untouched. The plan grants no execution authority.

## Current implementation (v0)

RailScout is the research and evidence organ of UNIIMENTE. The executable v0
appraises a **provided** opportunity packet. It checks that every quoted passage
exists in unchanged source bytes, retains the contrary case, and refuses to call
an opportunity ready for review when the buyer, budget, verifier or decision is
unsupported. It does not discover markets or authenticate external claims.

## Run the bounded source appraiser

Requires Python 3.11+; uses only the standard library.

```bash
python -m railscout appraise examples/project-source-packet/manifest.json \
  --source-root examples/project-source-packet --output /tmp/railscout-receipt.json
python -m railscout verify /tmp/railscout-receipt.json \
  --source-root examples/project-source-packet
python -m unittest discover -s tests -v
```

The checked-in `examples/project-source-packet/receipt.json` is a deterministic
demonstration against three **real project source excerpts**. It finds a direct
conflict between an older custom-substrate claim and the current agent rule,
then returns `NEEDS_EVIDENCE` because no actual buyer, budget, verifier or
accepted transaction is present. It is not a market validation or proof of a
GREG mission. The CLI refuses to overwrite a receipt. Verification re-reads
the source files and recomputes the entire result; any edited source or
altered receipt fails. Claim selection and assessment of the external world's
truth remain human responsibilities.

The format is visible in `examples/project-source-packet/manifest.json`:
source IDs, relative paths, expected SHA-256 hashes, origin and rights; quoted
claims with stance and topic; market fields with references to claims; a
bounded candidate, falsifier and next action. One separately sourced challenge
is required before the optimistic `READY_FOR_HUMAN_REVIEW` status. That status
still means only that a human can inspect the packet, never that a buyer or
external institution has accepted it.

## GREG boundary and build order

See [quoted founder intent and executable acceptance](docs/FOUNDER_SOURCE_AND_CODED_SLICE_2026-09-26.md),
[RailScout implementation issue #8](https://github.com/dababiyoda/RAILSCOUT/issues/8)
and [Kernel coordination #117](https://github.com/dababiyoda/uniimente-kernel/issues/117).
This checkout provides a bounded CLI. A [separate Kernel integration snapshot](https://github.com/dababiyoda/uniimente-kernel/blob/8b465cb94be346c311d663c0dc7ebf5461a9ea81/greg/ventures.py) contains consumer code. Check the [branch evidence and gaps](docs/railscout/SOURCES.md) before drawing conclusions about registration, mission closure or live use. The Kernel owns identity, grants, budget, evidence policy and consequences. Integration requires a verified return to the originating mission.
