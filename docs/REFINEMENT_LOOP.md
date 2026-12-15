# RailScout refinement loop (receiver, contract v1)

RailScout is UNIIMENTE's research, invention and idea-refinement organ. It is
not a disposal destination: every idea the UAT swarm scouts arrives here with
an accountable disposition, and every idea leaves something behind:
mechanisms, negative evidence, or a strengthened candidate for UAT's governor
to decide again from scratch.

Wire contract: `WealthMachineIntelligence/docs/RAILSCOUT_LOOP_CONTRACT.md`.
RailScout consumes messages 1 (`uat.idea_disposition.v1`) and 4 (return acks)
and produces messages 2 (acks) and 3 (`railscout.refinement.v1`).

## Running it

```
python -m railscout cycle   --outbox <uat_out>/railscout-outbox --state <railscout_state> \
                            [--research <kernel research-line reports>] \
                            [--return-acks <uat_out>/railscout-return-acks]
python -m railscout status  --state <railscout_state>
python -m railscout compact --state <railscout_state> --now 2026-12-15T00:00:00Z
```

Each command prints a JSON summary. `cycle` is: ingest + ack, absorb every new
message, refine every pending one, read return acks. It is safe to run
repeatedly and after a crash.

Python API: `ingest(outbox_root, state_dir, now=None)`,
`refine_pending(state_dir, research_dir=None, mind=None)`,
`refine(msg, source_sha256, *, corpus, library, negative, ideas, mind=None)`,
`read_return_acks(uat_return_ack_dir, state_dir)`,
`cycle(outbox_root, state_dir, research_dir=None, return_ack_dir=None, mind=None, now=None)`,
`status(state_dir)`, `compact(state_dir, now)`.

## State directory

```
journal.jsonl                 append-only event log, one canonical JSON event per line (fsync'd)
.lock                         fcntl lock: one writer at a time
bodies/<message_id>.json      accepted message bodies, purged after retention_days
acks/<message_id>.json        message 2 (projection of the journal)
returns/<refinement_id>.json  message 3 (projection of the journal)
```

The journal is the source of truth and is replayed on every open. A line that
is not a known, well-formed event (including a torn final line) raises
`CorruptJournal` with its line number; nothing is skipped silently. Ack and
return files are rewritten from the journal whenever they are missing or
differ, so the order "body, then journal, then file" survives a crash at any
point. All files are written temp-then-`os.replace`, after fsync.

## Delivery semantics

* Scanned: `<outbox>/*/*.json`, excluding `index.json`, dot-files and `*.tmp*`.
* `accepted`: new valid message. Body stored, journaled, acked.
* `duplicate`: same `message_id`, same sha256 as the accepted body. Not
  reprocessed. Because UAT redelivers by leaving files in the outbox, the
  second scan of an already-accepted file turns its ack from `accepted` into
  `duplicate`; after that the ack is stable and not rewritten.
* `conflict`: same id, different content. Not processed; the ack carries the
  new content's sha256 and names the accepted one.
* `rejected`: invalid message, with the reason. Files that cannot be parsed or
  have no valid `message_id` are acked under `quarantine-<32 hex of the file's
  sha256>`. A rejected id may later arrive valid and be accepted.
* `restricted` data is refused before any other field is inspected; neither
  its body nor its file name is stored.
* `sha256` is bare lowercase hex of the canonical JSON: `json.dumps(obj,
  sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)`.
  (For unparseable files, of the raw bytes.) Return acks may use a `sha256:`
  prefix; both forms compare equal.

## The nine stages

1. **absorb**: the disposition, reasons, reconsider conditions and research
   questions, verbatim.
2. **deconstruct**: buyer, recurring paid problem, edge, timing, cited domains.
3. **challenge**: each stated reason is classified by keyword into `evidence`,
   `margin` or `buyer` blockers. Reasons outside those categories are reported
   as unaddressable by the deterministic operators.
4. **research**: token overlap between the idea (name, one-liner, buyer,
   problem) and the evidence corpus, new source domains first. The corpus is
   every `{url, claim}` RailScout holds from received messages plus reports in
   `--research` (Kernel research-line output: a list, or `{"results": [...]}`,
   of `{url, claim|title, snippet}`). RailScout never searches the web and
   never invents a URL.
