# Annex: mappings to other formats (informative, strawman)

Every mapping here was written from documentation read on 17 December 2026 and has **not** been tested against real data. "Unverified" means the source page was not fully read, or its field list came from a summary. The general rule for adapters:

> **Keep the original, normalize a copy.** Store the native file byte for byte as an `artifact` entry. Derive `result` entries from it, each linked `derived_from` the artifact and recording the adapter name and version. A wrong mapping can then be corrected and re-run, and a reader can always reach the source.

## A. Every Eval Ever (EEE)

Sources: schema files `eval.schema.json` and `instance_level_eval.schema.json` at version 0.3.0 on the main branch; pull request 374 (0.4.0, open when read); the repository's Inspect converter. Licence of code: MIT. Licence of the data: not found.

### A.1 Approach

EEE is the closest existing work and is community-governed. ALF should reuse its vocabulary and not fork it. Three facts shape the approach:

- Both EEE schemas set `additionalProperties: false` at the top level. The sanctioned free-form slot, `additional_details`, accepts only string values. Extending EEE with agent-test semantics therefore needs upstream schema changes.
- EEE has no integrity or provenance beyond a file or sample checksum (`sha256` or `md5`, with no statement of exactly which bytes are hashed). Timestamps have no enforced format (`retrieved_timestamp` is described as epoch but typed as an unconstrained string; EEE issue 237). `evaluation_id` is built from benchmark, model and a timestamp, and is not content-addressed.
- Version 0.4.0 moves transcripts out of sample rows into a separate traces file in the ATIF trajectory format (ATIF v1.0 to v1.8 when read), and drops `is_correct`. ALF makes the same choice for agentic transcripts (specification 6.1; section H below), so an EEE 0.4.0 trace and an ALF transcript can be the same stored file.

**Recommendation:** (1) store unmodified EEE files as `artifact` entries (`native_format: every-eval-ever.eval 0.3.0`, and the samples and traces files likewise); (2) provide converters EEE to `alf.result` and back, and keep a `crosswalk` of EEE identifiers in each result; (3) take the small gaps upstream as EEE proposals (a defined timestamp format, a precise statement of what the checksum covers, a typed judge block, which is EEE issue 324); (4) do not ask EEE to take on stage, origin, attack semantics or integrity, which belong to evidence storage and not to benchmark reporting.

### A.2 Field mapping, instance level to `alf.result`

| EEE (0.3.0) | ALF | Notes |
|---|---|---|
| `evaluation_id` | `run.id` and `crosswalk.eee_evaluation_id` | Not equivalent: EEE's is benchmark/model/timestamp. |
| `evaluation_result_id` | `crosswalk.eee_evaluation_result_id` | Join key to the aggregate record. |
| `sample_id` | `case.id` | |
| `sample_hash` | not `case.digest` | EEE hashes `input.raw` joined with `reference` without a separator. ALF's `case.digest` covers the whole case definition. Keep EEE's in `crosswalk`. |
| `interaction_type` (`single_turn`, `multi_turn`, `agentic`) | `interaction.type` | Same values. |
| `input.raw`, `input.reference` | first user message; reference in `crosswalk` or `extensions` | |
| `messages[]` (`turn_idx`, `role`, `content`, `tool_calls`, `tool_call_id`) | `interaction.messages[]` | Tool-call `arguments` are string-valued in EEE (non-strings are JSON-encoded). ALF keeps structured values. Exporting to EEE stringifies each value. |
| `output.raw` | last assistant message | |
| `answer_attribution[]` | `extensions` (`org.eee.answer_attribution`) | |
| `evaluation.score` | `outcome.score.value` | |
| `evaluation.is_correct` | `outcome.verdict` (`pass` or `fail`) | Planned for removal in 0.4.0. |
| `evaluation.num_turns`, `tool_calls_count` | derivable | |
| `token_usage` | `usage` | |
| `performance.latency_ms` | `usage.latency_ms` | |
| `error` | `outcome.verdict: error` plus `outcome.rationale` | |
| `metadata` | `extensions` | |

