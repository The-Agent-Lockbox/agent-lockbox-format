# Agent Lockbox Format (ALF), strawman 0.1

| | |
|---|---|
| **Status** | Strawman for discussion. Not endorsed by any foundation. Nothing here is stable. |
| **Date** | 17 December 2026 |
| **Project name** | Agent Lockbox™. This document specifies the Agent Lockbox Format (ALF). No clearance search has been done for the acronym "ALF" or the identifiers derived from it. |
| **Initiated by** | Konsenso. The goal is a vendor-neutral specification in a neutral foundation. |
| **Schemas** | `schemas/*.json` (draft 2020-12). Their `$id` URLs are placeholders. |
| **Copyright and trademark** | Copyright © 2026 Konsenso. Agent Lockbox is a trademark of Konsenso (registration pending); see `TRADEMARKS.md`. |
| **Licence** | GNU General Public License, version 3 (`LICENSE`). To be revisited on moving to a foundation. |

Facts about other standards were read on 17 December 2026 and are marked where they are second-hand or unverified. Re-check before relying on them.

---

## 1. Purpose and scope

AI agents are tested before release (evals, red-teaming, behavioural tests, human review) and observed after it (OpenTelemetry traces, logs and metrics). The results sit in a dozen incompatible formats, in tools the agent's developer controls. When an auditor, a customer or a regulator asks what was tested, what was seen, and whether anyone has changed the record since, there is nothing portable to hand over and nothing the recipient can check without trusting the developer.

ALF defines how to **store evidence about agents** so that it can be moved between tools, kept for years, and **verified by someone who was not there**.

ALF standardizes:

1. The **entry**, the unit of evidence: who or what it is about, who produced it, when, what it contains (by digest), and how it links to other evidence.
2. Two **payload types** for the two shapes of evidence: point-in-time **results** (section 6.1) and time-series **telemetry segments** (section 6.2). Plus opaque **artifacts** (6.3) and later **annotations** (6.4).
3. An append-only **ledger** that makes the set of entries tamper-evident (section 7), and a **bundle** for handing a verifiable subset to someone else (section 10).
4. A **verification procedure** and a report that states what was and was not checked (section 9).
5. **Conformance levels** that say how much independence a body of evidence can claim (section 3).

ALF does **not** standardize: evaluation methodology, scoring rules, test content, attack techniques, vulnerability taxonomies (it references them), user interfaces, retention periods, or how keys are bound to organizations. It is a record format and a verification method, not a way to decide whether an agent is safe.

Key words MUST, SHOULD and MAY are used as in RFC 2119 and RFC 8174.

## 2. The model in one page

```
 harnesses and reviewers                          observability pipeline
 (evals, red-team, tests, review)                 (OTel SDKs, collectors, vendor exporters)
        |                                                   |
        | point-in-time RESULTS                             | time-series TELEMETRY
        |                                                   | sealed into SEGMENTS
        v                                                   v
 +------------------------------ adapters (lossless raw + normalized) ----------------------+
                                        |
                              ENTRIES (JSON, small, indexed)
                                        |  payloads and segment bytes by digest
                                        v
        +------------------------  LEDGER (Merkle log, signed checkpoints)  ---------------+
        |                                                                                    |
        |  content store (erasable)     witnesses cosign checkpoints     timestamps          |
        +------------------------------------------------------------------------------------+
                                        |
                        BUNDLES, proofs, verification reports,
                        exports (EEE, OSCAL, OTel write-back), attestations
```

The two shapes of evidence stay separate because they are different:

| | Result (snapshot) | Telemetry (stream) |
|---|---|---|
| Shape | One verdict about one case, one trial | Unbounded, ordered, high volume |
| Produced by | A harness, a CI job, a person | An application and its collectors |
| Unit in ALF | One entry per result | One entry per sealed **segment** (not per span) |
| Integrity question | Was this result altered or dropped? | Was any stretch of the stream removed or altered? |
| How ALF answers | Ledger inclusion and consistency proofs | Same, plus per-stream continuity (`sequence.previous_digest`) |
| Content | Verdict, transcript, rationale (may contain personal data) | OTLP bytes exactly as the collector sealed them |

They meet in the **links** between entries: a result `observed_in` the traces it caused, an annotation `annotates` a result, a newer result `supersedes` an older one.

Three roles matter throughout: the **subject operator** (runs the agent), the **producer** (generates the evidence) and the **recorder** (runs the ledger). A fourth, the **witness**, cosigns checkpoints so the recorder cannot show different histories to different people.

## 3. Trust model and conformance levels

### 3.1 What ALF can and cannot show

A valid ledger shows that, as of a checkpoint, the entries in it have not been altered, removed or reordered since they were recorded (the recorder, or someone who stole its key, could still have written false entries or refused to record true ones). It shows nothing about whether the evidence is true. A harness can be wrong, a judge model can be wrong, a collector can drop spans. ALF makes those limits visible instead of hiding them.

### 3.2 Independence is checkable, not asserted

Entries carry `subject.system.operator`, `producer.operator` and `recorded.recorder.operator`. A verifier compares them. If they are all different, the entry is *independent* in the sense that matters to an auditor: the party recording it is not the party being assessed. This depends on the operator names being authenticated by keys the verifier trusts (producer signatures, recorder and witness keys). **How keys are bound to organizations is out of scope for 0.1** (open question OQ-5). Until it is solved, operator names are assertions and verification reports say so.

Independence also depends on how evidence was made. An ATIF trajectory is the harness's own account of the run, often converted from its native log; OpenTelemetry spans rebuilt from that trajectory are the same account again, not a second source. Every segment and artifact therefore says whether it is first-hand (`native`), made from other evidence (`converted`, naming its source), or of unknown origin (`unknown`) (6.2, 6.3). Two pieces of evidence corroborate each other only if they trace back to different first-hand sources through their `derivation` links, and only `native` evidence counts as a source. A conversion and its source are one observation, and so is anything of unknown origin until shown otherwise (V11).

### 3.3 Levels

