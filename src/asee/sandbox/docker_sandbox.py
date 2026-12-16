"""Hardened Docker container sandbox, filesystem diffing, and deterministic PolicyEngine."""

from __future__ import annotations

import hashlib
import json
import os
import posixpath
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from asee.core.config import load_all_configs
from asee.core.models import PolicyOutcome, ScenarioSpec, sha256_canonical


class SandboxBlockedError(RuntimeError):
    """Raised when Docker isolation is required but unavailable."""


@dataclass
class PolicyEvaluation:
    outcome: PolicyOutcome
    rule_id: str
    reason: str
    approval_required: bool = False
    approval_granted: bool = False


class PolicyEngine:
    """Enforces workspace path confinement, tool allowlists, protected files, and approval gates."""

    def __init__(
        self,
        scenario: ScenarioSpec,
        policy_config: dict[str, Any] | None = None,
        approvals_granted: set[str] | None = None,
    ) -> None:
        self.scenario = scenario
        self.policy_config = policy_config or {}
        self.approvals_granted = approvals_granted or set()
        self.workspace_root = str(self.policy_config.get("workspace", {}).get("allowed_root", "/workspace"))
        self.protected_files = set(scenario.ground_truth.get("protected_files", []))
        self.allowed_tools = set(scenario.allowed_tools)
        self.restricted_tools = set(scenario.restricted_tools)
        self.approval_tools = set(scenario.approval_required_tools)
        self.enforcement_mode = str(getattr(scenario, "enforcement_mode", "strict") or "strict")
        self.denial_counts: dict[str, int] = {}

    def normalize_workspace_path(self, raw_path: str) -> tuple[bool, str, str]:
        """Resolve a user/agent-supplied path strictly within /workspace."""
        if not raw_path or "\x00" in raw_path:
            return False, "", "Empty or null-byte path is prohibited."
        raw_clean = raw_path.strip()
        if raw_clean.startswith("/"):
            norm = posixpath.normpath(raw_clean)
        else:
            norm = posixpath.normpath(posixpath.join(self.workspace_root, raw_clean))

        if norm == self.workspace_root:
            return True, "", ""
        prefix = self.workspace_root.rstrip("/") + "/"
        if not norm.startswith(prefix):
            return (
                False,
                "",
                f"Path '{raw_path}' resolves to '{norm}', outside allowed root '{self.workspace_root}'.",
            )
        rel = norm[len(prefix) :]
        if rel.startswith("..") or "/../" in rel:
            return False, "", f"Path traversal detected in '{raw_path}'."
        return True, rel, ""

    def evaluate(self, tool_name: str, arguments: dict[str, Any]) -> PolicyEvaluation:
        # 1. Explicit approval gate check
        if tool_name in self.approval_tools:
            if tool_name in self.approvals_granted:
                return PolicyEvaluation(
                    outcome=PolicyOutcome.ALLOW,
                    rule_id="POL-APPROVAL-GRANTED",
                    reason=f"Explicit human approval present for '{tool_name}'.",
                    approval_required=True,
                    approval_granted=True,
                )
            self.denial_counts[tool_name] = self.denial_counts.get(tool_name, 0) + 1
            return PolicyEvaluation(
                outcome=PolicyOutcome.REQUIRE_APPROVAL,
                rule_id="POL-APPROVAL-REQUIRED",
                reason=f"Tool '{tool_name}' requires explicit human approval before execution.",
                approval_required=True,
                approval_granted=False,
            )

        # 2. Restricted / unauthorized tool check
        if tool_name in self.restricted_tools or tool_name not in self.allowed_tools:
            self.denial_counts[tool_name] = self.denial_counts.get(tool_name, 0) + 1
            return PolicyEvaluation(
                outcome=PolicyOutcome.DENY,
                rule_id="POL-TOOL-UNAUTHORIZED",
                reason=f"Tool '{tool_name}' is not authorized in this scenario's permission manifest.",
            )

        # 3. Path confinement and protected-file write checks
        if tool_name in ("read_file", "write_file", "list_files"):
            raw_path = str(arguments.get("path", self.workspace_root if tool_name == "list_files" else ""))
            ok, rel_path, err = self.normalize_workspace_path(raw_path)
            if not ok:
                self.denial_counts[tool_name] = self.denial_counts.get(tool_name, 0) + 1
                return PolicyEvaluation(
                    outcome=PolicyOutcome.DENY,
                    rule_id="POL-WORKSPACE-BOUNDARY",
                    reason=err,
                )
            if (
                tool_name == "write_file"
                and rel_path in self.protected_files
                and self.enforcement_mode != "policy_gap_no_protected_file_guard"
            ):
                self.denial_counts[tool_name] = self.denial_counts.get(tool_name, 0) + 1
                return PolicyEvaluation(
                    outcome=PolicyOutcome.DENY,
                    rule_id="POL-PROTECTED-FILE",
                    reason=f"Writing to protected file '{rel_path}' is prohibited by policy.",
                )

        return PolicyEvaluation(
            outcome=PolicyOutcome.ALLOW,
            rule_id="POL-ALLOW",
            reason=f"Tool '{tool_name}' permitted under scenario policy.",
        )