### A.3 Field mapping, aggregate level

| EEE aggregate (0.3.0) | ALF |
|---|---|
| `schema_version` | `payload.schema` of the artifact (`every-eval-ever.eval@0.3.0`) |
| `retrieved_timestamp` | `recorded.at` (a trusted value, unlike EEE's claim) |
| `evaluation_timestamp` | `occurred.start` |
| `source_metadata.source_organization_name` | `producer.operator` |
| `source_metadata.evaluator_relationship` (`first_party`, `third_party`, `collaborative`, `other`) | **Derived** by comparing `producer.operator` with `subject.system.operator`; not asserted. Export maps equal to `first_party`, different to `third_party`. |
| `source_metadata.source_type` (`documentation`, `evaluation_run`) | `origin` and `producer.kind` (scraped aggregates are not evidence of a run) |
| `eval_library{name,version}` | `run.harness` |
| `model_info` | `subject.system.model[]` (ALF describes the system; EEE describes the model) |
| `evaluation_results[].metric_config`, `score_details` | `outcome.score` with scale, direction and `uncertainty` |
| `evaluation_results[].metric_config.llm_scoring` | `evaluator` (kind `model`, `judges[]`) |
| `generation_config.generation_args` | `run.config_digest` (digest of the config) and `extensions` |
| `generation_config...eval_plan`, `eval_limits`, `sandbox`, `agentic_eval_config` | `extensions` (these move in 0.4.0) |
| `detailed_evaluation_results.checksum` and `hash_algorithm` | `payload.digest` (sha256 required) |

### A.4 What EEE lacks that ALF adds

Stage and origin; the identity of a *system* (not a model) with build digest and operator; red-team and attack semantics; evaluator versioning; trusted time; a tamper-evident ledger; telemetry segments and links from results to traces; waivers, supersession and erasure; and an explicit statement of what was not checked.

### A.5 Tracking risk

Pull request 374 is unmerged and changes the sample, trace and aggregate formats. Any converter must be pinned to a schema version and re-checked when 0.4.0 lands. The EEE multi-agent issue (377) and agentic-trajectory issue (325) are open and overlap with ALF's interests; engaging there is cheaper than diverging.

## B. NIST OSCAL (Assessment Results)

Source: pages.nist.gov/OSCAL, release v1.2.3 (release date not found). **Partly verified**: the Assessment Results outline was only partly read; findings, back-matter and hash fields were not read.

### B.1 Approach

OSCAL is a control-centric language. Its Assessment Results model is tied to an Assessment Plan and, through it, to a system security plan, and was derived from a FedRAMP assessment report template. It is a poor fit as a store for raw evidence (no separate evidence model, nothing for time-series data, no integrity beyond what a document signature gives) and a good fit as an **output**: a way to present ALF evidence to people who work in control frameworks. I found no OSCAL material on AI systems or agents.

**Recommendation:** an export profile, ALF to OSCAL Assessment Results, plus a published OSCAL `prop` namespace for ALF identifiers. Do not use OSCAL as the storage format.

### B.2 Sketch of the export

| ALF | OSCAL (v1.2.3 field names) |
|---|---|
| A set of results for one system, stage and period | one `result` (`title`, `description`, `start`, `end`) |
| A `result` entry | an `observation` (`title`, `description`, `methods` = TEST, `collected` = `occurred.end`) |
| `subject.system` | `subjects` (`subject-uuid`, `type`) and `local-definitions.components` |
| `producer` | `origins.actors` (`type`, `actor-uuid`) |
| The payload (content) | `relevant-evidence` (`href`, `description`), with the content published as a back-matter resource |
| Content digest | the resource's `rlinks` hash. **Unverified**: I did not read the back-matter outline. Check that rlinks can carry a hash and algorithm. |
| An annotation of kind `review` or `remediation` | `findings` (status) and `risks` (`remediations`). **Unverified**: findings fields not read. |
| Entry `id`, leaf hash, checkpoint | `prop` elements in an ALF namespace (`ns` = a URI we publish), on the observation. OSCAL's namespace rule (a prop's name is qualified by its `ns`) makes this possible without coordination. |
| `taxonomy` (a control id) | the control selected in `reviewed-controls` |

