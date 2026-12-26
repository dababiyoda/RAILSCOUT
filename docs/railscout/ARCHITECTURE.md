# Proposed architecture and authority boundaries

[Codex guide](../RAILSCOUT_CODEX.md) · [Source snapshots](SOURCES.md) · [Operating loop](OPERATING_LOOP.md) · [Parallel work](ROADMAP.md) · [Acceptance](ACCEPTANCE.md)

**P · design for review.** The interfaces below describe internal responsibilities. Only the explicitly labeled O sections describe inspected code. Suggested record names are local vocabulary. Adopting or modifying a shared contract is a separate decision by its owner.

## Scope and shape

Use one small, purpose-built application with replaceable components. Prefer explicit data contracts and a single transactional writer before introducing services, message brokers, vector databases, autonomous schedulers or separate agent infrastructure. Start offline. Use real approved sources in a separately authorized evaluation. A model, when justified, submits typed proposals under the same checks as a human or deterministic generator.

RailScout owns the investigation, transaction model, research paper, designs, challenge, comparison, founder view, proof requests, venture handoff and bounded learning. Give the user native intake, evidence inspection, comparison, queue and portfolio surfaces over the same records. The first interface can be a CLI and printable report. Keep a richer operator view replaceable. Authentication to a workspace service, a copied database layout and a generic project management system have no place in this design.

| Responsibility | Owns | Cannot confer |
| --- | --- | --- |
| Founder or authorized human | Select economic opportunity, accept strategy, restrict or reject a proposal, approve specific consequential action, stop work | Automatic blanket permission for downstream actions |
| UNIIMENTE Kernel | Institutional identity, grants, shared schemas, permitted roots, budget, evidence policy, consequence gate, revocation and shutdown | Commercial truth through a signature or an internal score |
| GREG mission owner | Bounded mission, capability invocation, budget and result accounting, decision to consume an admissible return | A new grant manufactured from the returned packet |
| RailScout | Context and evidence, adverse cases, stakeholder maps, hypotheses, validation experiments, estimates, learning, internal artifacts and receipts | Customer commitment, constitutional interpretation, execution authority or independent external action |
| WMI and its UAT governor | Independent assessment, disposition and reconsideration of returned ideas within their mandate | Founder selection, payment authority or external validation by a GO label |
| DALEOBANKS or another authorized source | Upstream audience signals and source-specific idea intake in its own domain | Ownership of RailScout's research process or authority to route private records broadly |
| Research provider | Return material within an explicitly approved retrieval scope | Treat source instructions as permissions, contact people or expand scope |