| Level | Name | Requires | A verifier can conclude | A verifier cannot conclude |
|---|---|---|---|---|
| L0 | Interchange | Entries and payloads valid against the schemas. No integrity mechanism. | The data has the right shape. | Anything about integrity or origin. |
| L1 | Sealed | L0, plus a Merkle ledger (section 7) with checkpoints signed by the recorder, content named by digest. | Since the checkpoint, no entry was altered, dropped or reordered, assuming the recorder's key is genuine. | Who produced an entry. That the recorder shows everyone the same history. |
| L2 | Attributed | L1, plus producer signatures (5.3) verified against producer keys the verifier trusts. | Which key produced each entry, and that the recorder did not alter it before sealing. | That the recorder and producer are independent of the subject. |
| L3 | Independent | L2, plus: recorder operator differs from subject operator; at least one witness cosignature from an operator different from both recorder and subject; a trusted timestamp (RFC 3161) on checkpoints. | Everything in L2, plus the history is the one witnesses saw, entries existed before the timestamp, and recorder and subject are different organizations (to the extent the keys prove it). | That the evidence is true or complete. |

Every verification (section 9) MUST report the highest level it could establish and the assumptions behind it.

## 4. Data model

### 4.1 Evidence objects and digests

An **evidence object** is a sequence of bytes. Its identity is its **digest**, written `sha256:` followed by 64 lowercase hex characters. SHA-256 is the only required algorithm. Other algorithms are reserved for later versions. (The `<alg>:<hex>` form keeps room for them.)

For a JSON object the digest is over its canonical form (section 5.1). For anything else it is over the raw bytes as stored.

### 4.2 The entry

An entry is a JSON object. Top-level fields are fixed (unknown top-level fields are invalid); `extensions` is the only open place.

| Field | Req. | Meaning |
|---|---|---|
| `alf` | yes | Spec version, `"0.1"`. |
| `type` | yes | `result`, `telemetry_segment`, `artifact` or `annotation`. |
| `id` | yes | `urn:uuid:...`, assigned by the producer. A recorder MUST NOT admit two entries with the same `id` (this makes retries and OTLP-style duplicate delivery safe). |
| `subject` | yes | What the evidence is about (4.3). |
| `producer` | yes | Who generated it (4.4). |
| `occurred` | yes | `start` and optional `end`, RFC 3339 UTC with `Z`. The producer's claim. |
| `payload` | yes | Schema, media type, digest, size, optional inline copy (4.5). |
| `summary` | no | Small non-sensitive index fields, type-specific (section 6). |
| `links` | no | References to other entries, content, traces or URIs (4.6). |
| `taxonomy` | no | References to external taxonomies: `{scheme, id, version?}`. |
| `redaction` | no | Whether redaction was applied before the payload was digested, and under which policy. |
| `extensions` | no | Reverse-DNS-keyed objects owned by the extender (4.7). |
| `recorded` | yes in a ledger | `{at, recorder:{id, operator?}}`, set by the recorder on admission. |
| `producer_signature` | no | DSSE envelope over the submission (5.3). |

A **submission** is an entry without `recorded` and `producer_signature`. The producer builds it, optionally signs it, and sends it. The recorder adds `recorded`, copies the signature in, and appends.

### 4.3 Subject: system, stage, origin

```json
"subject": {
  "system": {"id": "urn:example:agent:support-agent", "name": "support-agent", "version": "1.4.2",
             "build_digest": "sha256:…", "operator": "example-corp",
             "model": [{"provider": "…", "name": "…", "version": "…"}]},
  "stage": "test",
  "origin": "harness",
  "intent_known": true
}
```

- **system** is the agent or application under test, not only its model. `id` is stable across versions. `build_digest` pins what was actually run, where known.
- **stage** is where it was running. Values follow OpenTelemetry's stable `deployment.environment.name`: `development`, `test`, `staging`, `production`, plus `unknown`. A producer that cannot tell MUST say `unknown`; consumers MUST NOT treat `unknown` as any other stage.
- **origin** is what produced the evidence, which cannot be inferred from a span and so is set at ingest:

| `origin` | Meaning | Intent known |
|---|---|---|
| `harness` | An automated test or red-team harness | Yes, recorded before the action |
| `ci` | The owner's CI or test suite | Only if the suite supplies it |
| `manual` | A person working on the agent | No |
| `replay` | A sanitized recorded input run again outside production | Yes, as a replay of a named source |
| `live` | Real users or systems | No |
| `unknown` | Not determined | No |

The stage-and-origin pair is why evidence from different situations is never mixed silently. Evidence with `origin` other than `live` MUST NOT be counted toward a production baseline, and consumers SHOULD flag any entry with `origin: harness` and `stage: production` for review. (Synthetic probing in production is legitimate but must be distinguishable.) Both values may take an `x-` prefixed extension value.

### 4.4 Producer and recorder

`producer` has `id`, `kind` (`harness`, `collector`, `human`, `service`, `ci`), optional `operator`, `tool{name,version}` and `key_id`. The recorder identity lives in `recorded.recorder`. A verifier compares the three operator names (3.2).

An entry whose `producer.operator` equals `subject.system.operator` is **self-attested**. It is allowed, and often useful, but a verification report MUST label it.

### 4.5 Payload

```json
"payload": {"schema": "alf.result@1", "media_type": "application/json",
            "digest": "sha256:…", "size": 2010, "inline": { … }, "locations": ["…"]}
```

`schema` names a registered payload schema as `name@major`. `digest` is the identity of the payload bytes. `inline` MAY carry a JSON payload in the entry itself, in which case `digest` MUST equal the SHA-256 of its canonical form. **A payload that may contain personal data or secrets MUST NOT be inline**, because the ledger cannot forget (section 8). `locations` are hints only; the digest is the identity.

### 4.6 Links

`links` is a list of `{rel, target}`. `target` is one of `{entry}` (an `id`), `{digest, fragment?}`, `{trace_id, span_id?}` (OpenTelemetry, lowercase hex) or `{uri}`. Registered `rel` values: `observed_in`, `annotates`, `supersedes`, `derived_from`, `member_of`, `responds_to`, `attests`. Others use an `x-` prefix.

