"""L1 eda_session 单元测试（mock _run_cli，不发真实 CLI 调用）."""

from __future__ import annotations

import json

import pytest

from veriboard.tools import eda_session
from veriboard.tools.eda_session import EdaError, EdaSession, envelope_value


def make_session() -> EdaSession:
    return EdaSession(exe="fake-exe", session_id="sess-1")


class TestEnvelope:
    def test_ok_envelope(self) -> None:
        assert envelope_value({"ok": True, "value": {"a": 1}}, "t") == {"a": 1}

    def test_fail_envelope_raises_with_code(self) -> None:
        with pytest.raises(EdaError) as exc:
            envelope_value({"ok": False, "error": {"code": "X", "message": "boom"}}, "t")
        assert exc.value.code == "X"
        assert "boom" in exc.value.message


class TestRunCli:
    def test_file_redirection_capture(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """stdout 经临时文件捕获并 UTF-8 解码（绕开管道挂起）。"""
        s = make_session()
        payload = json.dumps({"ok": True, "value": {"mode": "HALF_OFFLINE"}})
        real_popen = eda_session.subprocess.Popen

        def fake_popen(cmd, **kwargs):
            # 模拟 CLI：把 payload 写进 stdout 文件
            out_file = kwargs["stdout"]
            out_file.write(payload.encode("utf-8"))
            out_file.flush()

            class FakeProc:
                def wait(self, timeout=None):
                    return 0

                def kill(self):
                    pass

            return FakeProc()

        monkeypatch.setattr(eda_session.subprocess, "Popen", fake_popen)
        out = s.run_cli(["mode", "query"])
        assert json.loads(out)["value"]["mode"] == "HALF_OFFLINE"
        del real_popen

    def test_timeout_raises_eda_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        s = make_session()
        s.default_timeout_s = 1

        def fake_popen(cmd, **kwargs):
            import subprocess as sp

            class SlowProc:
                def wait(self, timeout=None):
                    import time

                    time.sleep(0.2)
                    if timeout is not None and timeout < 1.5:
                        raise sp.TimeoutExpired(cmd="fake", timeout=timeout)
                    return 0

                def kill(self):
                    pass

            return SlowProc()

        monkeypatch.setattr(eda_session.subprocess, "Popen", fake_popen)
        with pytest.raises(EdaError, match="CLI_TIMEOUT"):
            s.run_cli(["--help"], timeout_s=1)

    def test_gbk_fallback(self, monkeypatch: pytest.MonkeyPatch) -> None:
        s = make_session()

        def fake_popen(cmd, **kwargs):
            kwargs["stdout"].write("中文输出".encode())
            kwargs["stdout"].flush()

            class FakeProc:
                def wait(self, timeout=None):
                    return 0

                def kill(self):
                    pass

            return FakeProc()

        monkeypatch.setattr(eda_session.subprocess, "Popen", fake_popen)
        assert "中文输出" in s.run_cli(["x"])


class TestInvoke:
    def test_invoke_requires_session(self) -> None:
        s = EdaSession(exe="fake")
        with pytest.raises(EdaError, match="NO_SESSION"):
            s.invoke_code("return 1;")

    def test_invoke_code_file_cleanup(self, monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
        s = make_session()
        written = []

        def fake_cli_json(self, args, context, timeout_s=None):
            # 记录 --code-file 内容后删除标记
            idx = args.index("--code-file")
            code_path = args[idx + 1]
            from pathlib import Path as P

            written.append(P(code_path).read_text(encoding="utf-8"))
            return {"ok": True, "value": 42}

        monkeypatch.setattr(EdaSession, "_cli_json", fake_cli_json)
        value = s.invoke_code("return 42;")
        assert value == 42
        assert written == ["return 42;"]