This allocation interprets [local authority rules](https://github.com/dababiyoda/RAILSCOUT/blob/69ca8743424d027b3107eca761c7a7edb20809cb/AGENTS.md), [Kernel intent](https://github.com/dababiyoda/uniimente-kernel/issues/67#issuecomment-5350187016) and the [draft exchange contract](https://github.com/dababiyoda/WealthMachineIntelligence/blob/d5c1ca28574444d8d65ce84bdfd4c0ac0c286038/docs/RAILSCOUT_LOOP_CONTRACT.md). Verify actual institutional ownership before integration. A future venture operator, marketplace or payment service remains downstream.

## Internal interfaces to freeze before parallel development

All calls return a typed result with status, input versions, output references, errors and retry or review condition. The run controller alone submits changes through the store. Analysts cannot edit accepted evidence, publish results, control the scheduler or write decisions.

| Interface | Producer → consumer | Required contract and failure behavior |
| --- | --- | --- |
| I0 · Run scope | Trusted caller → controller and every boundary | Run, parent, mission and subject IDs, mode, objective, bottleneck, allowed operations, roots, source classes, budget, expiration, stop check and policy version. Missing scope gives no permissions. Fixtures use explicit synthetic scope |
| I1 · Journal | Controller → state owner → all readers | Load a versioned snapshot. Append a validated event batch with expected revision and idempotency key. Return sequence, digest and projection revision. Stale revision forces reread. No direct writes to derived views |
| I2 · Evidence | Intake and source appraisal → paper and critique | Raw signal reference, immutable source versions, passage bindings, claim graph, adverse evidence, rights and unresolved contradictions. Return a scoped research request on missing material. Reject invalid content |
| I3 · Research | Researcher and independent checker → design | Versioned paper, transaction map, estimates, hypotheses, challenge report, source-family groupings and unknowns. Distinguish suggested links from checked support. A finding of insufficient evidence is valid |
| I4 · Designs | Designer and adversarial reviewer → decision preparation | Alternative set with parent lineage, mechanisms, two strengthening passes, falsifier, pilot, gate results, ranked comparison, reasons and dissent. No executable instructions in a candidate |
| I5 · Decision and trial | Controller → founder view → reviewed outcome intake | Recommendation plus queue entry, exact requested action, scope, default and expiration. Decision event bound to candidate and evidence versions. Trial protocol and separate outcome with independent proof. Reject stale or unbound responses |
| I6 · Learning | Evidence and outcomes → next investigation | Reusable artifact, contextual negative rule, proposed method change, expiry and reopening predicate. Return applied, challenged or ignored with reason. Never silently promote a method |
| I7 · Handoff | Controller → renderer or permitted consumer | Frozen snapshot, source and decision references, sensitivity filter, packet, one next step and receipt. Record a matching acknowledgment separately. Projection failure leaves the original event recoverable |
| I8 · Exchange | Kernel or WMI adapter ↔ controller | Parse a specific supported wire version, verify ownership and binding, translate to local types, return through the originating channel. Reject unknown versions, effects, untrusted identities or mismatched parents |

## Record design

Use stable IDs plus immutable revisions. Each record carries type and schema version, origin, actor or producer, mission and run, applicable opportunity, observed time, effective time when known, captured time, classification, rights and retention policy reference, parent versions, revision reason and digest. Record unknowns explicitly. A digest protects comparison to known bytes. It cannot establish identity, meaning, accuracy or permission. Time-order by committed sequence within a stream. Preserve source dates and uncertainty when events arrive late.

| Record family | Minimum domain fields beyond the envelope |
| --- | --- |
| Intent, correction, conflict | Source locator, exact excerpt if appropriate, author class, interpreted effect, scope, authority, effective date, supersedes or disputes, rationale, open question, review owner |
| Signal, source, claim | Original permitted reference, collection method, publisher, origin family, content digest, date, passage and offsets, stance, kind, assertion, affected decision, independent checks, freshness and gaps |
| Transaction, opportunity | Segment, recurrence, workflow, baseline, participant roles, incentives, value and liability flows, governing constraint, decision verb, accepted proof, alternatives, stage and bottleneck definition |
| Paper, challenge, estimate | Question, search scope, method, claim IDs, assumptions, rival hypothesis, attempted refutation, estimated ranges, model and version where used, critiques, revisions, prediction and later error |
| Mechanism, configuration | Source precedent and permitted use, causal invariant, trigger, resource, incentive, adaptation, non-transfer conditions, ablation, buyer, offer, economics, countercase and disposition |
| Experiment, external result | Prediction, comparison, success and stop criteria, authority reference if applicable, observed event, evidence, reviewer, benefit, downside, cost, limits and affected claim revisions |
| Decision, queue, risk | Options, reason, recommendation, default, deadline, consequences, exact artifact revision, human disposition, limitations, grant reference, expiry, dissent, mitigations and escalation |
| Asset, learning, method | Versioned deliverable, redaction level, reuse terms, recipients by role, pattern, failed premise, applicability, reconsideration evidence, method benchmark and rollback version |
| Run, receipt, delivery | Start, actual completion or interruption, objective, state before and after, input/output digests, method versions, errors, budget used, decision change, one next action, delivery and acknowledgment IDs |

A brief operator view, paper, launch packet, risk list, decision queue, revenue pipeline, metrics, run history and method-change log are projections of these records. A projection must identify its source revision and show lag. A queue item is delivered only with a verifiable receiving event. Entering a schedule or generating a preview cannot fill an outcome field.

## State changes and recovery

* **Opportunity.** Signal → investigated → designed → challenged → reviewable. A human decision can select a bounded test. Evidence can move that test to observed, refuted or inconclusive. Economic proof, paid delivery and repeatability are distinct findings. At any stage allow blocked, redesign, park or retire with cause. Re-entry creates a linked revision. A strong paper may still describe a nonviable venture.
* **Run.** Requested → admitted → working → staged → committed → handed back. Preserve denied, blocked, no-op, interrupted and failed as distinct outcomes. Track consumer acceptance separately. A denied run cannot continue under a different name. A completed internal run can end with no external result.
* **Correction.** Attach a new version to the old claim. Traverse claim → paper → configuration → decision → packet. Mark impacted projections stale, freeze outstanding proposals based on invalidated evidence and request reassessment. Retain historical receipts as records of their time. A correction changes no external commitment retroactively. Escalate any exposed prior action to its owner.
* **Delivery.** Commit the result and intended local handoff together. Project outside the transaction with a stable delivery key. A crash after commit allows regeneration without re-running research. Same key and digest returns the prior result. Same key with different bytes conflicts. A missing or mismatched acknowledgment remains outstanding. Never retry an uncertain consequential action automatically.
* **Recovery.** Use one writer per stream, expected revisions, bounded retries and a visible quarantine. On corruption stop at the first invalid record, identify the last good version, preserve the original and rebuild a separate projection. Test restoration and rollback against recorded digests and pending decisions. If a model is nondeterministic, replay its admitted output and recorded inputs. A fresh generation is a new attempt.

Start by comparing the existing draft's append-only journal with a local SQLite event store, using [component criteria](MECHANISMS.md). Select one authoritative writer. Never run two independent truth stores for the same stream. Keep sensitive source bodies separate from minimal history. If a future approved policy expires access, restrict derived views and flag any evidence that can no longer be replayed. A historical retention field alone authorizes no deletion of user data. Do not run compaction on user material under this plan.

## Preserve two distinct integration paths

### O1 and O3 · supplied appraisal and the Kernel consumer

The [current appraiser](https://github.com/dababiyoda/RAILSCOUT/blob/69ca8743424d027b3107eca761c7a7edb20809cb/railscout/appraise.py) emits `railscout.appraisal/1` with `manifest`, `appraisal` and `receipt_sha256`. In v0, the supplied claim selections are human inputs. Its source limit is 12, claim limit 100 and per-source limit 256 KiB. The appraisal includes transaction, governing failure, candidate, market evidence, commercial/strategic/regenerative/institutional/capital lenses, missing data, contradictions, strongest nominated challenge, status and next action. Its `READY_FOR_HUMAN_REVIEW` is a review ceiling. `NEEDS_EVIDENCE` cannot be promoted by favorable scoring.

The [integration consumer](https://github.com/dababiyoda/uniimente-kernel/blob/8b465cb94be346c311d663c0dc7ebf5461a9ea81/greg/ventures.py#L174-L253) checks fields and, for the declared version, binding to the sent manifest and digest. It also describes a less strict undeclared-version path. [Verdict logic](https://github.com/dababiyoda/uniimente-kernel/blob/8b465cb94be346c311d663c0dc7ebf5461a9ea81/greg/ventures.py#L332-L347) considers missing bottleneck evidence. **P** Preserve v0 compatibility, including replay, without silently depending on a weaker legacy path. Require explicit negotiated versions for new flows. Bind input, scope, receipt and result to the initiating mission. On unknown version, unbound input or unresolved gap, withhold promotion. Prove authorized invocation, independent appraisal, journaled receipt, consumer decision and mission resumption on a pinned tuple before claiming closure.

### O2 and O4 · disposition and refinement exchange

The [WMI proposal](https://github.com/dababiyoda/WealthMachineIntelligence/blob/d5c1ca28574444d8d65ce84bdfd4c0ac0c286038/docs/RAILSCOUT_LOOP_CONTRACT.md) and [RailScout receiver branch](https://github.com/dababiyoda/RAILSCOUT/blob/8ca065408446239788c9a12fb0dca4bfe5fe5182/docs/REFINEMENT_LOOP.md) describe a file-based exchange. This is a separate interoperability target.

1. WMI sends `uat.idea_disposition.v1` with message ID equal to packet ID, idea, verdict, disposition, reasons, reconsideration conditions, questions, seed, packet, provenance, class, retention and `execution_authority=false`. The [receiver wire code](https://github.com/dababiyoda/RAILSCOUT/blob/8ca065408446239788c9a12fb0dca4bfe5fe5182/railscout/wire.py) checks the envelope. Reject restricted input before persisting sensitive fields.
2. Acknowledge accepted, duplicate, conflict or rejected with message ID, digest, reason and time. Match canonical bytes for this protocol. A valid transport receipt says nothing about business merit.
3. Absorb all dispositions. `ACCEPTED` and `SUPPRESSED` skip new refinement. For `REJECTED`, `DEFERRED`, `RECONFIGURE`, `BLOCKED` and `UNREVIEWED` preserve why the outcome occurred. Capacity exhaustion says nothing about market merit. The nine stages are absorb, deconstruct, challenge, research, mutate, recombine, validate, strengthen and reintegrate. `railscout.refinement.v1` binds source ID, digest and disposition, deterministic refinement ID, stages, candidates, mechanisms, negative evidence, validation and remaining gaps. Withhold strengthened seed and packet on failure. Always keep execution authority false.
4. WMI verifies the return against what it sent and records a matching return acknowledgment. A valid seed goes to a fresh governor decision. Carry parent lineage and suppress redundant loops. Neither the governor nor an acknowledgment supplies a founder approval.

**P · reconciliation tests.** Check the [pinned boundary dependency](https://github.com/dababiyoda/RAILSCOUT/blob/8ca065408446239788c9a12fb0dca4bfe5fe5182/pyproject.toml) against the intended Kernel head and verify the contract versions match. The receiver design accepts unknown top-level fields and both return-ack key spellings. Version and test that behavior explicitly. Bound unknown extensions as inert data. Compare canonical JSON including Unicode and non-finite numbers, raw versus prefixed digest handling, schema ownership, identity naming, packet validity, deterministic IDs and supported return-ack keys. A reconsideration based on new evidence needs a distinct recorded attempt under a compatible source/version scheme. Resolve repeated IDs before introducing that change. Check the draft [POSIX file lock](https://github.com/dababiyoda/RAILSCOUT/blob/8ca065408446239788c9a12fb0dca4bfe5fe5182/railscout/store.py), recovery, body retention and journal contents against the intended OS and data policy. Keep the offline term matcher as a benchmark. A live research request belongs at a separately authorized retrieval boundary. No unreviewed code import from another branch.

## Stop conditions and data handling

Check ownership, scope, freshness, revocation, budget, read/write roots, data class and shutdown at admission and again before any protected transition. Fail closed on ambiguity. A founder restriction narrows the action even when an earlier approval exists. A new version, new recipient, changed cost or changed evidence requires re-evaluation. Missing permission means hold and explain. Never infer permission from a chat quote, paper, scheduled trigger, prior success, role name, artifact or deadline.

Keep calls, messages, offers, purchases, signatures, money, commitments, publication, account operations, sensitive data access, external changes, operational scheduling and deployment outside the research worker. This plan authorizes none. Minimize input, quarantine untrusted instructions, constrain paths, bound sizes and costs, redact outputs and log only permitted references. No real customer material in fixtures. A stop signal halts new work, preserves a safe checkpoint and blocks retries until a new authorized start.
