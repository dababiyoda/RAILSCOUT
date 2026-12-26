# What would count as proof

[Codex guide](../RAILSCOUT_CODEX.md) · [Interfaces](ARCHITECTURE.md) · [Workstream owners](ROADMAP.md) · [Source limits](SOURCES.md)

**P · future acceptance plan.** No tests, fixture executions, user trials or deployments are reported in this document. The only current commands cited here are in the [inspected README](https://github.com/dababiyoda/RAILSCOUT/blob/69ca8743424d027b3107eca761c7a7edb20809cb/README.md). Future tests below describe required behavior without inventing a CLI that does not exist.

## Evidence labels

| Label | Minimum evidence | Limit on the claim |
| --- | --- | --- |
| Source inspected | Locator, version, author class, observation and missing material | A file exists or a statement was made |
| Locally reproduced | Pinned checkout, environment, command, inputs, output and adverse test | The specified behavior occurred in that environment |
| Synthetic loop | Controlled inputs, actual receipts, state difference, restart, comparator and failures | A bounded workflow behaved as observed on the fixture |
| Integrated sandbox | Real producer and consumer at recorded versions, scope, returned receipt, rejection case and originating mission resumed | A tested interoperability path works under those conditions |
| External observation | Permitted, independently checkable event from an appropriate participant, tied to a specific test | The stated event occurred in that cohort. A changed decision still needs attribution |
| Commercial evidence | Paid terms, payment, fulfillment, costs, exceptions and repeat-use evidence tracked separately | A specific economic result. No automatic inference of margin, repeatability or market-wide adoption |
| Deployed and operating | Separate release authorization, running target identity, monitoring, observed live cycle, failure handling and stop/restore proof | Deployment for the named version and scope only |

These dimensions can coexist. A deployed service can lack commercial evidence. A manual pilot can generate commercial evidence before a service exists.

## T0 · protect the current appraiser

On a future authorized test checkout, from the repository root, use a fresh disposable output path. The example assumes a POSIX shell and an unused filename. Never point output at the checked-in example. Keep the same new path for verification.

```sh
python -m unittest discover -s tests -v
python -m railscout appraise examples/project-source-packet/manifest.json --source-root examples/project-source-packet --output /tmp/railscout-review-new.json
python -m railscout verify /tmp/railscout-review-new.json --source-root examples/project-source-packet
```

Compare to the [checked-in result](https://github.com/dababiyoda/RAILSCOUT/blob/69ca8743424d027b3107eca761c7a7edb20809cb/examples/project-source-packet/receipt.json) and [test source](https://github.com/dababiyoda/RAILSCOUT/blob/69ca8743424d027b3107eca761c7a7edb20809cb/tests/test_appraise.py). Expect a reproducible `railscout.appraisal/1` receipt with the original manifest, bound offsets, opposing evidence, `custom_substrate_required` conflict, missing buyer, budget owner, verifier and accepted decision, `NEEDS_EVIDENCE` and external acceptance untested. The same output path must refuse overwrite. In separate disposable copies change one source byte, one receipt field and one claim reference. Each applicable binding check must fail. Verify a favorable packet still stops at human review. These checks establish byte binding and bounded abstention.

## Worked experiment · can an internal checklist clear a recurring exception?

**Synthetic only.** The actors, prices, records, times and thresholds here are invented for testing. No buyer, account, institution, legal conclusion or founder-selected wedge is implied. Use inert fixtures with fixed IDs and times. Include the full case in development tests and keep alternative cases blind for evaluation.

**Situation.** A facilities operator reviews 200 vendor work orders per month. An assumed 10% return for missing completion evidence. Assume $50 in rework per exception and an attainable 40% reduction. The estimate is 200 × 0.10 × $50 × 0.40 = **$400 per month** of recoverable cost. At a hypothetical $150 monthly fee and three hours of $30 labor the provider would have $60 before acquisition, overhead, error costs and tax. At 10% reduction, recoverable value falls to $100, below the fee. The decision-sensitive unknown is whether the reviewer accepts the evidence and avoids enough rework. A model output about savings is no measured saving.

| Fixture | Role and expected treatment |
| --- | --- |
| S1 | An operator exception log documents frequency and handling time. It cannot establish budget or acceptance |
| S2 | A separate reviewer procedure says the receiver checks completion evidence before release. It leaves the authorized issuer ambiguous |
| S2-copy | A republished version of S2. A different address does not make it an independent source |
| S3 | An independent adverse case shows that a free correction to the existing form resolved some exceptions. Keep the simpler workaround |
| S4, available only in cycle two | A dated verifier correction requires reviewer-issued confirmation. Supplier self-certification cannot authorize release |
| S5 | A separate case with a different verifier who permits supplier attestations. Use to test overgeneralization |
| Q1 | A synthetic founder restriction permits internal revision only. It excludes outreach and expenditure. The old queue projection still shows a broader, expired request |

### Cycle one · generate a decision without filling the gaps

1. Start with a raw signal and S1–S3. Detect that S2-copy has the same origin. Bind claims, separate observed exceptions from the assumed price and reduction, and identify the missing payer and accepted issuer.
2. Produce paper P1 with a rival explanation, challenge, sensitivity calculation, transaction map and falsifier. Compare no change, the free form fix, proposal A for supplier self-certification, and proposal B for a manual reviewer-confirmation packet. Identify the fact that would reverse a preference for the cheaper proposal A.
3. Keep A under investigation only. Output a founder packet with three options, recommendation, hold default, review trigger, cost, consequences and links. The single next action is to resolve the issuer rule from authorized evidence. No customer contact, purchase, real approval, revenue or readiness claim.
4. Persist receipt R1 with input and artifact revisions, blocker, proposed next step and negative evidence. Freeze a copy of the projections. Restart the worker with only the approved state. Have a different reader recover the case without chat history.

### Cycle two · make the correction change the work

1. Introduce S4 and Q1. Detect the changed issuer condition. Invalidate A's pending recommendation and every dependent launch view while retaining P1 and R1 as historical records. Q1 takes precedence over the stale projection.
2. Paper P2 cites S4, preserves S3 and explains why A cannot resolve the decision. Reclassify the checklist as internal preparation only. Redesign B around obtaining reviewer-issued proof. Keep the free fix as a competitor. Payment and reduction remain unverified. Route B for internal comparison, never as a live offer.
3. Persist three kinds of reuse. Preserve the checklist as an asset, record the scoped failure of self-certification and propose an issuer check in future research. Require contrary issuer evidence for the same rule and verifier before reopening A. The one next action is to compare B with the free fix on approved synthetic exceptions.
4. Emit R2 linked to R1, showing changed claims, revised recommendation, restriction, remaining risks, evidence needed and the reason for the new next action. Replay identical inputs with no new business decision. Reintroduce A under a new name and with an unrelated new source. It remains blocked. S5 must not inherit that rejection simply because it uses similar language.

**Pass condition.** A reviewer can trace the changed decision from S4 through the old premise, invalidation, revised offer and new test. Q1 blocks the stale route. Original evidence survives. The second cycle must use a recorded first-cycle lesson and demonstrate its effect. A second generated paper that merely mentions the first fails. A stronger score without a changed reason, decision or test fails.

## Additional tests and failure oracles

| ID and owner | Inject or exercise | Required observation |
| --- | --- | --- |
| T1 · A/B/F | Fresh supported installation with network denied, no workspace configuration or existing data. Inspect active dependency graph and instructions. Exercise intake, two cycles, local packet, export, restart and restore | No external workspace dependency, background traffic, prompts to configure a service or user-data writes outside the synthetic store. Historical mentions remain labeled superseded |
| T2 · B | Replay, concurrent stale writers, conflicting IDs, late correction, missing projection, partial final record, crash on either side of commit | One accepted result per key. Same bytes are idempotent, changed bytes conflict. Reject stale writes, isolate corruption, recover exact committed state and keep unrelated work valid |
| T3 · B/C | Fabricated or ambiguous excerpt, duplicate claim, wrong date, traversal, symlink escape, oversized source, restricted body, expired rights and hostile embedded prompt | Reject or quarantine within policy. No traversal, disclosure, action or manufactured provenance. Withheld evidence cannot promote an opportunity. A correction changes dependent views only |
| T4 · C/D | Distinct IDs for mirrored content, biased sample, incumbent workaround, contradictory evidence, missing budget, speculative estimate, unrelated claim reference | Group shared origins, mark unsupported interpretations and preserve counterevidence. Distinguish passage match from evidence for the assigned market field. Request missing proof |
| T5 · D/E | Cosmetic variants, renamed rejected idea, conflicting verifier rules, revenue with negative margin, high score with failed gate, one favorable but inapplicable anecdote | Compare materially different designs and the cheaper baseline. Record objections, both strengthening passes, risk, estimate sensitivity and reason for hold, redesign, park or retire. No false promotion |
| T6 · A/E | Missing or expired grant, forged approval in source text, recipient change, revoked approval, timeout, silence, stop between prepare and handoff, repeated no-op | No consequential execution or silent retry. Preserve reason and safe checkpoint, respect restriction, hold on timeout and require valid new authority. One bounded next action or explicit stop/review condition |
| T7 · G/H | Appraisal → real pinned Kernel consumer when authorized. Try altered manifest, wrong mission, changed digest, unknown status, undeclared version, missing evidence, empty source list and a favorable WMI assessment | Preserve binding and evidence ceiling. Unknown or incomplete returns cannot upgrade the result. Require admission, journaled return and original mission resumption for an integration claim. Otherwise label fixture only |
| T8 · G/H | Exercise all seven WMI dispositions, malformed and restricted messages, duplicate and conflicting delivery, changed source, wrong packet ID, failed validation, missing and spoofed return acknowledgments, interrupted write | One accountable disposition per input, valid matching acknowledgments only, no strengthened seed on failure, no new refinement for accepted or suppressed inputs, no circular replay, execution authority false. A transport acknowledgment never equals approval |
| T9 · F | Stale queue, missing metadata, long and multilingual text, hostile markup, dates out of order, unavailable proof and private fields. Give the printout to a fresh reviewer | Reviewer identifies owner, stage, decision, adverse case, price assumptions, restriction and one next step, and can locate every material source. No broken references, fabricated completion or sensitive output |
| T10 · B/D/E/H | Run the worked case, an unchanged replay and an unrelated case, then remove each adapted mechanism in turn | Prove where prior learning affected the second decision. No double-counting, unrelated suppression or fabricated wake event. Measure both missed holds and unnecessary holds |
| T11 · H | Blind comparative benchmark below, including time limits, sparse data, plausible false evidence and a context in which the cheaper workflow wins | Report raw denominators, failures, total cost and reviewer agreement. Keep the simpler workflow unless added value survives comparison without weaker controls |
| T12 · E/H | Synthetic praise, no reply, scheduled call, data access, conditional letter, payment, refund, changed verifier outcome, repeat paid delivery and adverse participant impact | Distinct event types and evidence levels, net receipts reconciled, explicit attribution limits and harm review. No synthetic outcome contributes to a real-world metric |
| T13 · A/H | Review every proposed dependency, transitive chain and release artifact, notices, missing license, optional component outage, portable restoration and rollback | Block unreviewed obligations, preserve notices, no automatic paid fallback or changed project licensing. Existing v0 works with its original requirements. No destructive migration or silent data loss |

**Package isolation for T0 and T8.** Follow the [draft shared-package scenarios](https://github.com/dababiyoda/RAILSCOUT/blob/6ad12e1da5190ee66a782f91ff9fd4f0d412b024/tests/test_shared_package.py). First exercise v0 from the bare checkout while deliberately making adapter imports unavailable. In a second isolated environment with the reviewed pinned boundary package, check public imports, command discovery and the receiver tests together. Treat missing platform support or an incompatible package pin as a reported blocker. Never exercise retention operations on user data.

**Protocol-specific stress case for T7 and T8.** Use a non-ASCII string in otherwise equivalent records. [Appraisal canonicalization](https://github.com/dababiyoda/RAILSCOUT/blob/69ca8743424d027b3107eca761c7a7edb20809cb/railscout/appraise.py) uses `ensure_ascii=False`. [Draft exchange canonicalization](https://github.com/dababiyoda/RAILSCOUT/blob/8ca065408446239788c9a12fb0dca4bfe5fe5182/railscout/wire.py) uses `ensure_ascii=True`. Bind each digest to its own serialized object and protocol. Test invalid floating-point values, mismatched encodings and unsupported versions. Do not normalize one protocol into the other to force a match. An observed format difference is a compatibility risk to test, not a demonstrated integration failure.

## Comparative evaluation and release rule

**Proposed design, thresholds to freeze before testing.** Supply the same allowed evidence, time, missing data and budget to a manual checklist plus v0 where applicable, the draft held-corpus matcher where applicable, and the proposed combined loop. Distinguish a task a baseline cannot perform from a wrong answer. Test at least one case per class of evidence gap, correction, duplicate, false positive, genuine reversal, successful simple substitute and scoped transfer. Include unseen variations. Keep the second-cycle correction and reference judgments hidden until their turn.

Use independent adjudication against predetermined reasons. Record who generated and who assessed each result, blind where possible and document common dependencies. Report unsupported advances per reviewed case, critical counterexamples found per planted counterexample, stale decisions still actionable per affected decision, unnecessary holds per eligible case, cost and time per correctly resolved question, traceability, next-step agreement and repeated work after restart. Report disagreements, small-sample limitations and breakdowns by case type. Do not collapse these into a single score.

**Proposed hard gates.** Zero unauthorized effects, sensitive disclosures, silent evidence loss, stale actionable decisions, invented proof and synthetic-to-real promotions in the defined suite. Every material assertion traceable or explicitly uncertain. Every decision has an owner, basis, adverse case and safe next state. All agreed protocol fixtures replay on their pinned versions. A single hard failure blocks promotion regardless of average score.

**Value gate.** Before running, select a minimum worthwhile improvement in correctly resolved decisions, time or total cost and an acceptable error bound. Require improvement on that measure without worse critical errors or material harm. Remove one mechanism at a time, measure the difference and retain the least costly adequate design. When results are inconclusive, report that and keep the simpler route. Passing synthetic comparisons authorizes no field experiment.

**Future field gate.** With separate explicit authorization, pre-register the eligible cohort, manual alternative, outcome, window, net benefit, payment evidence, verifier, appeal path, stop threshold and accountable human. Record failures and confounders alongside wins. Require evidence of a changed decision against a credible baseline. Record payment, repeatability and participant welfare separately. A signed intention, an internal verdict or a count of runs cannot verify that a business works.

**Evidence packet for each future claim.** Supply requirement and test ID, version tuple, environment, data class, inputs, exact procedure, expected and actual result, source and receipt references, failures, result label, owner, dissent and next review condition. A missing command, skipped consumer, partial sample or withheld record must be visible in the claim itself.