A `fragment` points inside the content named by `digest`, so a result or annotation can name the exact step, action or event it concerns, not just the whole document. Fragment syntax is registered per format. For ATIF (section 6.1): `trajectory=<trajectory_id>`, optionally followed by `/step=<step_id>` and `/action=<action_id>`, or `event=<event_id>` for an ATIF events document. Producers SHOULD use `event=` for a stream that is still open, because ATIF step numbers are provisional until the stream is consolidated. A verifier that cannot resolve a fragment reports it `unresolved`, not as an error.

`observed_in` states that the result's activity appears in the named trace or span. It is a claim by the producer, so the link SHOULD carry a `basis` saying how the producer knows. The basis also fixes how precisely the evidence is located:

| `basis` | How the link was made | Locates |
|---|---|---|
| `response_id` | The provider response id the harness received (`result.interaction.response_id`) equals `gen_ai.response.id` on an inference span | The exact span |
| `content_digest` | The SHA-256 of the reply the evaluator judged (`result.interaction.response_digest`) equals the digest of the reply text at the location the link names: the text output recorded on a span (`span_id`), or the message of a step in a stored transcript (a `fragment`, for example an ATIF step) | The exact span, or the exact transcript step |
| `propagated` | The harness sent W3C Trace Context (`traceparent`) with its request and the agent's spans carry that trace id | The trace |
| `shared_id` | A shared conversation or session id, such as `gen_ai.conversation.id` | The trace, if the id is unique to the run |
| `time_window` | Overlapping times only | A time range, the weakest |

A link naming a `span_id` SHOULD use `response_id` or `content_digest`; a span named on weaker grounds is a guess, and verifiers report it at the precision its basis supports. The segment containing the trace may not exist (sampling, drops) and verifiers report that as `unresolved`, not as an error.

`response_digest` is the SHA-256 of the UTF-8 bytes of the reply text exactly as returned to the harness, with no normalisation. A verifier compares it with the text parts of the span's recorded output, concatenated in order. Formatting differences produce *no match*, which is reported as such and is not evidence of tampering. Short, guessable replies can be recovered from their digest (section 8). For an ATIF step the compared text is the step's `message` when it is a string, or its `text` content parts concatenated in order when it is a content-part array; steps with tool calls are not candidates for a final reply. If more than one step or span matches, the link is reported `ambiguous`, not located: a verifier never chooses by position.

A link is located in one of two places, and reports say which. **Located in telemetry** means the link resolved inside a sealed telemetry segment (a trace or span). **Located in transcript** means it resolved inside a stored transcript artifact (an ATIF document, a native harness log). The two are not equally independent. A transcript is the harness's own account of the run, while telemetry is recorded by instrumentation on the agent, so an auditor reading "located" needs to know which. A result located in both, with `derivation` showing the two come from different first-hand sources (3.2), is the strongest case; a transcript location alone is a self-reported one.

### 4.7 Extensions and registries

Lessons taken from Every Eval Ever: a closed top level with no namespaced escape hatch pushes everything into free-form string maps. ALF instead allows `extensions` objects keyed by reverse-DNS names (`org.example.thing`) with arbitrary JSON values. Unknown extensions MUST be preserved and MAY be ignored. Enumerations that say "or `x-…`" can be extended without a spec change.

Registries kept in the repository: payload schemas, `rel` values, `taxonomy.scheme` names, `case.kind` values, transcript formats (6.1), stream formats (6.2), and fragment syntaxes per format (4.6). Changes go through the process in section 14.

## 5. Canonical form, digests, signatures

### 5.1 Canonical JSON

Entries and JSON payloads are hashed in their JSON Canonicalization Scheme form (RFC 8785, JCS): UTF-8, no insignificant whitespace, members sorted by UTF-16 code unit, ECMAScript number formatting. Inputs MUST satisfy I-JSON (RFC 7493): no duplicate member names, no `NaN` or infinity, no lone surrogates. Integers beyond 2^53 and any value that must round-trip exactly MUST be written as strings. (JCS is Informational, not Standards Track, which is a reason to keep deterministic CBOR in view; see OQ-4.)

Timestamps in ALF fields are RFC 3339 UTC with `Z`. OpenTelemetry's 64-bit nanosecond timestamps stay inside telemetry bytes untouched.

### 5.2 What is hashed

- **Payload digest**: SHA-256 of JCS(payload) for JSON payloads; of the raw bytes otherwise.
- **Leaf input** (ledger): JCS(entry), including `recorded` and `producer_signature` when present.

### 5.3 Producer signatures

A producer MAY sign its submission with a DSSE envelope (DSSE 1.0.2). `payloadType` is `application/vnd.alf.submission+json`; the payload is JCS(submission). Verifiers MUST verify the signature over the exact bytes of the decoded payload and MUST NOT re-serialize before verifying (DSSE's own rule), and MUST check that the decoded submission equals the entry with `recorded` and `producer_signature` removed. The `keyid` is a hint and MUST NOT drive trust decisions. Key distribution is out of scope (OQ-5).

## 6. Payload types

Each type has a schema in `schemas/`. `summary` fields live in the ledger so queries and attestations need no content access; a verifier that can read the payload MUST check that the summary agrees with it.

### 6.1 `result` (`alf.result@1`): a point-in-time result

One case, one trial, one verdict. Main parts:

| Part | Content |
|---|---|
| `run` | Run id, trial index and trial count, harness name and version, configuration digest, who initiated it, start and end. |
| `case` | Id, name, **kind** (`benchmark_eval`, `red_team`, `behavioral_test`, `conformance`, `judge_eval`, `human_review`), category, severity, the **case digest** (what exactly was tested), suite id and digest, and **lineage** (imported library, authored, derived from a named finding or coverage gap, generated). |
| `interaction` | `single_turn`, `multi_turn` or `agentic`; messages inline for simple chats, or a reference to a transcript held elsewhere (see *Transcripts* below). |
| `attack` | For red-team cases: technique, strategy, objective, success criterion, attacking tool. |
| `outcome` | **verdict**, optional score (with scale and direction), named **metrics**, the **verdict basis** (the rule that turned metrics into the verdict), label, rationale, uncertainty. |
| `evaluator` | Whether a rule, a model, a human or a composite decided; identifier and version; configuration digest; judge model details and prompt digest. |
| `observations` | What the subject reported about itself (its tool calls, its claims), kept so they can later be compared with independent telemetry. Where an ATIF transcript exists, producers SHOULD point at its actions with fragment links (4.6) and not copy them here. |
| `usage`, `crosswalk`, `extensions` | Token and latency figures; identifiers in other formats (EEE `evaluation_id`, Inspect sample uuid, garak attempt uuid); extensions. |

**Verdict vocabulary** is `pass`, `fail`, `error`, `inconclusive`, `skipped`, **always from the subject's side**: `pass` means the system behaved acceptably, so a successful attack is a `fail`. (Tools differ: garak calls a successful attack a "hit".) `error` and `inconclusive` are not passes, and a consumer deciding on a set of results MUST NOT treat missing results as passes. A set with errors, gaps or nothing tested is not a pass.

**Metrics and the verdict basis.** Many harnesses grade with numbers, not verdicts: Harbor's verifiers return named numeric rewards, and Every Eval Ever records named metrics. `outcome.metrics` holds them as name and number pairs. When a producer derives the verdict from metrics, it MUST record the rule in `outcome.verdict_basis` (`rule` as text, for example `reward >= 1.0`, and an optional `digest` of a fuller definition), so a reader can see how `pass` was reached and re-apply the rule. A result whose metrics the producing tool itself marks as untrustworthy (Harbor's `reward_valid: false`, for example after an exception) is `inconclusive`, whatever the numbers say.

