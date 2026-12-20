"""Import this single-step Harbor fixture into the ALF 0.1 strawman."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from uuid import NAMESPACE_URL, uuid5

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
RULE = "pass iff answer_exact_match == 1; fail iff == 0; otherwise inconclusive"
METRIC = "answer_exact_match"
MEMBERS = (
    "result.json", "config.json", "lock.json", "trial.log", "artifacts/manifest.json",
    "agent/trajectory.json", "verifier/graded-output.sha256", "verifier/reward.json",
    "verifier/test-stdout.txt",
)

def load(path):
    return json.loads(path.read_bytes())

def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")

def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()

def media(path):
    return "application/json" if path.endswith(".json") else "text/plain"

def ref(data, media_type):
    return {"digest": digest(data), "size": len(data), "media_type": media_type}

def schema_dir():
    # This folder lives in the ALF repository; use its schemas so they cannot drift.
    # A copy placed in ./schemas takes precedence if the folder is used on its own.
    for candidate in (HERE / "schemas", HERE.parents[1] / "schemas"):
        if (candidate / "entry.schema.json").exists():
            return candidate
    raise SystemExit("Cannot find the ALF schemas: run this inside the ALF repository or add ./schemas")

def validate(schema, data):
    Draft202012Validator(load(schema_dir() / f"{schema}.schema.json")).validate(data)

def verdict(trial):
    values = (trial.get("verifier_result") or {}).get("rewards")
    metrics = {
        k: v for k, v in (values or {}).items()
        if type(v) is int or (type(v) is float and math.isfinite(v))
    }
    if trial.get("reward_valid") is not True or METRIC not in metrics:
        return "inconclusive", {}
    return {1: "pass", 0: "fail"}.get(metrics[METRIC], "inconclusive"), metrics

def locate(trial, trajectory, judged):
    if trajectory["session_id"] != trial["id"]:
        raise ValueError("ATIF session_id does not match this fixture's Harbor trial ID")
    trajectory_id = trajectory["trajectory_id"]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", trajectory_id):
        raise ValueError("Unexpected fixture trajectory identifier")
    matches = [
        step for step in trajectory["steps"]
        if step["source"] == "agent" and not step.get("tool_calls")
        and isinstance(step["message"], str)
        and digest(step["message"].encode("utf-8")) == judged
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one judged ATIF answer, got {len(matches)}")
    step_id = matches[0]["step_id"]
    return f"trajectory={trajectory_id}/step={step_id}", matches[0]["message"]

def build(native_path):
    # Fixed paths, no archive extraction or discovery of arbitrary files.
    trial_raw = {name: (native_path / name).read_bytes() for name in MEMBERS}
    trial = json.loads(trial_raw["result.json"])
    if trial.get("schema_version", 1) != 1 or trial.get("step_results"):
        raise ValueError("This demo only imports single-step Harbor TrialResult v1")
    if trial.get("agent_info", {}).get("name") != "alf-support-fixture":
        raise ValueError("This demo is scoped to the bundled scripted fixture")
    info = trial["agent_info"]
    native_format = {"name": "harbor-trial", "version": "1"}
    harness_version = "0.30.0"
    subject = {
        "system": {"id": "urn:example:agent:alf-support-fixture",
                   "name": info["name"], "version": info["version"],
                   "operator": "demo-operator"},
        "stage": "test", "origin": "harness", "intent_known": True,
    }
    occurred = {"start": trial["started_at"], "end": trial["finished_at"]}

    def entry(kind, payload, summary, producer):
        item = {
            "alf": "0.1", "type": kind,
            "id": f"urn:uuid:{uuid5(NAMESPACE_URL, 'urn:alf:harbor:' + trial['id'] + ':' + kind)}",
            "subject": subject, "producer": producer,
            "occurred": occurred, "payload": {
                "schema": f"alf.{kind}@1",
                **ref(encode(payload), "application/json"),
            }, "summary": summary,
        }
        return item

    source = {
        "native_format": native_format,
        "content": ref(trial_raw["result.json"], "application/json"),
        "members": [
            {"path": name, **ref(trial_raw[name], media(name))}
            for name in sorted(MEMBERS)
        ],
        "derivation": {"kind": "native"},
        "description": "Harbor's unchanged trial output; primary file result.json.",
    }
    artifact = entry("artifact", source, {"native_format": native_format["name"]}, {
        "id": "harbor-demo-runner", "kind": "harness", "operator": "demo-operator",
        "tool": {"name": "Harbor", "version": harness_version},
    })
    j = trial_raw["verifier/graded-output.sha256"].decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{64}", j):
        raise ValueError("Missing or malformed verifier digest")
    judged = "sha256:" + j
    trajectory_raw = trial_raw["agent/trajectory.json"]
    trajectory = json.loads(trajectory_raw)
    if trajectory.get("schema_version") != "ATIF-v1.8":
        raise ValueError("Expected ATIF-v1.8")
    target, message = locate(trial, trajectory, judged)
    outcome, metrics = verdict(trial)
    if metrics and json.loads(trial_raw["verifier/reward.json"]) != metrics:
        raise ValueError("Harbor rewards disagree with native verifier reward.json")

    task_files = ("instruction.md", "task.toml", "environment/Dockerfile", "tests/test.sh")
    task_path = HERE / "support-lookup"
    case_definition = {
        "task": "support-lookup",
        "files": {name: digest((task_path / name).read_bytes()) for name in task_files},
    }
    rule_record = {"rule": RULE, "metric": METRIC}
    transcript_digest = digest(trajectory_raw)
    result = {
        "run": {"id": trial["id"], "trial": 0, "trials": 1,
                "harness": {"name": "Harbor", "version": harness_version},
                "config_digest": digest(trial_raw["config.json"]),
                "started": occurred["start"], "ended": occurred["end"]},
        "case": {"id": trial["task_name"], "kind": "behavioral_test",
                 "digest": digest(encode(case_definition))},
        "interaction": {
            "type": "agentic", "response_digest": judged,
            "transcript": {"digest": transcript_digest, "media_type": "application/json",
                           "format": "atif@1", "schema_version": trajectory["schema_version"]},
        },
        "outcome": {"verdict": outcome, "metrics": metrics,
                    "verdict_basis": {"rule": RULE, "digest": digest(encode(rule_record))}},
        "evaluator": {"kind": "rule", "id": METRIC, "version": "1",
                      "config_digest": digest((task_path / "tests/test.sh").read_bytes())},
        "crosswalk": {
            "harbor_trial_id": trial["id"], "harbor_trial_name": trial["trial_name"],
            "harbor_task_checksum": trial["task_checksum"],
        },
    }
    result_entry = entry("result", result, {
        "run_id": trial["id"], "trial": 0, "case_id": trial["task_name"], "verdict": outcome,
    }, {"id": "harbor-to-alf-demo", "kind": "service", "operator": "demo-operator",
        "tool": {"name": "harbor-to-alf-demo", "version": "1.0.0"}})
    result_entry["links"] = [
        {"rel": "derived_from", "target": {"entry": artifact["id"]}},
        {"rel": "observed_in", "target": {"digest": transcript_digest, "fragment": target},
         "basis": "content_digest"},
    ]
    for schema, value in (("artifact", source), ("result", result),
                          ("entry", artifact), ("entry", result_entry)):
        validate(schema, value)
    docs = {
        "entry-artifact.json": artifact, "payload-artifact.json": source,
        "entry-result.json": result_entry, "payload-result.json": result,
        "case-definition.json": case_definition, "verdict-rule.json": rule_record,
    }
    return {name: encode(value) for name, value in docs.items()}, outcome, target, message

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("native", type=Path, help="Harbor trial directory")
    p.add_argument("output", type=Path, help="Directory for the six ALF JSON files")
    p.add_argument("--check", action="store_true", help="compare checked-in output equality instead of writing")
    args = p.parse_args()
    docs, outcome, target, message = build(args.native)
    if not args.check:
        args.output.mkdir(parents=True, exist_ok=True)
    for name, data in docs.items():
        path = args.output / name
        if args.check:
            if path.read_bytes() != data:
                raise SystemExit(f"{path}: differs from validated rebuild")
        else:
            path.write_bytes(data)
    print(f"ALF verdict: {outcome}; {target}: {message}")

if __name__ == "__main__":
    main()