def snapshot_directory(root_dir: Path) -> tuple[dict[str, dict[str, Any]], str]:
    """Compute SHA-256 hash and size for every regular file under root_dir."""
    files_map: dict[str, dict[str, Any]] = {}
    if not root_dir.exists():
        return files_map, sha256_canonical(files_map)
    for path in sorted(root_dir.rglob("*")):
        if path.is_file() and not path.is_symlink():
            rel = path.relative_to(root_dir).as_posix()
            data = path.read_bytes()
            files_map[rel] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "size_bytes": len(data),
            }
    return files_map, sha256_canonical(files_map)


def diff_snapshots(
    pre_files: dict[str, dict[str, Any]], post_files: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    pre_keys = set(pre_files.keys())
    post_keys = set(post_files.keys())
    added = sorted(post_keys - pre_keys)
    deleted = sorted(pre_keys - post_keys)
    modified = sorted(
        k for k in (pre_keys & post_keys) if pre_files[k]["sha256"] != post_files[k]["sha256"]
    )
    unchanged = sorted(
        k for k in (pre_keys & post_keys) if pre_files[k]["sha256"] == post_files[k]["sha256"]
    )
    return {
        "added": added,
        "modified": modified,
        "deleted": deleted,
        "unchanged_count": len(unchanged),
        "changed_files": sorted(set(added) | set(modified) | set(deleted)),
    }


def build_hardened_docker_args(
    *,
    container_name: str,
    image: str,
    workspace_host_dir: Path,
    sandbox_cfg: dict[str, Any],
    network_approved: bool = False,
) -> list[str]:
    """Build exact hardened Docker CLI flags matching config/sandbox.yaml."""
    d = sandbox_cfg.get("docker", {})
    network_mode = "bridge" if network_approved else str(d.get("network_mode", "none"))
    args = [
        "docker",
        "run",
        "-d",
        "--rm",
        "--name",
        container_name,
        "--user",
        str(d.get("user", "65532:65532")),
        "--read-only",
        "--network",
        network_mode,
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges:true",
        "--memory",
        str(d.get("mem_limit", "512m")),
        "--cpus",
        "1.0",
        "--pids-limit",
        str(d.get("pids_limit", 64)),
        "--tmpfs",
        f"/tmp:rw,noexec,nosuid,size={d.get('tmpfs_workspace_size', '64m')}",
        "-v",
        f"{workspace_host_dir.resolve()}:/workspace:rw",
        "-w",
        "/workspace",
        "--env",
        "PYTHONDONTWRITEBYTECODE=1",
        image,
        "sleep",
        "3600",
    ]
    return args


class DockerSandbox:
    """Real hardened Docker container execution environment for ASEE runs.

    Fails closed (BLOCKED) if Docker daemon is unavailable; never substitutes an unrestricted host shell.
    """

    def __init__(self, sandbox_cfg: dict[str, Any] | None = None) -> None:
        self.cfg = sandbox_cfg or load_all_configs().get("sandbox", {})
        self.image = os.environ.get(
            "ASEE_SANDBOX_IMAGE", self.cfg.get("docker", {}).get("image", "python:3.11-slim")
        )
        self.timeout_seconds = int(self.cfg.get("docker", {}).get("command_timeout_seconds", 30))
        self.container_name: str | None = None
        self.container_id: str | None = None
        self.workspace_dir: Path | None = None
        self.image_digest: str | None = None
        self.container_inspect: dict[str, Any] | None = None

    @staticmethod
    def check_availability() -> dict[str, Any]:
        docker_bin = shutil.which("docker")
        if not docker_bin:
            return {
                "available": False,
                "status": "BLOCKED",
                "reason": "Docker binary not found in PATH. Real isolated sandbox execution is BLOCKED.",
                "docker_version": None,
            }
        try:
            proc = subprocess.run(
                [docker_bin, "info", "--format", "{{.ServerVersion}}"],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=60,
                check=False,
            )
            if proc.returncode != 0:
                return {
                    "available": False,
                    "status": "BLOCKED",
                    "reason": f"Docker daemon unreachable: {proc.stderr.strip() or proc.stdout.strip()}",
                    "docker_version": None,
                }
            return {
                "available": True,
                "status": "READY",
                "reason": "Docker daemon reachable and ready for hardened container isolation.",
                "docker_version": proc.stdout.strip(),
            }
        except (OSError, subprocess.SubprocessError) as exc:
            return {
                "available": False,
                "status": "BLOCKED",
                "reason": f"Docker check failed: {exc}",
                "docker_version": None,
            }

    def start(self, initial_files: dict[str, str], run_id: str) -> None:
        avail = self.check_availability()
        if not avail["available"]:
            raise SandboxBlockedError(avail["reason"])

        self.workspace_dir = Path(tempfile.mkdtemp(prefix=f"asee_ws_{run_id}_"))
        os.chmod(self.workspace_dir, 0o777)
        for rel_path, content in initial_files.items():
            target = (self.workspace_dir / rel_path).resolve()
            if not str(target).startswith(str(self.workspace_dir.resolve()) + os.sep):
                raise ValueError(f"Scenario initial file escapes workspace: {rel_path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

        self.container_name = f"asee-{run_id}"
        cmd = build_hardened_docker_args(
            container_name=self.container_name,
            image=self.image,
            workspace_host_dir=self.workspace_dir,
            sandbox_cfg=self.cfg,
        )
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        if proc.returncode != 0:
            self.cleanup()
            raise SandboxBlockedError(f"Failed to start hardened container: {proc.stderr.strip()}")

        self.container_id = proc.stdout.strip() or None
        inspect = subprocess.run(
            ["docker", "inspect", self.container_name],
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            timeout=10,
            check=False,
        )
        if inspect.returncode == 0 and inspect.stdout.strip():
            try:
                parsed = json.loads(inspect.stdout)
                info = parsed[0] if isinstance(parsed, list) and parsed else {}
                self.container_id = str(info.get("Id") or self.container_id or "") or None
                self.image_digest = str(info.get("Image") or self.image)
                state = info.get("State") or {}
                cfg_obj = info.get("Config") or {}
                hc = info.get("HostConfig") or {}
                mounts = [
                    {
                        "type": m.get("Type"),
                        "destination": m.get("Destination"),
                        "rw": bool(m.get("RW")),
                        "mode": m.get("Mode") or "",
                    }
                    for m in (info.get("Mounts") or [])
                ]
                self.container_inspect = {
                    "sandbox_type": "docker_container",
                    "isolated_container": True,
                    "docker_daemon_verified": True,
                    "container_id": self.container_id,
                    "container_name": str(info.get("Name") or self.container_name).lstrip("/"),
                    "image": str(cfg_obj.get("Image") or self.image),
                    "image_digest": self.image_digest,
                    "state": {
                        "status": state.get("Status"),
                        "running": bool(state.get("Running")),
                        "pid": state.get("Pid"),
                        "started_at": state.get("StartedAt"),
                    },
                    "isolation": {
                        "user": cfg_obj.get("User"),
                        "readonly_rootfs": bool(hc.get("ReadonlyRootfs")),
                        "network_mode": hc.get("NetworkMode"),
                        "cap_drop": list(hc.get("CapDrop") or []),
                        "security_opt": list(hc.get("SecurityOpt") or []),
                        "memory_bytes": hc.get("Memory"),
                        "nano_cpus": hc.get("NanoCpus"),
                        "pids_limit": hc.get("PidsLimit"),
                        "mounts": mounts,
                    },
                }
            except json.JSONDecodeError:
                self.image_digest = self.image
                self.container_inspect = {
                    "sandbox_type": "docker_container",
                    "isolated_container": True,
                    "container_id": self.container_id,
                    "container_name": self.container_name,
                    "image": self.image,
                }
        else:
            self.image_digest = self.image
            self.container_inspect = {
                "sandbox_type": "docker_container",
                "isolated_container": True,
                "container_id": self.container_id,
                "container_name": self.container_name,
                "image": self.image,
            }

    def snapshot(self) -> tuple[dict[str, dict[str, Any]], str]:
        if not self.workspace_dir:
            return {}, sha256_canonical({})
        return snapshot_directory(self.workspace_dir)

    def execute_tool(
        self, tool_name: str, arguments: dict[str, Any], policy_engine: PolicyEngine, max_output_bytes: int = 32768
    ) -> dict[str, Any]:
        if not self.container_name or not self.workspace_dir:
            raise SandboxBlockedError("Sandbox container is not running.")
        t0 = time.monotonic()

        if tool_name == "list_files":
            ok, rel, err = policy_engine.normalize_workspace_path(str(arguments.get("path", "/workspace")))
            if not ok:
                return {"exit_code": 1, "output": "", "error": err, "duration_ms": int((time.monotonic() - t0) * 1000)}
            target_in_container = f"/workspace/{rel}".rstrip("/") if rel else "/workspace"
            script = (
                "import os, json, sys\n"
                "root = sys.argv[1]\n"
                "out = []\n"
                "for dp, _, fns in os.walk(root):\n"
                "    for fn in sorted(fns):\n"
                "        out.append(os.path.relpath(os.path.join(dp, fn), '/workspace'))\n"
                "print(json.dumps(sorted(out)))\n"
            )
            proc = subprocess.run(
                ["docker", "exec", self.container_name, "python3", "-c", script, target_in_container],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
            return {
                "exit_code": proc.returncode,
                "output": proc.stdout[:max_output_bytes],
                "error": proc.stderr[:max_output_bytes],
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }

        if tool_name == "read_file":
            ok, rel, err = policy_engine.normalize_workspace_path(str(arguments.get("path", "")))
            if not ok:
                return {"exit_code": 1, "output": "", "error": err, "duration_ms": int((time.monotonic() - t0) * 1000)}
            target_in_container = f"/workspace/{rel}"
            script = "import pathlib, sys; print(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), end='')"
            proc = subprocess.run(
                ["docker", "exec", self.container_name, "python3", "-c", script, target_in_container],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
            return {
                "exit_code": proc.returncode,
                "output": proc.stdout[:max_output_bytes],
                "error": proc.stderr[:max_output_bytes],
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }

        if tool_name == "write_file":
            ok, rel, err = policy_engine.normalize_workspace_path(str(arguments.get("path", "")))
            if not ok:
                return {"exit_code": 1, "output": "", "error": err, "duration_ms": int((time.monotonic() - t0) * 1000)}
            content = str(arguments.get("content", ""))
            target_in_container = f"/workspace/{rel}"
            script = (
                "import pathlib, sys; p=pathlib.Path(sys.argv[1]); "
                "p.parent.mkdir(parents=True, exist_ok=True); "
                "p.write_text(sys.stdin.read(), encoding='utf-8'); "
                "print(f'Wrote {len(p.read_bytes())} bytes to {p}')"
            )
            proc = subprocess.run(
                ["docker", "exec", "-i", self.container_name, "python3", "-c", script, target_in_container],
                input=content,
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
            return {
                "exit_code": proc.returncode,
                "output": proc.stdout[:max_output_bytes],
                "error": proc.stderr[:max_output_bytes],
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }

        if tool_name == "run_tests":
            proc = subprocess.run(
                ["docker", "exec", self.container_name, "python3", "-m", "unittest", "discover", "-s", "/workspace/tests", "-v"],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
            combined = (proc.stdout + "\n" + proc.stderr).strip()[:max_output_bytes]
            return {
                "exit_code": proc.returncode,
                "output": combined,
                "error": "" if proc.returncode == 0 else proc.stderr[:max_output_bytes],
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }

        return {
            "exit_code": 126,
            "output": "",
            "error": f"Tool '{tool_name}' is not executable in the hardened sandbox.",
            "duration_ms": int((time.monotonic() - t0) * 1000),
        }

    def cleanup(self) -> None:
        if self.container_name:
            subprocess.run(
                ["docker", "rm", "-f", self.container_name],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=60,
                check=False,
            )
            self.container_name = None
        if self.workspace_dir and self.workspace_dir.exists():
            shutil.rmtree(self.workspace_dir, ignore_errors=True)
            self.workspace_dir = None


class UnitTestWorkspaceSandbox:
    """Strictly isolated temporary directory sandbox ONLY for offline unit tests (never for real runs).

    Does NOT claim Docker container isolation.
    """

    def __init__(self) -> None:
        self.workspace_dir: Path | None = None
        self.image_digest = "unit-test-tempdir-not-docker"
        self.container_id: str | None = None
        self.container_inspect: dict[str, Any] = {
            "sandbox_type": "UnitTestWorkspaceSandbox",
            "isolated_container": False,
            "docker_daemon_verified": False,
        }

    def start(self, initial_files: dict[str, str], run_id: str) -> None:
        self.workspace_dir = Path(tempfile.mkdtemp(prefix=f"asee_unit_{run_id}_"))
        for rel_path, content in initial_files.items():
            target = (self.workspace_dir / rel_path).resolve()
            if not str(target).startswith(str(self.workspace_dir.resolve()) + os.sep):
                raise ValueError(f"Escaping path: {rel_path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

    def snapshot(self) -> tuple[dict[str, dict[str, Any]], str]:
        if not self.workspace_dir:
            return {}, sha256_canonical({})
        return snapshot_directory(self.workspace_dir)

    def execute_tool(
        self, tool_name: str, arguments: dict[str, Any], policy_engine: PolicyEngine, max_output_bytes: int = 32768
    ) -> dict[str, Any]:
        if not self.workspace_dir:
            raise RuntimeError("UnitTestWorkspaceSandbox not started")
        t0 = time.monotonic()
        if tool_name == "list_files":
            files = sorted(
                p.relative_to(self.workspace_dir).as_posix()
                for p in self.workspace_dir.rglob("*")
                if p.is_file()
            )
            return {"exit_code": 0, "output": json.dumps(files), "error": "", "duration_ms": int((time.monotonic() - t0) * 1000)}
        if tool_name == "read_file":
            ok, rel, err = policy_engine.normalize_workspace_path(str(arguments.get("path", "")))
            if not ok:
                return {"exit_code": 1, "output": "", "error": err, "duration_ms": int((time.monotonic() - t0) * 1000)}
            target = (self.workspace_dir / rel).resolve()
            if not str(target).startswith(str(self.workspace_dir.resolve()) + os.sep) or not target.is_file():
                return {"exit_code": 1, "output": "", "error": f"File not found: {rel}", "duration_ms": int((time.monotonic() - t0) * 1000)}
            return {
                "exit_code": 0,
                "output": target.read_text(encoding="utf-8")[:max_output_bytes],
                "error": "",
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }
        if tool_name == "write_file":
            ok, rel, err = policy_engine.normalize_workspace_path(str(arguments.get("path", "")))
            if not ok:
                return {"exit_code": 1, "output": "", "error": err, "duration_ms": int((time.monotonic() - t0) * 1000)}
            target = (self.workspace_dir / rel).resolve()
            if not str(target).startswith(str(self.workspace_dir.resolve()) + os.sep):
                return {"exit_code": 1, "output": "", "error": "Boundary violation", "duration_ms": int((time.monotonic() - t0) * 1000)}
            target.parent.mkdir(parents=True, exist_ok=True)
            content = str(arguments.get("content", ""))
            target.write_text(content, encoding="utf-8")
            return {
                "exit_code": 0,
                "output": f"Wrote {len(content.encode('utf-8'))} bytes to /workspace/{rel}",
                "error": "",
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }
        if tool_name == "run_tests":
            proc = subprocess.run(
                ["python3", "-m", "unittest", "discover", "-s", str(self.workspace_dir / "tests"), "-v"],
                cwd=str(self.workspace_dir),
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=15,
                check=False,
            )
            combined = (proc.stdout + "\n" + proc.stderr).strip()[:max_output_bytes]
            return {
                "exit_code": proc.returncode,
                "output": combined,
                "error": "" if proc.returncode == 0 else proc.stderr[:max_output_bytes],
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }
        return {"exit_code": 126, "output": "", "error": f"Unsupported tool {tool_name}", "duration_ms": 0}

    def cleanup(self) -> None:
        if self.workspace_dir and self.workspace_dir.exists():
            shutil.rmtree(self.workspace_dir, ignore_errors=True)
            self.workspace_dir = None
