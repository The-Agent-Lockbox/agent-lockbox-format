# Harbor → Agent Lockbox: follow a verdict to the graded step

**Draft for discussion.** Part of the [Agent Lockbox Format](../../README.md) repository, under its licence. One real Harbor trial of a scripted agent on a synthetic support task. No LLM, credentials, customer data, or live services. Two toy lookups run in parallel, a transient policy lookup is retried, and the verifier grades the final answer.

## Follow the evidence

| File | What to find |
|---|---|
| `captured/result.json` | Harbor reports a valid reward: `answer_exact_match: 1`. Harbor reports the number, not the ALF verdict. |
| `captured/verifier/graded-output.sha256` | Hash of the exact answer file the verifier compared. The verifier records this from its input, not from an agent-selected step number. |
| `captured/agent/trajectory.json` | ATIF v1.8. Step 2 contains the parallel lookups, step 3 the retry, and step 4 the answer `SHIPPED; STANDARD`. |
| `alf/payload-result.json` | The adapter turns the named reward into `pass` under the bundled rule and records the graded-response digest. |
| `alf/entry-result.json` | `derived_from` identifies the native Harbor trial artifact. `observed_in` names the ATIF bytes by digest and points to `trajectory=support-demo/step=4`. |
| `alf/payload-artifact.json` | `result.json` is the primary file. The relative member paths, sizes, and digests cover the original trial files, which are included byte for byte. |

The adapter checks that the ATIF session ID matches this Harbor trial ID. It hashes the UTF-8 text of eligible agent replies and only creates the step link when exactly one matches the verifier's digest. It does not choose a step by position. Zero or multiple matches stop this fixture importer rather than inventing a link. A general verifier can instead report such links unresolved, as the strawman specifies.

**Where it was located:** the link uses the draft's standard `content_digest` basis. The match is **in the transcript** (the ATIF file the harness wrote), not in telemetry, and a verification report says so (specification V12). That is the harness's own account of the run, so on its own it is a self-reported location. No OpenTelemetry or conversion is included here.

## Verify the checked-in capture

Python 3.12+. Install in a fresh environment. Internet is needed for installation only.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install "harbor @ git+https://github.com/harbor-framework/harbor.git@b5c037049787823c6cd68e804bc84197916e56a7" "atif==2.0.0" "jsonschema==4.26.0"
atif validate --strict captured/agent/trajectory.json
python import_trial.py captured alf --check
python -m unittest -v test_example
```

Expected: `ALF verdict: pass; trajectory=support-demo/step=4: SHIPPED; STANDARD`. The check rebuilds the six ALF JSON files, validates the entries and payloads, and compares the output to the included files. Tests cover a zero reward, invalid or missing rewards, a mismatched session, altered or ambiguous replies, conflicting reward files, and the stored member digests.

## Run a new Harbor trial

The included capture was produced on Linux with Bubblewrap using the small fixture backend. This backend is for this trusted task only, not for running untrusted code or enforcing network policy.

```sh
PYTHONPATH=. harbor trials start -p support-lookup \
  -a scripted_agent:ScriptedAgent --env fixture_environment:FixtureEnvironment \
  --trials-dir trials --trial-name support-demo
atif validate --strict trials/support-demo/agent/trajectory.json
python import_trial.py trials/support-demo alf-new
```

On a Docker-equipped machine, the task also includes a Dockerfile; replace the `--env` value with `docker`. That backend was not exercised for this capture. Use a fresh trial name or directory on subsequent runs. New timestamps and trial IDs change digests and entry IDs, not the expected verdict or step number.

## Scope

This is a worked import, not a general-purpose Harbor adapter or an ALF claim about independent evidence. **It is self-attested evidence.** The entries name `demo-operator` as both the subject's operator and the producer's, so a verifier labels them self-attested (specification 4.4), and the step is located in the transcript the harness wrote, not in independent telemetry (V12). The verifier and agent are in the same test environment. There are no signatures, receipts, checkpoints, telemetry spans, or ledger conformance checks. For entries that are recorded in a ledger, with `recorded` and `derivation` fields, a signed checkpoint and inclusion proofs, see the repository's [`examples/`](../) entries and [`test-vectors/ledger-small.json`](../../test-vectors/ledger-small.json), and sections 7 and 9 of the [specification](../../spec/ALF-0.1-strawman.md). The sample checks an answer-to-step mapping; it does not establish that the trace came from a separately trusted source. The capture includes only synthetic data. Do not publish captures from real agents without reviewing the source files for secrets or personal data.

References: [Harbor source used for the trial](https://github.com/harbor-framework/harbor/tree/b5c037049787823c6cd68e804bc84197916e56a7), [ATIF documentation](https://atif.harborframework.com/), [ALF specification and schemas](../../spec/ALF-0.1-strawman.md) in this repository (the importer reads `../../schemas/`, so it always checks against the current schemas). Harbor mappings: [annex section G](../../spec/annex-mappings.md).
