# Agent Lockbox Format (ALF)

**A proposed open standard for storing evidence from and about AI agents.**

Strawman 0.1, December 2026. A draft for discussion.

The project is **Agent Lockbox™**, and this repository holds the Agent Lockbox Format (ALF) specification. See [`TRADEMARKS.md`](TRADEMARKS.md).

## The problem

Red teaming and evals of AI agents can result in agents disclosing confidential information, security breaches, or other failures. In those cases, developers (and auditors) need a verifiable reference point of the infringing action, correlated to recorded observability traces. An auditor can ask for the failed test and the trace showing what the agent did. The test result may be in an evaluation tool and the trace in a separate OpenTelemetry system. The developer usually controls both, and the auditor needs to know whether the two records belong to the same run or if either has changed.

Teams face the same problem when they compare pre-release evaluations, behavioural tests, and human reviews with production traces, logs and metrics.

## What ALF defines

- **One entry format** for all agent evidence: who or what it is about (system, version, build digest, stage, origin), who produced it, when, what it contains (by digest), and how it links to other evidence.
- **Two payload shapes for two kinds of evidence.** *Results*: point-in-time verdicts from evals, red-team attacks and tests. *Telemetry segments*: sealed batches of OpenTelemetry data or live agent event streams (ATIF), with per-stream continuity so a removed stretch is detectable. Plus opaque artifacts (native logs kept byte for byte) and annotations (reviews, waivers, corrections, erasures).
- **A tamper-evident ledger**: an append-only Merkle log with signed, witnessed checkpoints, and bundles that let an auditor verify a subset offline.
- **A verification method whose report says what it did not check.**
- **Four conformance levels** (interchange, sealed, attributed, independent), so "independent" is something a verifier can test and not just a claim.

It does **not** define evaluation methodology, scores, test content, taxonomies, or retention rules. It builds on [Every Eval Ever](https://evalevalai.com/every_eval_ever/) (result vocabulary), [ATIF](https://atif.harborframework.com/) (agent transcripts), OpenTelemetry and OpenInference (telemetry), RFC 9162 and the C2SP transparency-log specs (ledger), DSSE and in-toto (signatures), and can export to NIST OSCAL for control-framework users.

## Read in this order

| File | What it is |
|---|---|
| [`spec/ALF-0.1-strawman.md`](spec/ALF-0.1-strawman.md) | The specification, with open questions in section 15 |
| [`spec/annex-mappings.md`](spec/annex-mappings.md) | Mappings to Every Eval Ever, OSCAL, OpenTelemetry, OpenInference, Inspect, garak, Braintrust, ATIF and Harbor, and the Konsenso prototype ledger |
| [`examples/alf-harbor-example/`](examples/alf-harbor-example) | A worked import of one real Harbor trial: from a verdict to the ATIF step that was graded |
| [`docs/evidence-without-telemetry.md`](docs/evidence-without-telemetry.md) | Storing evidence from evals and red-teaming when you have no access to the agent's traces |
| [`docs/telemetry-guide.md`](docs/telemetry-guide.md) | How to configure OpenTelemetry so ALF can locate agent behaviour to the trace, the span and the content |
| [`docs/atif-analysis.md`](docs/atif-analysis.md) | Evidence table and recommendations on accommodating ATIF |
| [`docs/reference-implementation.md`](docs/reference-implementation.md) | Description of the proposed open source reference implementation, and milestones |
| [`docs/path-to-neutral-home.md`](docs/path-to-neutral-home.md) | Where this could be hosted (AAIF first, FINOS second), process, and what is unknown |
| [`schemas/`](schemas) | JSON Schemas (draft 2020-12): entry, result, telemetry segment, artifact, annotation |
| [`examples/`](examples) | A result entry, a telemetry segment entry with its OTLP bytes, an annotation entry |
| [`test-vectors/ledger-small.json`](test-vectors/ledger-small.json) | Canonical bytes, leaf hashes, roots, an inclusion proof and a consistency proof for the three examples |
| [`tools/make_examples.py`](tools/make_examples.py) | Regenerates and checks the examples and vectors |

## Check the examples yourself

```bash
python3 tools/make_examples.py            # standard library only
pip install jsonschema && python3 tools/make_examples.py --check
```

The second command validates the examples against the schemas, confirms nine invalid variants are rejected, and runs a self-test of the Merkle proofs over every tree size up to 33.

## Status and limits

- The vectors were produced by this repository's script and checked only against its own verifier. They have **not** been checked against an independent Merkle implementation, and they do not yet cover signatures or checkpoints.
- The canonicalization in `tools/make_examples.py` is a minimal subset of RFC 8785, exact for the examples only.
- Mappings to other formats come from documentation read on 17 December 2026 and are untested against real data. The annex marks what is unverified (OSCAL findings and hash fields; promptfoo, PyRIT, DeepTeam and Braintrust row formats).
- Schema `$id` values are placeholders.
- No reference implementation exists yet beyond this script.

## Feedback

The most useful responses at this stage are objections: things that cannot be built, things already covered by another standard, things a regulator or auditor would not accept. Open an issue per open question in section 15 of the specification, or per annex mapping you can correct.

## Licence and copyright

Copyright © 2026 Konsenso. Agent Lockbox is a trademark of Konsenso (registration pending); see [`TRADEMARKS.md`](TRADEMARKS.md) for how the name may be used.

Licensed under the GNU General Public License, version 3 (see [`LICENSE`](LICENSE)). The licence will be revisited when the project moves to a foundation.

## Adjacent work

Worth reading alongside this: the Linux Foundation Decentralized Trust "Proof-of-Control" standard (tiers of trust in agent action control; recorded in our earlier review and not re-read for this draft), NIST OSCAL, IETF SCITT (RFC 9942 and 9943), the OpenTelemetry GenAI conventions, and the AAIF Attestation & Evidence and Observability & Traceability working groups.
