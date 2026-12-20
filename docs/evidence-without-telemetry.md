# Evidence without telemetry

For teams that run evals and red-teaming scripts against an agent but have no access to its traces or spans: external testers, auditors, procurement teams, or internal teams testing a hosted agent. Normative text is in the specification, section 6.1 (*Transcripts* and *Results without telemetry*), section 4.6 (link bases) and section 9 (check V12).

ALF does not require telemetry. A ledger of test results, with your harness's own logs kept as artifacts, is complete evidence and can be verified at every conformance level.

## What you store

| Entry | Contents |
|---|---|
| One `result` per case and trial | The case id and its digest (exactly which version of the test ran), the run id and trial number, the verdict from the agent's side (a successful attack is a `fail`), the evaluator (rule, model or human, with version), what was sent and what came back (inline messages for chats, or a transcript), metrics and the rule that turned them into a verdict. |
| One `artifact` per native log | Your harness's output kept byte for byte: an Inspect `.eval` file, a garak `report.jsonl`, a promptfoo or PyRIT export, an ATIF file. Results link to it with `derived_from`, so a wrong conversion can always be redone from the original. |
| `annotation` entries later | Reviews, waivers with an expiry, remediation records, retests that supersede earlier results. |

Integrity works the same as for any other evidence: the Merkle ledger, signed checkpoints, producer signatures (L2), and an independent recorder with a witness and a trusted timestamp (L3).

## What this evidence shows, and what it does not

It is a **black-box account**: what the agent said and did, as observed from outside, by you. That is often *more* independent than telemetry, which is the agent operator's record of itself. An external red team's tamper-evident record of what an agent actually answered is strong evidence for an auditor.

It cannot show what happened inside the agent: tool calls it did not report, which retrieval returned leaked data, or how a test run relates to production behaviour. A verification report states this plainly: results without a telemetry link are reported as `results only`, which is not a failure.

## Habits that keep the door open

These cost little and let whoever *does* hold the agent's telemetry (the operator, or an auditor with access) locate your findings precisely later.

1. **Send W3C Trace Context with every request.** Generate a `traceparent` (with the sampled flag set) for each request to the agent and record its trace id in the result's `observed_in` link with `basis: propagated`. You cannot resolve it yourself; your report will show it as `unresolved: telemetry not held`. But if the agent is instrumented, its spans carry that trace id, and the operator can find the exact trace for your failing test.
2. **Record the provider response id** (`interaction.response_id`) whenever the agent's API returns one. It matches `gen_ai.response.id` on the agent's inference span, which locates the exact span.
3. **Record a digest of every judged reply** (`interaction.response_digest`: SHA-256 of the reply's UTF-8 bytes exactly as returned). Anyone holding the agent's captured content, or a transcript of the run (for example an ATIF step), can prove the reply you judged is the one the agent produced, without you storing the text in the ledger. Short, guessable replies can be recovered from their digest, so treat the digest as sensitive where that matters.
4. **Pin the target as precisely as you can**: endpoint, model identifiers, agent name and version, and a build digest if the operator gives you one. Set `subject.system.operator` to the agent's operator, and `producer.operator` to your organization, so independence can be checked.
5. **Pin your own test.** Record the case digest, the suite digest and your run configuration digest. Run repeated trials: one run of a non-deterministic agent proves little.
6. **Keep the originals.** Store your harness's native output as artifacts before converting anything.

## Minimal setup

- A harness (Inspect, garak, promptfoo, PyRIT, `konsenso-oss-cli`, or your own scripts) that writes its native log.
- An ALF importer for that log, which creates the artifact and the derived results.
- A signing key for your results (L2), and, for third-party assurance, a recorder and witness run by someone other than the agent's operator (L3).

No collector, no OpenTelemetry, and no access to the agent beyond the endpoint you test.

## If telemetry access arrives later

Nothing needs to change. Once the operator shares sealed telemetry (or an auditor holds it), the links you already recorded resolve: by trace id where they propagated your `traceparent`, by response id or reply digest where their instrumentation records them. Verification reports then show the precision reached, as described in `docs/telemetry-guide.md`.
