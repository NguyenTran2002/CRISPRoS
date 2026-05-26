"""Tests for the Python <-> R subprocess bridge.

The bridge is exercised entirely through `monkeypatch` against
`subprocess.run`; no test actually invokes `Rscript`. Per the Stage-2
architecture lock (docs/architecture-v2.md §8.1) the R service lives
inside tools-ml but is reached via subprocess to keep Python <-> R
coupling loose.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
import r_bridge

from shared.errors import RemoteDispatchError


class _FakeCompleted:
    def __init__(self, *, stdout: str, stderr: str, returncode: int) -> None:
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def _ensure_script_exists(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Point r_bridge at a tmp directory that contains a dummy script file.

    The bridge resolves scripts under `services/tools-ml/rscripts/`. The
    real D2.1/D2.2/D5.1 scripts live there, but for "does it find the
    file" tests we steer the bridge at a tmp directory so we can also
    verify the missing-file path independently.
    """
    monkeypatch.setattr(r_bridge, "_RSCRIPTS_DIR", tmp_path)
    script = tmp_path / "fake_tool.R"
    script.write_text("# placeholder; never executed because subprocess.run is monkeypatched\n")
    return script


def test_happy_path_parses_stdout_json(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    script = _ensure_script_exists(monkeypatch, tmp_path)
    captured: dict[str, Any] = {}

    def _fake_run(cmd: list[str], **kwargs: Any) -> _FakeCompleted:
        captured["cmd"] = cmd
        captured["kwargs"] = kwargs
        return _FakeCompleted(
            stdout=json.dumps({"score": 0.5, "score_scale": "zero_to_one"}),
            stderr="",
            returncode=0,
        )

    monkeypatch.setattr(subprocess, "run", _fake_run)
    out = r_bridge.call_r_script("fake_tool", {"k": "v"})
    assert out == {"score": 0.5, "score_scale": "zero_to_one"}
    assert captured["cmd"][1] == str(script)
    # argv[2] is the JSON payload.
    assert json.loads(captured["cmd"][2]) == {"k": "v"}


def test_nonzero_returncode_raises_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _ensure_script_exists(monkeypatch, tmp_path)

    def _fake_run(cmd: list[str], **kwargs: Any) -> _FakeCompleted:
        return _FakeCompleted(stdout="{}", stderr="R blew up", returncode=2)

    monkeypatch.setattr(subprocess, "run", _fake_run)
    with pytest.raises(RemoteDispatchError) as excinfo:
        r_bridge.call_r_script("fake_tool", {})
    err = excinfo.value
    assert err.tool_name == "r_service"
    assert err.status_code == 2
    assert "R blew up" in err.body_excerpt


def test_invalid_json_stdout_raises_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _ensure_script_exists(monkeypatch, tmp_path)

    def _fake_run(cmd: list[str], **kwargs: Any) -> _FakeCompleted:
        return _FakeCompleted(stdout="not json at all", stderr="", returncode=0)

    monkeypatch.setattr(subprocess, "run", _fake_run)
    with pytest.raises(RemoteDispatchError) as excinfo:
        r_bridge.call_r_script("fake_tool", {})
    assert "not json at all" in excinfo.value.body_excerpt


def test_missing_script_file_raises_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Point the bridge at an empty tmp dir; no script file present.
    monkeypatch.setattr(r_bridge, "_RSCRIPTS_DIR", tmp_path)

    def _should_not_run(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("subprocess.run must not be invoked when script is missing")

    monkeypatch.setattr(subprocess, "run", _should_not_run)
    with pytest.raises(RemoteDispatchError) as excinfo:
        r_bridge.call_r_script("never_exists", {})
    assert "R script not found" in excinfo.value.body_excerpt


def test_script_name_resolves_to_rscripts_dir(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    script = _ensure_script_exists(monkeypatch, tmp_path)

    captured_cmd: list[str] = []

    def _fake_run(cmd: list[str], **kwargs: Any) -> _FakeCompleted:
        captured_cmd.extend(cmd)
        return _FakeCompleted(stdout=json.dumps({"ok": True}), stderr="", returncode=0)

    monkeypatch.setattr(subprocess, "run", _fake_run)
    r_bridge.call_r_script("fake_tool", {})
    # cmd is [rscript_bin, <abs path to fake_tool.R>, <json>]
    assert captured_cmd[1] == str(script)
    assert captured_cmd[1].endswith("fake_tool.R")


def test_rscript_bin_env_var_override_is_respected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _ensure_script_exists(monkeypatch, tmp_path)
    monkeypatch.setenv("RSCRIPT_BIN", "/opt/Rscript-custom")

    captured_cmd: list[str] = []

    def _fake_run(cmd: list[str], **kwargs: Any) -> _FakeCompleted:
        captured_cmd.extend(cmd)
        return _FakeCompleted(stdout=json.dumps({"ok": True}), stderr="", returncode=0)

    monkeypatch.setattr(subprocess, "run", _fake_run)
    r_bridge.call_r_script("fake_tool", {})
    assert captured_cmd[0] == "/opt/Rscript-custom"
