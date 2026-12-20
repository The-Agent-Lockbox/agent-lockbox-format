# Open source reference implementation: description

Status: proposal. Nothing described here exists yet, except the parts marked **reuse**. Sizes are rough guesses, not estimates.

## 1. What it is for

The reference implementation (working name `alf-ref`) exists to prove the specification can be built, to give adopters something to run on day one, and to be the thing other implementations are checked against. It is deliberately **small, complete and boring**: everything in ALF 0.1 at level L3 works end to end, with no hosted service, no account and no network access required for the local case.

Foundation proposals need it. The AAIF Sandbox criteria ask for a working implementation and an active maintainer. The AAIF Observability working group says specifications it produces need at least one reference implementation or conformance test.

Principles:

1. **Spec first.** If the code and the specification disagree, one of them is a bug and the specification wins. Every normative sentence gets a test.
2. **Lossless in, verifiable out.** Adapters keep the original and normalize a copy (annex A).
3. **Open core stays complete.** Nothing needed to record, verify, bundle or export evidence is withheld for a commercial tier (section 9).
4. **Conformance by vectors, not by language.** The suite is data, so a Go, Rust or TypeScript implementation can prove itself without touching ours.
5. **Reuse, do not reinvent.** Witnessing, timestamping, signing and OTLP transport already have mature open source. Use them.

## 2. Components

| Component | Does | Language and key dependencies | Size |
|---|---|---|---|
| **`alf-core`** | JCS and digests; entry and payload models and schema validation; RFC 9162 Merkle tree (append, inclusion and consistency proofs); checkpoint sign and verify; DSSE producer signatures; bundle read and write; the verification engine and report | Python 3.11+, `cryptography`, `jsonschema`. No network. | M |
| **`alf-store`** | Ledger and content-store backends behind two small interfaces: a **file** backend (a directory, no services), **SQLite**, and **PostgreSQL**; an S3-compatible content store | Python; `psycopg` for Postgres | M |
| **`alf` CLI** | `init`, `append`, `verify`, `checkpoint`, `proof`, `bundle create` and `verify`, `import <adapter>`, `export <format>`, `seal-otlp`, `keys generate` | Python | S |
| **`alf-ledgerd`** | The HTTP recorder service of spec section 11: admission, sequencing, checkpoint publication, proofs, content endpoints. A single writer per ledger. | Python ASGI app on `alf-store` | M |
| **`alf-adapters`** | Importers, each emitting an artifact plus derived results. Priority order: Inspect `.eval`; Every Eval Ever (both directions); garak `report.jsonl`; Konsenso v0 ledger; Braintrust export; promptfoo and PyRIT once their formats are read | Python plugins (entry points) | M, then S each |
| **`alf-otlp`** | Sealing of OpenTelemetry data (and ATIF events streams) into segments, with derivation defaults, instrumentation scopes and conversion-fingerprint checks (section 4) | Python first; a Go Collector exporter later | M, then M |
| **`alf-export`** | EEE export; OSCAL Assessment Results export (experimental); `gen_ai.evaluation.result` write-back | Python | M |
| **`alf-conform`** | The conformance suite: JSON vectors for canonicalization, leaf and root hashes, proofs, checkpoints, signatures, bundles, tamper cases, plus a runner that drives any implementation's `verify` CLI | Data plus a small runner | M |
| **Witness** | **Not built.** Document how to run an existing C2SP-compatible witness (the Sigstore documentation names OmniWitness) and provide `alf verify --witness-policy` | Reuse | S |
| **Demo and docs** | `docker compose` with a toy agent, an OTel Collector, `alf-ledgerd`, a witness; a "verify this bundle offline" tutorial | | S |

Size key: S is days of one engineer, M is weeks, L is months. All guesses.

**Reuse.** `konsenso-oss-cli` (Apache-2.0) already has a hash-chained ledger, DSSE attestations, an Inspect bridge, plan ingestion and a gate; its ledger is the linear predecessor of the Merkle ledger, and its Inspect bridge becomes the first adapter. The Konsenso prototype's Postgres ledger, probe digests and correlation code can inform `alf-store` and the `observations` field, but that repository is private and its licence and IP position must be settled before any code moves.

## 3. Layout (one repository, several packages)

```
alf-ref/
  spec/            the specification and annexes (this repository's spec/)
  schemas/         JSON Schemas, versioned directories, immutable once released
  conformance/     vectors/, runner/
  packages/
    alf-core/  alf-store/  alf-cli/  alf-ledgerd/  alf-adapters/  alf-otlp/  alf-export/
  examples/        worked entries, bundles, a demo agent
  docs/            tutorials, deployment guides, security guide
  GOVERNANCE.md  CONTRIBUTING.md  SECURITY.md  MAINTAINERS.md  CODE_OF_CONDUCT.md
```

## 4. How telemetry gets in (the hard part)

The risk in this project is not hashing. It is sealing a continuous, high-volume stream without becoming a trace backend or slowing the application.

