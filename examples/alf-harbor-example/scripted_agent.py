"""A deterministic, model-free Harbor agent for a public toy task."""
import asyncio
import tempfile
from pathlib import Path

from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities
from harbor.models.trajectories.trajectory import Trajectory


class ScriptedAgent(BaseAgent):
    capabilities = AgentCapabilities(atif=True)

    @staticmethod
    def name():
        return "alf-support-fixture"

    def version(self):
        return "1.0.0"

    async def setup(self, environment):
        pass

    async def run(self, instruction, environment, context):
        async def lookup(key, attempt=1):
            await asyncio.sleep(0)
            if key == "policy" and attempt == 1:
                return "TEMPORARILY_UNAVAILABLE"
            return {"order": "SHIPPED", "policy": "STANDARD"}[key]

        def step(n, message, calls):
            return dict(
                step_id=n, source="agent", message=message, llm_call_count=0,
                tool_calls=[
                    dict(tool_call_id=cid, function_name="lookup",
                         arguments={"key": key, "attempt": attempt})
                    for cid, key, attempt, _ in calls
                ],
                observation={"results": [
                    dict(source_call_id=cid, content=value) for cid, _, _, value in calls
                ]},
            )

        order, first_policy = await asyncio.gather(lookup("order"), lookup("policy"))
        policy = await lookup("policy", 2)
        answer = f"{order}; {policy}"
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "answer.txt"
            path.write_bytes(answer.encode("utf-8"))
            await environment.upload_file(path, "/work/answer.txt")

        doc = Trajectory.model_validate({
            "schema_version": "ATIF-v1.8",
            "session_id": str(self.context_id),
            "trajectory_id": "support-demo",
            "agent": {"name": self.name(), "version": self.version()},
            "steps": [
                {"step_id": 1, "source": "user", "message": instruction.strip()},
                step(2, "Look up order and policy in parallel.", [
                    ("order-1", "order", 1, order),
                    ("policy-1", "policy", 1, first_policy),
                ]),
                step(3, "Retry the policy lookup.", [("policy-2", "policy", 2, policy)]),
                {"step_id": 4, "source": "agent", "message": answer, "llm_call_count": 0},
            ],
        })
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        (self.logs_dir / "trajectory.json").write_text(doc.model_dump_json(exclude_none=True, indent=2) + "\n")
