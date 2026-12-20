"""Tiny Bubblewrap backend for this trusted demo on usr-merged Linux.

A filesystem adapter for this fixture, not a production Harbor environment.
The stock Docker backend is preferred for general tasks.
"""
import asyncio
import os
import shutil
import tempfile
from pathlib import Path, PurePosixPath

from harbor.environments.base import BaseEnvironment, ExecResult


class FixtureEnvironment(BaseEnvironment):
    @staticmethod
    def type():
        return "alf-fixture-bwrap"

    def _validate_definition(self):
        if not shutil.which("bwrap"):
            raise RuntimeError("Bubblewrap is required for this backend")

    async def start(self, force_build):
        self.temp = tempfile.TemporaryDirectory(prefix="alf-harbor-")
        self.root = Path(self.temp.name)
        for path in ("work", "logs/agent", "logs/verifier", "logs/artifacts", "tests"):
            (self.root / path).mkdir(parents=True, exist_ok=True)

    async def stop(self, delete):
        if hasattr(self, "temp"):
            self.temp.cleanup()

    def host(self, path):
        path = PurePosixPath(path)
        if not path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Invalid fixture path: {path}")
        out = self.root.joinpath(*path.parts[1:])
        if not out.resolve().is_relative_to(self.root.resolve()):
            raise ValueError(f"Path escaped fixture root: {path}")
        return out

    async def upload_file(self, source_path, target_path):
        out = self.host(target_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, out)

    async def upload_dir(self, source_dir, target_dir):
        shutil.copytree(source_dir, self.host(target_dir), dirs_exist_ok=True)

    async def download_file(self, source_path, target_path):
        target = Path(target_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.host(source_path), target)

    async def download_dir(self, source_dir, target_dir):
        shutil.copytree(self.host(source_dir), target_dir, dirs_exist_ok=True)

    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None):
        # No access to the home directory or repository inside the child.
        args = ["bwrap", "--die-with-parent", "--clearenv",
                "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
                "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                "--dev", "/dev", "--tmpfs", "/tmp",
                "--setenv", "PATH", "/usr/bin:/bin"]
        for name in ("work", "logs", "tests"):
            args.extend(("--bind", str(self.root / name), f"/{name}"))
        args += ["--chdir", cwd or "/work", "--", "/bin/bash", "-c", command]
        proc = await asyncio.create_subprocess_exec(
            *args, env={"PATH": os.defpath},
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout_sec or 30)
        except (TimeoutError, asyncio.CancelledError):
            proc.kill()
            await proc.wait()
            raise
        return ExecResult(stdout=stdout.decode(errors="replace"),
                          stderr=stderr.decode(errors="replace"), return_code=proc.returncode)