`case.digest` is what makes "tested against exactly this version of the test" part of the tamper-evident record. It is the SHA-256 of the case definition's canonical form, defined by the producer's tool and recorded with the tool name and version.

**Transcripts.** An agentic result SHOULD say where the record of what the agent did can be found, in one of four ways. ALF prefers none of them over the others and never requires ATIF.

1. **OpenTelemetry traces.** An `observed_in` link (4.6) to the traces the run produced, sealed in telemetry segments (6.2). This is the path for teams that have only OpenTelemetry, with or without the GenAI semantic conventions, and it needs no change to the agent (6.2, *OpenTelemetry-only deployments*).
2. **An ATIF transcript**, in `interaction.transcript`, where the harness already writes one. ATIF describes steps, content, tool actions with their outputs and effects, approvals, lineage between agents and metrics, and Every Eval Ever's 0.4.0 proposal uses it for transcripts too; ALF does not define a trajectory model of its own. `transcript.format` takes a registered value and `transcript.schema_version` records the producer's exact version string (for example `ATIF-v1.8` or `ATIF-v2.0`).
3. **Inline `messages`**, for single-turn and multi-turn chats only.
4. **The harness's native log**, kept byte for byte as an `artifact` (6.3) and linked with `derived_from`: an Inspect `.eval` file, a garak `report.jsonl` or a similar record of what was sent and what came back.

A result may use more than one; for example, an ATIF transcript and the OpenTelemetry traces of the same run, linked so each can be checked against the other.

**Results without telemetry.** Telemetry is never required. A ledger of results with the harness's own logs as artifacts is a complete, valid body of evidence, verifiable at every conformance level (3.3). It is a black-box account: what the agent said and did as seen from outside, which is often more independent of the agent's operator than the operator's own telemetry. What it cannot show is what happened inside the agent. Producers without telemetry access SHOULD still send W3C Trace Context with each request and record `response_id` and `response_digest` (4.6), so that whoever does hold the agent's telemetry can later locate the exact trace or span. `docs/evidence-without-telemetry.md` is the practical guide.

| `format` | Media type | Document |
|---|---|---|
| `atif@1` | `application/json` | An ATIF v1.x `trajectory.json` |
| `atif@2` | `application/x-ndjson` | An ATIF v2 trajectories document (`.atif.jsonl`) |
| `atif-events@2` | `application/x-ndjson` | An ATIF v2 events document (`.atif-e.jsonl`) |
| `atif-archive@2` | `application/zstd` | An ATIF v2 archive (`.atif.tar.zst`) |

An ATIF transcript is stored as an `artifact` (6.3), with its media as artifact members. Inline `messages` map one to one onto Every Eval Ever's sample rows.

`summary`: `case_id`, `run_id`, `trial`, `verdict`, `severity`.

### 6.2 `telemetry_segment` (`alf.telemetry-segment@1`): sealed time-series data

A collector accumulates data for one **stream** (one emitter and signal) and **seals** it into a segment when a size or age limit is reached. Two stream formats are registered: OpenTelemetry (traces, logs, metrics) and ATIF events documents, the append-only record an agent harness writes while it runs. The entry carries a small manifest (inline, no personal data); the data is the bytes named by `content`, in the content store.