5. **mutate**: evidence variant (adds matched corpus sources); form variant
   (margin blockers: shift toward "Software subscription", labelled a
   hypothesis); buyer variant (buyer blockers: a buyer from another absorbed
   idea sharing terms); and a combined variant.
6. **recombine**: the best-matching mechanism extracted from a *different*
   idea is grafted onto the strongest variant.
7. **validate**: independent checks, re-derived for every candidate whoever
   produced it (operator or `mind` hook): at least two distinct source domains;
   every cited URL is in the corpus; at least one stated blocker demonstrably
   addressed (a new corpus source on a new domain, a real form shift, a real
   buyer change); not a replay of registered negative evidence for the same
   idea slug unless one of its `reconsider_when` conditions is met; the
   strengthened packet is a Kernel-valid `opportunity-packet`.
8. **strengthen**: highest score among validated candidates (ties by id).
   Emits `strengthened_opportunity` (UAT seed + `lineage.parent_message_id`)
   and `strengthened_packet` (new uuid5 `packet_id`,
   `created_by: spiffe://uniimente.internal/railscout/refinery`). If nothing
   validates, neither is emitted and every stated blocker is listed as
   unresolved: an honest failure, still returned.
9. **reintegrate**: mechanisms and negative evidence (including every failed
   candidate, with the checks it failed) are registered in the store.

Mechanisms are extracted from **every** accepted message, ACCEPTED and
SUPPRESSED included; those two produce mechanisms only, no refinement.
Negative evidence is registered for REJECTED, DEFERRED and RECONFIGURE.
BLOCKED and UNREVIEWED are process outcomes, not evidence about the idea, so
they are refined but not registered as negative evidence.

## What is deterministic

All of it. `refine` is a pure function of (message, its sha256, corpus,
mechanism library, negative-evidence registry, other ideas). Messages are
processed in sorted id order; outputs are canonical JSON; `refinement_id =
uuid5(NAMESPACE, "<source_message_id>:railscout-refinery/1")`. The strengthened
packet's `created_at` is the source packet's `created_at` (a logical
timestamp) so the same inputs give byte-identical returns. Two independent
runs over the same outbox with the same `now` produce identical state
directories. A refinement is issued once per source message and refinery
version; re-runs never rewrite it.

## What is not yet intelligent

Be clear about this. Token overlap is a reproducible baseline, not
understanding. It misses paraphrase ("no-shows" vs "missed visits"), can match
on shared words with different meanings, and cannot judge source quality. The
blocker classifier is a keyword list. "Software subscription" is a label
change and a hypothesis, not demonstrated margin. Recombination grafts text; it
does not reason about whether the mechanism actually transfers. A validated
refinement means "passes these mechanical checks with evidence RailScout
already holds", not "this is now a good business". The `mind` hook exists so a
model can propose candidates later; anything it proposes goes through the same
validation and cannot cite a URL outside the corpus.

## Authority boundary

Research discovers options; it does not create permission. RailScout never
decides, commands, contacts anyone, or fetches anything. Every message it
emits has `execution_authority: false`. UAT's governor decides every
strengthened seed from scratch, and any capability remains subject to Kernel
identity, authority, evidence, budget, consequence and shutdown controls.

## Retention

`compact --now T` purges the body of every accepted message whose
`received_at + retention_days <= T` (journal first, then unlink; an interrupted
purge is finished next time). Hashes, dispositions, acks, mechanisms, negative
evidence and issued refinements are kept: they are RailScout's derived
knowledge. A purged message leaves the evidence corpus; one purged before it
was refined is reported as `purged_before_refinement`.

## Contract points resolved here

* sha256 format: bare hex (see above); prefix tolerated on input.
* Negative evidence entries carry an extra `idea` slug so UAT can match
  scouted ideas against them.
* Return acks may key the id as `refinement_id` or `message_id`; it must equal
  the file name.
* Message 1 requires `opportunity.name` and `opportunity.evidence`; the other
  seed fields are optional strings. Unknown top-level fields are tolerated.
  `message_id` must equal `packet.packet_id`.