**Phase 0 (no new infrastructure).** `alf seal-otlp <file>` takes OTLP/JSON Lines written by an OpenTelemetry Collector's file exporter (the contrib collector has one; confirm the format and options before relying on it) and cuts it into segments by size and age, writes each to the content store, and appends one `telemetry_segment` entry per segment with correct `sequence` links. Works offline and in CI.

**Phase 1 (live).** `alf-otlp` runs as an OTLP/HTTP receiver (the Collector forwards to it with its standard OTLP exporter; no custom exporter needed). Per stream (resource identity plus signal) it appends received export requests to an open segment file and seals it when it reaches a configured size or age. Defaults to be set by measurement: the strawman is "5 MiB or 60 seconds, whichever comes first". Sealing writes the bytes, fsyncs, computes the digest, then submits the entry; it records `previous_digest` from the stream's last sealed segment. On restart it recovers open segments from disk and resumes the chain. It records `counts` and whatever drops the Collector reports, and sets `completeness.claim` to `unknown` unless it was told more.

**Phase 2 (production).** A Go **Collector exporter** (so it can be distributed in a Collector build and carried by the OpenTelemetry ecosystem) with the same sealing behaviour. This is the version a foundation-hosted project would want. It is the most work and depends on Collector APIs staying stable enough.

Things to measure before promising anything: sealing throughput per core; end-to-end latency from span end to checkpoint; ledger growth per million spans (entries per segment is tiny; content size dominates); behaviour when the recorder is down (the receiver must buffer to disk and never block the application); duplicate handling on retry.

### 4.1 OpenTelemetry-only teams: the shortest path

Many teams will have OpenTelemetry and nothing else, with or without the GenAI semantic conventions, and no ATIF. The design goal is that they can adopt ALF without touching their agents.

1. **Point a copy of the data at the sealer.** Add one exporter to the Collector pipeline they already run. Their current backend keeps receiving everything. Illustrative Collector configuration:

   ```yaml
   exporters:
     otlphttp/alf:
       endpoint: http://alf-sealer:4318
   service:
     pipelines:
       traces:
         receivers: [otlp]
         exporters: [otlphttp/current-backend, otlphttp/alf]
   ```