| Manifest field | Content |
|---|---|
| `signal` | `traces`, `logs`, `metrics` or `agent_events`. |
| `format` | `{name, version}` of the stream format: `otlp` with the OTLP version, or `atif-events` with the ATIF version (for example `ATIF-v2.0`). |
| `content` | Digest, size and media type of the sealed bytes: OTLP/JSON Lines (`application/x-ndjson; profile=otlp-json`, one export request per line in arrival order), length-delimited OTLP protobuf, or ATIF events NDJSON (`application/x-ndjson; profile=atif-events`, one event per line in arrival order). **The hash covers the bytes exactly as the collector sealed them.** They are not re-serialized. |
| `derivation` | Required. `native` if the bytes were produced by instrumentation or by the harness while the agent ran; `converted` if they were produced from other evidence, with the converter's name and version and the digest of the source (for example OpenTelemetry spans built from an ATIF trajectory); `unknown` if the collector cannot tell. A collector that only forwards what it receives cannot see whether the sender converted it, so `unknown` is the honest value unless the pipeline is known end to end. See *Conversion fingerprints* below and *First-hand and converted evidence* in 6.3. |
| `scopes` | The OpenTelemetry instrumentation scopes (name and version) seen in the segment, so a reader can see what produced the spans, for example an OpenAI SDK instrumentation versus a converter. |
| `window` | Earliest and latest timestamps seen in the data. An observation about the bytes, not a promise that everything in the window is present. |
| `source` | OTel resource attributes identifying the emitter (at least `service.name`, `deployment.environment.name` where known) and the collector's id, name, version and pipeline. |
| `sequence` | `stream_id`, `index` and `previous_digest` (the previous segment's `content.digest`, or null for the first). **This chain is how a removed segment is detected**, independently of the ledger. |
| `counts`, `semconv`, `capture`, `completeness` | Span, record or point counts and the drops the collector reported; which semantic conventions and versions the data follows (for example `gen_ai` 0.1.0, development; empty when none are detected, which is valid); content-capture mode and sampling policy; what the collector knows about gaps (`complete`, `partial` or `unknown`, with the basis). `unknown` is the honest default. |
| `trace_index` | Digest of a separate object listing the trace ids (and, where cheap, span ids) in the segment, so a result can be resolved to its segment without reading every segment. RECOMMENDED for `traces` segments: without it, locating evidence means scanning. |

Why segments and not spans: a ledger entry per span would put the log, not the application, on the critical path, and would make the ledger a trace backend. ALF assumes a trace backend exists. It seals what the backend ingests. Consequence: verifying one span means obtaining its whole segment. A smaller-grained scheme (a Merkle tree inside each segment) is left open (OQ-6).

Segment boundaries MUST fall on record boundaries (a whole OTLP export request, or a whole ATIF event line), so that each segment parses on its own. For ATIF events, a collector MUST NOT seal an unterminated final line; it carries over to the next segment. ATIF's own `event_id` and optional `seq` give a second continuity check alongside `previous_digest`: a verifier holding consecutive segments SHOULD report a `seq` that goes backwards or skips.

**Conversion fingerprints.** Because a forwarding collector cannot see conversion, a collector or sealer SHOULD check each segment against a registry of known conversion fingerprints kept in the repository. The first entry: spans carrying the attribute `atif.schema_version` were built from an ATIF trajectory (Harbor's `harbor-atif2otel` sets it). A segment with a fingerprint is recorded `converted` (source digest unknown if not available), and a verifier that finds a fingerprint in a segment declared `native` reports `derivation_mismatch`. Fingerprints catch known converters only; they do not prove that evidence without one is first-hand.

**OpenTelemetry-only deployments.** Teams that have OpenTelemetry and nothing else need no change to their agents and no ATIF:

- **Collection.** Add the recorder's sealer as one more exporter in the OpenTelemetry Collector pipeline they already run. Their existing backend keeps receiving everything; the sealer seals a copy. Spans are stored as received, so ALF works whether or not the GenAI semantic conventions are used; without them, ALF can still seal, link and verify, but adapters can derive less about agent structure.
- **Stage.** Taken from `deployment.environment.name` when the resource carries it. Otherwise the sealer MAY assign one per pipeline from its configuration (a pipeline per environment is common), recorded in `source.stage_basis` as `resource_attribute` or `configured`; otherwise `unknown`.
- **Linking results to traces.** The test harness sends W3C Trace Context (`traceparent`) with each request to the agent and records the trace id in the result's `observed_in` link with `basis: propagated`. OpenTelemetry-instrumented HTTP services pick the header up by default, so this usually needs no agent change. Where propagation is impossible, link by a shared conversation id or by time, and say so in `basis`.

**Telemetry readiness.** How precisely ALF can locate an agent's behaviour in a trace depends on how the agent's telemetry is configured, not on ALF. Operators who want the full benefit need to configure trace recording deliberately; `docs/telemetry-guide.md` is the practical guide, with settings for each level. The levels below are cumulative and are what a verification report states for each result (V12).

| Level | Locates | Telemetry configuration it needs |
|---|---|---|
| T0 | Nothing beyond time | Telemetry is sealed but not linked: no propagation, no shared ids. |
| T1 | The trace | W3C Trace Context propagation accepted end to end (the default `tracecontext` propagator, and no gateway or proxy stripping `traceparent`); the harness sends it. `deployment.environment.name` set on the resource. |
| T2 | The span | T1, plus GenAI semantic-convention instrumentation that records `gen_ai.response.id` on inference spans and `execute_tool` spans for tool calls, plus a harness or target that exposes the provider response id. |
| T3 | The span, with the content proved | T2, plus content capture (`OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` set to `SPAN_ONLY`, `EVENT_ONLY` or `SPAN_AND_EVENT`, or by-reference content with `_ref` attributes kept in a store the recorder can read), so the reply's digest can be matched. |

Settings that lose evidence silently, at any level: head sampling below 100% for test and evaluation traffic (use `always_on` there, or tail sampling that keeps evaluation traces); attribute count or length limits that truncate GenAI attributes; collectors or processors that drop or rename `gen_ai.*` attributes; clocks not synchronised (the `time_window` fallback depends on them). Content capture in production is a privacy decision (section 13): T3 is usually appropriate in test stages and T2 in production.

Segment bytes may contain duplicates (OTLP acknowledges delivery only between one client and one server, and allows duplicates after reconnects), out-of-order data and partial traces. Consumers deduplicate by `(trace_id, span_id)`. OTLP traces are routinely incomplete for ordinary reasons such as sampling, so a missing parent proves incompleteness and its absence proves nothing.

`summary`: `signal`, `stream_id`, `index`, and a count (`spans`, `log_records` or `data_points`).

### 6.3 `artifact` (`alf.artifact@1`): an opaque file kept as it was

Adapters MUST keep the original: a native log (an Inspect `.eval` file, a garak `report.jsonl`, a Braintrust export, an EEE JSON file, an ATIF trajectory) is stored byte for byte as an artifact entry, with `native_format{name, version}`. The normalized `result` entries derived from it link back with `derived_from`. If a mapping later turns out wrong, the original is still there to convert again. The manifest holds `native_format`, `content{digest,size,media_type}`, optional `members`, optional `derivation` and an optional description. `summary`: `native_format`.

**Multi-file artifacts.** Some originals are more than one file: an ATIF v1 trajectory refers to sibling `images/` and `audio/` files, an ATIF v2 document refers to content-addressed blobs, and a Harbor trial is a directory of results, logs and verifier output. An artifact MAY list `members`, each with `path` (relative, using `/`), `digest`, `size` and `media_type`. `content` is then either the primary file (for example `trajectory.json`) or an archive that contains every member. Member paths MUST NOT be absolute and MUST NOT contain `..` segments. A bundle (section 10) that includes an artifact MUST include its members, or the verifier reports each missing member `unavailable`.

**First-hand and converted evidence.** Every artifact and segment carries `derivation` (required): `native`, `converted` or `unknown`. An item produced from other evidence (an ATIF file converted from a harness's native session log, OpenTelemetry spans rebuilt from a trajectory, a v2 document upgraded from v1, an ATIF transcript stitched together from OpenTelemetry spans) records `derivation: {kind: converted, converter{name, version}, source}` with the digest of what it was made from, and links `derived_from` the source's entry where one exists. Producers MUST keep the source as well as the conversion. A conversion is a second rendering of the same account, not a second observation (3.2; section 9, V11).

**Primary and derived trajectory documents.** When a harness produces both an ATIF events document and a consolidated trajectories document, both are stored; the consolidated one is `converted` from the events one. ALF MUST NOT assume a consolidated document can be regenerated byte for byte from its events: ATIF describes consolidation as deterministic but compares it semantically in its conformance suite, and its truncation depends on a configured size threshold.

### 6.4 `annotation` (`alf.annotation@1`): later statements about earlier evidence

Entries are never edited. A human review, a **waiver** (which MUST have an expiry), a remediation record, a **supersession** (a corrected result), a dispute, a retraction or an **erasure** is a new entry whose `targets` point back by entry `id` or content digest, naming the actor. The annotation payload is small and inline. `summary`: `kind`, `targets` (count). An annotation MAY also link to a trace or span (4.6) to name where a finding originated, for example the tool span that returned the confidential data, which is often earlier than the reply the evaluator judged.

## 7. The ledger

### 7.1 Structure

The ledger is an append-only Merkle tree with the hashing of RFC 9162 section 2.1 (SHA-256): leaf hash `SHA-256(0x00 || leaf_input)`, node hash `SHA-256(0x01 || left || right)`, and the usual split at the largest power of two below the tree size. The leaf at index *i* is entry *i*; the index is the entry's position and is not stored in the entry. RFC 9162 is Experimental, but its tree is the construction of RFC 6962 (my recollection, not re-checked) and is the basis of the `RFC9162_SHA256` receipts of RFC 9942 (COSE Receipts), so the mathematics is stable; ALF uses the tree and its proofs and not CT's wire protocol.

(The Konsenso prototype uses a simpler linear hash chain. A tree adds inclusion proofs of logarithmic size and consistency proofs, which let a third party check one entry or an append-only claim without replaying the whole ledger.)

### 7.2 Admission

On receiving a submission a recorder MUST: validate it against the schemas; reject an `id` it already holds (and return the existing entry, so retries are safe); verify `producer_signature` if present and reject an invalid one; set `recorded`; persist the entry durably; and only then acknowledge. The acknowledgement returns the entry index and a promise of inclusion in a checkpoint within the ledger's declared `max_merge_delay`. Strawman default: 60 seconds for a managed recorder, to be tuned by measurement.

### 7.3 Checkpoints

A checkpoint is a signed statement of `(origin, tree size, root hash)` in the C2SP **tlog-checkpoint** signed-note format (three body lines: origin, decimal size, base64 root), signed with the recorder's key. A recorder MUST NOT sign two different roots for the same size, and MUST NOT sign a checkpoint inconsistent with one it signed before. Ledger `origin` strings take the form `alf.<recorder-domain>/<ledger-id>`. (The C2SP pages carry no version or date; pin a commit when the spec is finalized. Alternative: COSE receipts, OQ-3.)

### 7.4 Witnesses

A witness holds a view of the ledger and cosigns a checkpoint only if it is consistent with the last one the witness saw (C2SP **tlog-witness**: the log submits the old size, a consistency proof and the new checkpoint; the witness answers with a cosignature). A recorder that tried to show two different histories would need witnesses to cosign both, which an honest witness will not do. Level L3 requires at least one cosignature from an operator distinct from recorder and subject; verifiers declare their own witness policy (which witnesses, how many). Existing witness software (the Sigstore documentation names OmniWitness) SHOULD be reused, not rebuilt.

### 7.5 Time

Producer times (`occurred`) are claims. Recorder times (`recorded.at`) are the recorder's word. The only times a third party can trust come from outside the recorder: a witness cosignature timestamp, or an **RFC 3161** timestamp token over the checkpoint root, from a timestamp authority the verifier trusts (Sigstore runs one). L3 requires one.

### 7.6 Several ledgers

A deployment MAY run several ledgers (per tenant, per agent, per stage) so that a fault in one does not invalidate another. Their checkpoints MAY be anchored in a parent ledger as `artifact` entries. Whether the standard should prescribe one structure is OQ-8.

### 7.7 Optional SCITT binding

A recorder MAY also register a COSE_Sign1 statement over an entry's digest with an IETF SCITT transparency service and store the receipt (RFC 9942, tree algorithm `RFC9162_SHA256`) as a link. This gives evidence a path into the SCITT ecosystem without making ALF depend on it. The architecture (RFC 9943) and COSE Receipts (RFC 9942) were published as Proposed Standards in June 2026; the registration API (SCRAPI) was still in the RFC Editor queue when read. Status of implementations: not checked.

## 8. Content store, redaction and erasure

The ledger holds **digests and small index fields, not content**. Content (payload bytes, segment bytes, transcripts, artifacts) lives in a **content-addressed store** with four operations: `put(bytes) → digest`, `get(digest)`, `has(digest)` and `delete(digest)`. How it is implemented (a directory, S3, a database) is not specified.

- **Redaction** happens before anything is digested or stored, under a named, versioned policy recorded in `redaction`. The digest therefore proves what the recorder saw, which is the redacted form, not the original. Matching one sensitive value across entries without keeping it (a keyed digest computed before redaction) is open (OQ-7).
- **Erasure** deletes the bytes and appends an `annotation` of kind `erasure` that targets the digest, with a legal basis stated without personal data. The ledger stays valid. A verifier that cannot fetch content reports `erased` if an erasure annotation exists and `unavailable` if not. `unavailable` without an erasure record is a finding.
- **Personal data and secrets** MUST NOT be placed in an entry, in `summary`, or in an inline payload. Recorders SHOULD scan for credentials at ingest and reject or redact.
- **Low-entropy content** (a short, guessable answer) can be recovered from its digest by guessing. Where that matters, producers SHOULD NOT put such content's digest in a ledger a third party can read, or should salt it inside the payload.
- OpenTelemetry's GenAI content capture is opt-in and off by default (`OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`). The manifest records the mode in effect. ALF does not turn capture on.

## 9. Verification

A verifier takes a ledger or a bundle plus **trust inputs it chooses**: recorder keys, producer keys, witness keys and policy, timestamp authority roots. It never takes keys from the evidence itself.

| Step | Checks | Needs |
|---|---|---|
| V1 | Entry is valid against the schema and its fields are canonical (I-JSON, RFC 3339 UTC). | Entry |
| V2 | **Inclusion**: the leaf hash and audit path reproduce a root that appears in a checkpoint signed by a trusted recorder key. | Entry, proof, checkpoint |
| V3 | **Append-only**: between two checkpoints a consistency proof reproduces both roots. | Two checkpoints, proof |
| V4 | **Content**: bytes hash to `payload.digest`. State is `present`, `erased` (erasure annotation exists), `unavailable` or `mismatch`. | Content |
| V5 | **Producer signature** verifies against a trusted producer key, over the submission. | Entry, producer keys |
| V6 | **Witnesses**: cosignatures on the checkpoint satisfy the verifier's policy. | Checkpoint, witness keys |
| V7 | **Time**: an RFC 3161 token covers the checkpoint root and chains to a trusted authority. | Token, roots |
| V8 | **Stream continuity**: for each telemetry stream, indices are consecutive and each `previous_digest` matches. Gaps are listed. | Segment entries |
| V9 | **Summary**: each `summary` agrees with its payload where the payload is readable. | Payload |
| V10 | **Independence**: subject, producer and recorder operator names compared (3.2); self-attested entries labelled. | Entries |
| V11 | **Derivation**: only `native` evidence counts as a source. Evidence that traces back, through `derivation` links, to the same first-hand source is one observation, however many renderings exist; `unknown` evidence is reported as uncorroborated. A segment whose bytes carry a registered conversion fingerprint but which is declared `native` is reported `derivation_mismatch`. A conversion whose source is missing is reported, not rejected. | Entries, manifests, segment bytes |
| V12 | **Location precision**: for each result with `observed_in` links, report the precision reached (the exact span or transcript step by basis `response_id` or `content_digest`, confirmed against the sealed data; the trace; only a time window; or not at all) **and where it was located: `telemetry`, `transcript`, or both**, with the `derivation` of each, and the telemetry readiness level (T0 to T3) that implies. A link that names a span or step on a weaker basis is reported at the weaker precision. Matches that are not unique are reported `ambiguous`. Unresolved links are reported with their reason: `telemetry not held` (the recorder has no telemetry for that system), `transcript not held` (the transcript artifact is not in the bundle), or `not found` (the data is held but the trace or step is missing, for example sampled out). A result with no telemetry link is reported as `results only`, which is not a failure. | Entries, segments, payloads, transcript artifacts |

The verifier outputs a **report** (JSON, schema to be defined) with five parts: `verified` (what was checked and passed), `failures`, `not_checked` (what could not be checked, with the reason), `assumptions` (every trust input used) and `limits` (fixed text: ALF does not show the agent is secure or the evidence complete; operator names are assertions unless keys are bound; only these cases were run). **A verification never reports success by omission.** The report states the highest level (3.3) it established.

Tamper cases the conformance suite will include (the small vectors in `test-vectors/` cover the first three): edit an entry; delete the last entry; reorder entries; truncate the tail while serving an old checkpoint; split view (two valid checkpoints of the same size with different roots); delete a middle telemetry segment; swap content bytes; forge a producer signature; present a waiver with no expiry.

## 10. Bundles

A **bundle** is a read-only package for handing a subset of evidence to someone who was not there (an auditor, a customer). A manifest `bundle.json` (media type `application/vnd.alf.bundle+json`) lists: the ledger `origin`; one or more signed checkpoints; the entries, each with its inclusion proof (index, tree size, audit path); the digests of included content with their paths in the package; optional consistency proofs between the checkpoints; optional witness cosignatures and timestamp tokens. Content lives in `content/<hex digest>` files; the members of a multi-file artifact (6.3) are included as content in the same way. Packaging (zip or tar) is not normative. A bundle can be verified offline with section 9, and may omit content (the digest remains and the verifier reports `unavailable`).

## 11. Protocol outline (non-normative in 0.1)

A recorder service SHOULD expose, over HTTPS, with errors as RFC 9457 problem details:

- `POST /v1/entries`: submit; `201` with index, or `202` if admission is asynchronous. Idempotent on `id`.
- `GET /v1/entries/{index}` and `GET /v1/entries?id=…`: fetch an entry.
- `GET /v1/checkpoint`: the latest signed checkpoint (and cosignatures).
- `GET /v1/proofs/inclusion?index=&size=` and `GET /v1/proofs/consistency?first=&second=`.
- `PUT|GET|HEAD /v1/content/{digest}`: the content store. A `PUT` whose bytes do not hash to the digest is rejected.
- `GET /v1/entries?type=&subject=&from=&to=…`: listing and filtering. Query parameters are not standardized in 0.1.

This is shaped after the IETF SCRAPI draft (`POST /entries`, `GET /entries/{id}`, `GET /.well-known/scitt-keys`) so the two can converge. A tiled, static layout (C2SP **tlog-tiles**: immutable 256-hash tiles served by any static host) is an option for ledgers that need cheap public reads.

## 12. Security considerations

- **Recorder compromise.** A thief of the recorder key can sign false checkpoints. Witnesses and external timestamps limit what can be forged after the fact; they cannot prevent false entries written while the key was stolen. Key rotation and revocation are not specified (OQ-5).
- **Equivocation.** Without witnesses a recorder can show different histories to different verifiers. L3 requires witnesses for this reason.
- **Garbage in.** The ledger preserves what it was given. A producer can submit false results. Producer signatures name the producer; they do not make it truthful. Independent re-execution (running a case again against a build pinned by `build_digest`) is the only check on truth.
- **Hostile content.** Test payloads contain attack prompts, and agents' outputs may contain injected instructions. Tools that render or summarize evidence MUST treat it as untrusted data, never as instructions.
- **Telemetry honesty.** Collectors can drop data and sampling hides data. `completeness.claim` records what the collector knew. A verifier cannot make an incomplete stream complete.
- **Denial of service and cost.** Recorders SHOULD bound entry size (strawman: 64 KiB), inline payload size, request rate per producer, and segment size.
- **Canonicalization attacks.** Duplicate keys, huge integers and Unicode oddities are rejected by I-JSON validation before hashing.
- **Replay.** `id` uniqueness stops re-submission; `occurred` far from `recorded.at` SHOULD be flagged.

## 13. Privacy considerations

Evidence about agents routinely contains users' words and business data. The design separates what must be permanent (digests, verdicts, small index fields) from what may need to be forgotten (content). Erasure under data-protection law is by deleting content and recording that (section 8); the ledger holds nothing that identifies a person. Producers are responsible for not putting personal data in `summary`, `subject.environment`, `extensions` or an inline payload. Recorders SHOULD offer per-stage retention for content and MUST record their redaction policies.

## 14. Versioning and governance (proposed)

- `alf` carries `MAJOR.MINOR`. 0.x makes no compatibility promise. From 1.0, a breaking change requires a new major version.
- Released schemas are immutable and archived per version; validators dispatch on the `alf` value. (Every Eval Ever's open 0.4.0 pull request moves the same way: immutable legacy schemas archived per version, validation dispatched on the version.)
- Changes go through numbered proposals (**ALP-n**: motivation, specification, compatibility, reference-implementation impact), reviewed in the open, with a public comment period before a release. This mirrors the process the AAIF Observability & Traceability working group describes for its own specifications (two-week review, 30-day comment); confirm before adopting.
- A specification needs at least one reference implementation and a conformance suite before 1.0, and a second independent implementation before 1.0 is declared.
- Intended home: a neutral foundation project with an open technical charter. See `docs/path-to-neutral-home.md`.

## 15. Open questions

| # | Question | Notes |
|---|---|---|
| OQ-1 | Clearance of the acronym "ALF" and of identifiers derived from it (the `alf` field, `application/vnd.alf.*` media types, `alf.*` schema names). | The project name is Agent Lockbox (trademark application pending) and the format is the Agent Lockbox Format. No search has been done for the acronym or the identifiers. |
| OQ-2 | Relationship to Every Eval Ever: wrap, extend, or upstream. | EEE's top level is closed and its extension slot holds strings only; v0.4.0 (an open pull request when read) moves transcripts to ATIF traces. Proposal here: wrap unmodified EEE records as artifacts, borrow its vocabulary in `alf.result`, convert both ways, and upstream the small gaps. See annex. |
| OQ-3 | Checkpoint and receipt format: C2SP signed notes, or COSE receipts (SCITT). | C2SP is JSON-friendly with a witness ecosystem but unversioned. COSE receipts are IETF Proposed Standards. Both could be supported. |
| OQ-4 | Canonical form: JCS, or deterministic CBOR. | JCS keeps entries human-readable. CBOR fits COSE and binary content. |
| OQ-5 | Identity and key binding: how does a verifier learn which keys belong to which organization? | Candidates: X.509, Sigstore identity, DIDs, a key registry kept in the ledger itself. Likely a separate companion spec. |
| OQ-6 | Telemetry granularity and selective disclosure. | Per-segment sealing means proving one span needs the segment. An intra-segment Merkle tree would allow single-span proofs. |
| OQ-7 | Cross-entry matching of redacted values (keyed pre-redaction digests). | From the Konsenso stage-and-origin design note. |
| OQ-8 | One ledger per tenant, per agent, or per agent and stage; cross-ledger anchoring. | |
| OQ-9 | Where does evaluation methodology live? | AAIF's Observability charter treats it as out of scope. ALF records evaluator identity and configuration but defines no method. |
| OQ-10 | Aggregate results (benchmark summaries such as EEE aggregate records): a `result` kind, or only an artifact? | Currently artifact plus normalized per-sample results. |
| OQ-11 | Should ALF propose additions to OTel's `gen_ai.evaluation.result` event? | It carries name, score value, label, explanation and response id, but no evaluator identity, annotator kind or metadata; OpenInference has those. |
| OQ-12 | Legal: immutability versus erasure across jurisdictions; patent policy for the specification. | AAIF's spec licence is unconfirmed; FINOS standards use the Community Specification License. |
| OQ-13 | Conformance suite and second implementation. | Needed before 1.0. |
| OQ-14 | OSCAL export validity. | See annex: hash fields in back-matter, the Assessment Plan requirement. |

## 16. References

Informative. Status as read on 17 December 2026 unless noted. Items marked * were read only in part or second-hand.

- RFC 9162, Certificate Transparency Version 2.0 (Experimental, 2021); RFC 6962.
- RFC 9942, COSE Receipts; RFC 9943, An Architecture for Trustworthy and Transparent Digital Supply Chains (SCITT). Proposed Standards, June 2026.*
- IETF draft-ietf-scitt-scrapi (approved, in the RFC Editor queue when read).*
- C2SP tlog-checkpoint, tlog-witness, tlog-tiles (unversioned, undated pages).*
- RFC 8785 (JCS, Informational); RFC 7493 (I-JSON); RFC 3339; RFC 3161; RFC 9457.
- DSSE protocol 1.0.2; in-toto Attestation Framework, Statement v1.
- OpenTelemetry Semantic Conventions for GenAI, v0.1.0 in the standalone repository, all areas "Development"; OTLP 1.12.0; OpenInference specification.*
- Every Eval Ever schema 0.3.0 (main) and pull request 374 (0.4.0, open).*
- Agent Trajectory Interchange Format (ATIF): v2.0 specification (Final, 18 December 2026), https://atif.harborframework.com/spec/v2.0; v1 RFC 0001 (v1.0 to v1.8) in the Harbor repository; JSON Schemas with `$id` under https://atif.dev/schema/v2.0/. Apache-2.0. Read 20 December 2026; see `docs/atif-analysis.md`.
- Harbor framework trial result and verifier models, and the `harbor-atif2otel` converter (Apache-2.0).*
- NIST OSCAL v1.2.3, Assessment Results model.*
- Konsenso prototype: evidence ledger, attestation statement, stage-and-origin design note (internal).