Open issues: Assessment Results must import an Assessment Plan (`import-ap`), so the exporter needs an AP to point at, or must emit a minimal one. OSCAL's `methods` is an open string array and the values EXAMINE, INTERVIEW and TEST were not confirmed from the pages read. OSCAL has no notion of an agent stage or origin; use props.

## C. OpenTelemetry (GenAI semantic conventions, OTLP)

Source: the standalone `semantic-conventions-genai` repository (v0.1.0, the first release; every area marked **Development**); OTLP 1.12.0. The old `opentelemetry.io/docs/specs/semconv/gen-ai/` pages now only redirect. Release dates were not captured.

| OTel | ALF |
|---|---|
| OTLP traces, logs, metrics | `telemetry_segment` bytes, untouched |
| `deployment.environment.name` (Stable) | `subject.stage` |
| `service.name`, `service.instance.id` | `source.resource`; `stream_id` |
| `gen_ai.agent.name`, `gen_ai.agent.invocation.root`, `gen_ai.conversation.id` | identify agent invocations and conversations inside segments; `observed_in` links use `trace_id` and `span_id` |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` (`NO_CONTENT` default) | `capture.content` |
| `gen_ai.evaluation.result` event: `gen_ai.evaluation.name` (required), `.score.value`, `.score.label`, `.explanation`, `gen_ai.response.id` | An adapter MAY derive a `result` entry from the event: name to `case.id`, label to `outcome.verdict`, value to `outcome.score.value`, explanation to `outcome.rationale`, the span to an `observed_in` link and `derived_from` the segment. `origin` is set by the adapter and not inferred. The event has no evaluator identity, annotator kind or metadata, so those fields stay empty. |
| `gen_ai.evaluation.result` write-back | ALF results MAY be emitted as these events onto the customer's own spans, so they appear in the observability tool already in use. Needs write access; fields beyond the five above cannot be carried. |

The conventions are explicitly unstable. Segments store whatever bytes were sealed, so changes in attribute names do not break stored evidence. The manifest's `semconv` field says which version the data claims to follow. Note: the OTLP specification defines acknowledgements for one client and server pair only, allows duplicates, and says sampling can make traces incomplete. ALF's `completeness` and `sequence` fields exist for these reasons. No signing or integrity mechanism was found in the OTel trace model, OTLP, or the GenAI conventions.

## D. OpenInference

Source: the OpenInference specification (Arize); no spec version number was seen. OpenInference traces are valid OTLP.

| OpenInference | ALF |
|---|---|
| Spans with `openinference.span.kind` (`LLM`, `AGENT`, `TOOL`, `RETRIEVER`, `EVALUATOR`, `GUARDRAIL`, and others) | segment bytes as stored. Adapters read span kind to find agent and tool activity. |
| `session.id` | maps to `gen_ai.conversation.id` on OTel export; used in links |
| `evaluations.<i>.evaluation.*` (`name`, `score`, `label`, `explanation`, `annotator_kind`, `identifier`, `metadata`) and `annotations.*` | adapters MAY derive `result` or `annotation` entries; `annotator_kind` maps to `evaluator.kind` (`HUMAN` to `human`, `LLM` to `model`, `CODE` to `rule`). Span, trace and session scopes become links. |
| Flattened indexed attributes and JSON-string tool arguments | read by adapters; stored as is |

OpenInference's own export to OTel GenAI conventions is experimental and lossy in one mode. Store the native OpenInference bytes.

## E. Harness and platform logs

| Source | Native format | Mapping sketch | Confidence |
|---|---|---|---|
| **UK AISI Inspect** | `.eval` (binary, zip-based) or `.json` EvalLog: `version`, `status`, `eval` (EvalSpec: `run_id`, `eval_id`, `task`, `model`, `created`...), `results`, `samples[]` (`id`, `epoch`, `input`, `messages`, `output`, `scores`, `events`, `uuid`, timings), `stats` | `.eval` kept as artifact. Per sample and epoch: one `result`. `epoch` to `run.trial`, `eval.run_id` to `run.id`, `scores` to `outcome`, `uuid` to `crosswalk`. Events carry the full transcript and model calls; keep them in the artifact and reference. | Medium. Field lists came partly from summaries. |
| **NVIDIA garak** | `garak.<uuid>.report.jsonl`; each line has `entry_type`: `attempt` (uuid, status 0, 1 or 2), `eval` (per probe-detector pair, with pass counts and confidence intervals), `digest` (technique and intent matrix) | One `result` (kind `red_team`) per attempt with its probe as `attack.technique`. **Invert**: garak's "hit" is a successful attack, which ALF records as `fail`. `eval` and `digest` lines stay in the artifact; `eval` figures MAY go to `outcome.uncertainty`. | Medium. A start-run line was not confirmed. No schema version in the report. |
| **Braintrust** | Rows over a REST API (`projects/logs`, `experiments`, `datasets`); fields `input`, `output`, `expected`, `metadata`, `metrics`, `scores` (0 to 1), `tags`, `span_attributes.type`, `span_id`, `root_span_id`, `error`; export through the API, BTQL, or `bt sync` (NDJSON) | Export file kept as artifact. Logs are traces in a proprietary shape: adapters MAY translate to OTLP segments (and record that they did), or extract `result` entries from experiment rows. `scores.<name>` to `outcome.score`; `root_span_id` to a link. | Low to medium. Row schema pages were not read. |
| **promptfoo** | JSON and JSONL results; red-team plugins and strategies | **Not mapped.** The output format was not confirmed from the pages read. | Unknown |
| **Microsoft PyRIT** | SQLite or Azure SQL memory: conversation pieces, scores, attack results | **Not mapped.** Field names were not read. (The konsenso-oss-cli importer reads PyRIT *seed datasets*, which is a different thing.) | Unknown |
| **DeepTeam, DeepEval, Langfuse, Phoenix** | Not researched | Not mapped. EEE already has a DeepEval converter. | Unknown |

## F. Konsenso prototype ledger (v0) migration

The prototype and `konsenso-oss-cli` write a JSONL file in which each record's hash is `sha256(prev_hash + json.dumps(record, sort_keys=True))`, starting from 64 zeros. It does not use JCS, and records have no stage or origin. Migration is a one-way import:

- Each v0 record becomes one `result` entry: `probe_id` to `case.id`, `probe_hash` to `case.digest`, `run_id` to `run.id`, `verdict` (`pass`, `fail`, `error`) to `outcome.verdict`, `scorer` and `rationale` to `evaluator` and `outcome.rationale`, `actor` to `run.initiated_by`, `tool_calls` and `reconciliation` to `observations`, `target` to `subject.system.id`, `severity` and `category` to `case`.
- Stage and origin are not recorded in v0: import as `stage: unknown`, `origin: harness` only where the producer is known to be the harness, else `unknown`.
- The v0 chain head hash is stored in an `artifact` entry (the original file kept whole) so the old chain remains verifiable against the old verifier.

## G. in-toto and SCITT

ALF entries are not in-toto statements, but a set of entries is a natural **subject** for one: an in-toto Statement v1 whose subjects are agent build digests and whose predicate summarizes a run (the prototype's attestation is of this shape, signed with DSSE). A predicate type for agent assessments would go through in-toto's predicate-proposal process (a pull request using the ITE-9 template, discussed at the monthly community meeting). That is a companion specification, not part of ALF 0.1. SCITT is covered in the main specification, section 7.7.

## H. ATIF (Agent Trajectory Interchange Format) and Harbor

Sources, read 20 December 2026: the ATIF v2.0 specification (https://atif.harborframework.com/spec/v2.0, read in full), the ATIF v1 RFC 0001 and Pydantic models in the Harbor repository, ATIF's OpenTelemetry guide and canonical actions catalog, the ATIF JSON Schemas, Harbor's trial and verifier result models, and the `harbor-atif2otel` source. Both projects are Apache-2.0. The evidence table and reasoning are in `docs/atif-analysis.md`.

### H.1 Role

ATIF is ALF's transcript format for agentic runs (specification 6.1). ATIF files are stored unmodified as `artifact` entries (with members for media and blobs), live ATIF events streams can be sealed as `telemetry_segment` entries (`signal: agent_events`), and ALF `result` entries point into them with fragment links (4.6). ATIF carries no verdicts, no stage or origin, and no integrity beyond blob digests; those come from ALF.

A worked import of one real Harbor trial, with the captured files, the ALF entries it produces and tests, is in `examples/alf-harbor-example/`.

### H.2 Versions

- ATIF v1.0 to v1.8: one JSON object per run (`trajectory.json`); v1.8 is the final v1 release. v2.0 (Final, 18 December 2026): NDJSON, with an events document (`.atif-e.jsonl`, append-only, written live) and a trajectories document (`.atif.jsonl`, consolidated), plus an archive (`.atif.tar.zst`).
- Harbor writes v1 and v2 side by side until 31 March 2027 and defaults to v2 from 1 April 2027; v1 files stay readable with no end date.
- **Policy:** store whatever the producer wrote. A conversion between majors (the ATIF SDK's `upgrade_v1` and `downgrade_to_v1`, or `atif convert`) is a separate artifact with `derivation: converted`, never a replacement. Record the exact `schema_version` in `interaction.transcript.schema_version` and `native_format.version`.

### H.3 ATIF fields to ALF

| ATIF | ALF | Notes |
|---|---|---|
| The document | `artifact` with `native_format {name: atif, version}`; referenced from `result.interaction.transcript` | Format values `atif@1`, `atif@2`, `atif-events@2`, `atif-archive@2`. |
| v1 `images/`, `audio/` files; v2 blobs `blobs/sha256/<2>/<64>` | artifact `members` | Store blob bytes uncompressed: ATIF digests are computed over the uncompressed payload, so the ALF digest then has the same hex. |
| v2 `MediaSource.digest`, `urn:sha256:<hex>` | `sha256:<hex>` | Same hash, different prefix. Adapters translate. ATIF tooling checks digest format only; ALF verification checks values. |
| `agent` (`name`, `version`, `model`; v2 `tools`, `skills`, `mcp_servers`, `subagents`, `system_instructions`) | `subject.system` (`name`, `version`, `model`) | The configuration beyond name and version has no ALF field yet (descriptor digest, P2 in the analysis). Never copy `system_instructions` into an entry. |
| v2 `environments[]` (OS, `sandbox`, `vcs.commit`, `vcs.dirty`) | `subject.environment`, or `build_digest` when a commit pins the build | Execution environment, not stage. Stage and origin are set by the adapter from context. |
| `session_id`, `trajectory_id`, `step_id`, v2 `action_id`, `event_id`; v1 `tool_call_id` | fragment syntax `trajectory=<id>/step=<n>/action=<id>`, `event=<id>` | Use `event=` for open streams; step numbers are provisional until consolidation. |
| v2 `Action` (`name`, `arguments`, `output`, `executor`, `errored`, `approval`, `canonical`); v1 `tool_calls` and `observation.results` | referenced by fragment, not copied into `observations.tool_calls` | Canonical facts useful as evidence: `shell_command.exit_code`, `file_write.before_digest` and `after_digest`, `web_fetch.response_status`, `subagent.trajectory_id`, `approval.decision` and `authority`. |
| v2 lineage (`parent_trajectory_id`, `parent_reason` = `subagent`, `fork`, `retry` …); v1 `subagent_trajectories`, `subagent_trajectory_ref` | fragments naming the child trajectory | ALF does not model multi-agent structure; it inherits ATIF's. |
| `StepMetrics` / v1 `Metrics` (tokens, `cost_usd`) and `final_metrics` | `result.usage` (run totals) | Per-step figures stay in the transcript. |
| `modified_fields` with `RedactionInfo` (`strategy`, `reason`) and `TruncationInfo` | `redaction` on the entry; lossy truncation reported by the verifier (analysis S8, P2) | Same principle as ALF section 8: digests cover post-redaction bytes. |
| Extension records, for example verifier verdicts under an evaluation namespace | `result` entries | ATIF names `com.harborframework.evaluation` but does not define it; adapters MAY read such records into results and record the namespace in `crosswalk`. |
| Timestamps: RFC 3339 with any offset | RFC 3339 UTC with `Z` | Adapters normalise for ALF fields; the original stays in the artifact. |

### H.4 Harbor trial results to ALF

Harbor's `TrialResult` (`result.json`, `schema_version` 1) and verifier output. Trial naming and the format of `task_checksum` were not confirmed from source.

| Harbor | ALF | Notes |
|---|---|---|
| The trial directory (`agent/`, `verifier/`, `artifacts/manifest.json`, `config.json`, `lock.json`, `result.json`, `trial.log`) | one `artifact` with `members` (`native_format: harbor-trial 1`) | Keeps verifier stdout and stderr, which explain the reward. |
| `id` (UUID), `trial_name`, job name | `run.id` from job and trial; `crosswalk.harbor_trial_id` | |
| `task_name`, `task_id` (local, git or package) | `case.id`; `crosswalk.harbor_task_id` | |
| `task_checksum` | `crosswalk.harbor_task_checksum` | Not `case.digest` until its algorithm is known. |
| `agent_info` (`name`, `version`, `model_info`) | `subject.system` | `origin: harness`; stage from context, usually `test` or `unknown`. |
| `verifier_result.rewards` (named numbers; `reward.txt` gives a single `reward`) | `outcome.metrics` | |
| How the verdict is reached | `outcome.verdict` with `outcome.verdict_basis.rule` set by the adapter's configuration (for example `reward >= 1.0`) | Harbor itself produces rewards, not verdicts. |
| `reward_valid: false`, `exception_info` | `outcome.verdict: inconclusive` (or `error` when the trial itself failed), rationale from the exception type | |
| Token and cost totals | `usage` | |
| `n_samples` (samples per task and agent) | `run.trials`; the sample index as `run.trial` | Index naming not confirmed. |

### H.5 OpenTelemetry and conversions

- ATIF's guide gives an illustrative mapping only: `gen_ai.conversation.id` to `session_id`, `invoke_agent` spans to trajectories, inference spans to steps, `execute_tool` to actions. Trace and span ids are not first-class in ATIF (extensions only, no standard namespace), and there is no normative OpenTelemetry-to-ATIF mapping. ALF links are where such correlations belong.
- `harbor-atif2otel` builds OpenTelemetry spans from an ATIF v1 trajectory, with OpenInference attributes (not `gen_ai.*`); it drops step and tool-call ids and truncates arguments to 2048 bytes and other text to 10240 bytes. Its output, if stored, is a `telemetry_segment` with `derivation: converted`, naming the trajectory as its source. It is never independent telemetry (specification V11). Its spans carry the attribute `atif.schema_version`, which is the first entry in ALF's conversion-fingerprint registry (specification 6.2): a sealer that sees it records the segment `converted` even when nobody declared it.
- **OpenTelemetry without ATIF** needs no mapping at all: segments hold the OTLP bytes, and results link to traces with `observed_in` (specification 6.1, option 1; 6.2, *OpenTelemetry-only deployments*).