2. **Say which stage each pipeline is.** If the resource attributes carry `deployment.environment.name`, nothing to do. Otherwise one setting per sealer pipeline (`stage: production`), recorded as `stage_basis: configured`.
3. **Link test results to traces.** The reference harness adapters (and `konsenso-oss-cli`'s HTTP target, when ported) generate a W3C `traceparent` for every request to the agent and write the trace id into the result's `observed_in` link with `basis: propagated`. OpenTelemetry-instrumented HTTP services extract that header by default, so the agent's spans join the harness's trace with no code change. When the agent cannot propagate, the adapter falls back to a shared conversation id or a time window and records that basis.
4. **Check telemetry readiness.** `alf otel-check` reads a sample of sealed segments and reports the readiness level each pipeline reaches (spec 6.2, T0 to T3) and why: propagation seen or not, `gen_ai.response.id` present or not, content capture mode, sampling, attributes truncated or missing. It tells operators what to change for more precise location, pointing to `docs/telemetry-guide.md`, and it runs on data they already send, with no agent change. (This is the "open telemetry check" in the Konsenso prototype's backlog.)
5. **Capture what locates the reply.** The reference harness adapters record the provider response id when the target exposes it, and a SHA-256 of every judged reply, so results can be linked to the exact span (basis `response_id` or `content_digest`) wherever the agent's telemetry allows.
6. **Nothing else is required.** No ATIF, no GenAI conventions, no SDK change. Without the GenAI conventions ALF still seals, links and verifies; it just derives less about agent structure.

An optional OpenTelemetry-to-ATIF stitcher may come later for teams that want transcripts. Its output is always `derivation: converted`, naming the segments it was built from, so it never counts as a second source.

### 4.2 Guarding against converted telemetry

Telemetry rebuilt from a trajectory (Harbor's `harbor-atif2otel`, or any similar tool) can pass through an ordinary Collector and arrive looking first-hand. The sealer therefore:

- writes `derivation` on every segment, defaulting to `unknown` unless the operator declares the pipeline `native` end to end;
- records the instrumentation `scopes` present in each segment;
- checks every span against the fingerprint registry before sealing (first entry: the `atif.schema_version` attribute that `harbor-atif2otel` sets), and marks a segment with a fingerprint `converted`, logging a warning if the pipeline was declared `native`;
- never upgrades `unknown` to `native` on its own.

The verifier implements V11: it builds the derivation graph, counts only `native` roots as sources, reports `unknown` evidence as uncorroborated, and reports `derivation_mismatch` when a fingerprint appears in a segment declared `native`. Fingerprints catch known converters only, so the report says so.

## 5. Key handling

Producer, recorder and (if the user runs one) witness keys are Ed25519, generated by `alf keys generate`, written with owner-only permissions, never printed, never committed. Production use should place the recorder's checkpoint key in an HSM or cloud KMS (a signer interface, with a KMS plugin as an extension). Key rotation and revocation are not designed (OQ-5); the first version supports multiple trusted keys per verifier and key ids with validity windows in verifier configuration, and nothing more.

## 6. Deployment shapes (all supported by the same code)

1. **Local.** The file backend in a project directory. A developer or CI job runs `alf append` and `alf verify`. L1, and L2 with producer keys.
2. **Team.** `alf-ledgerd` on PostgreSQL, producers sign, checkpoints published to an object store or served by the daemon. L2.
3. **Independent recorder.** A recorder operated by a different organization from the agent's owner (a vendor, an auditor, an industry body), with a witness and an RFC 3161 timestamp authority. L3.
4. **Customer-hosted.** The recorder and content store inside the customer's environment, sending only checkpoints (and, if the customer chooses, entry digests) to an external witness. Addresses the case where production content cannot leave.

## 7. Quality, security and supply chain

- Property-based tests on the Merkle code; every proof round-trips for all small tree sizes; mutation checks (break the hash, expect failures).
- A tamper matrix (spec section 9) run against both the file and Postgres backends.
- Fuzzing of the entry parser, canonicalization and bundle reader.
- Interop tests against an independent Merkle implementation (for example the transparency-dev libraries) before 1.0. The vectors shipped with this strawman have not had this check.
- Pinned dependencies, SBOM, release signing through Sigstore, an OpenSSF Best Practices badge, a `SECURITY.md` with a disclosure address. FINOS Labs requires OpenSSF Baseline level 1 and AAIF lists the badge as optional; both are cheap to meet early.
- No telemetry from the software, no phoning home.

## 8. Milestones

| | Contents | Exit criteria |
|---|---|---|
| **M0** | `alf-core`, file backend, CLI (`append`, `verify`, `checkpoint`, `proof`), schemas, the vectors in `test-vectors/` extended to signatures and checkpoints | All spec section 9 steps V1 to V5 pass the tamper matrix on the file backend. Vectors checked against an independent implementation. |
| **M1** | Adapters for Inspect, EEE, garak and the Konsenso v0 ledger; bundles; `seal-otlp` (phase 0); EEE export | A real Inspect run and a real garak run round-trip into a ledger and a bundle that verifies offline on a clean machine. **The project is proposal-ready.** |
| **M2** | `alf-ledgerd` and PostgreSQL; `alf-otlp` live receiver; demo compose file | A demo agent's traces and test results are sealed, linked, and verifiable end to end. Throughput and latency measured and published. |
| **M3** | Witness policy verification; RFC 3161 timestamps; OSCAL export; `gen_ai.evaluation.result` write-back; verification report schema | L3 achieved in the demo with a third-party witness. |
| **M4** | Conformance suite 1.0 candidate; a second implementation (Go is the natural choice because the witness and tile-log ecosystem is Go); Collector exporter | Two implementations pass the same suite. |

M0 and M1 are small enough to finish before a foundation proposal is opened; M2 to M4 are what the first twelve months in a foundation would fund. AAIF Sandbox projects must apply for Growth within twelve months of admission and need documented production use at two unaffiliated organizations and committers from two organizations. A realistic plan needs a design partner or adopter outside Konsenso by then.

## 9. Open core line

| Open (the reference implementation) | Commercial (Konsenso's evidence locker product, built on it) |
|---|---|
| The format, schemas, conformance suite | Managed hosting, multi-tenancy, scale-out storage, retention and legal-hold management |
| Record, seal, verify, bundle, export, import (every adapter) | SSO, role-based access, audit of the service itself, customer-facing portals |
| `alf-ledgerd` and the local stores | Dashboards, query and exploration, notifications and integrations |
| A witness policy verifier and documentation for running witnesses | A managed independent recorder and witness service, with attestation of operational controls |
| OSCAL and EEE export | Compliance reporting and framework mapping products, auditor workflows |
| | The intelligence layer: generating tests from collected evidence, remediation suggestions, calibrated judges |

This line is the point of vendor neutrality: a customer or competitor can run everything needed to hold and verify evidence without Konsenso, and Konsenso competes on operating it well and on what it builds on top. Konsenso will have to transfer the project name, trademarks and repository to the foundation, and keep "Konsenso" out of package names.

## 10. Risks and unknowns

- **Adoption needs the adapters first.** Producers will not change tools for a format that does not exist yet. The importers are what make the first users possible, and they depend on third-party formats that change (EEE 0.4.0, OTel GenAI conventions, harness logs).
- **Complexity of the Merkle and witness machinery** against a plain hash chain. If implementers balk, L1 could be defined over a linear chain and trees reserved for L3. Decide after M0 feedback.
- **Python at volume.** Fine for results and for phase 0 and 1 sealing; the Collector exporter in Go exists because of this.
- **Key and identity binding** (OQ-5) is unsolved; without it, independence claims rest on asserted operator names.
- **IP and licence position** of any code taken from the private prototype is not yet decided by Konsenso.
- **Foundation process details** (spec licence, CLA or DCO, how a specification-only or specification-led project is hosted) were not found and need a conversation with foundation staff.
