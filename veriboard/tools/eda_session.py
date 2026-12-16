"""L1 会话与环境层：嘉立创EDA CLI 的统一封装.

设计要点（来自热身练习的教训）：
- CLI stdout 一律经临时文件重定向捕获（管道直连在某些宿主下会挂起）；
- 输出按 UTF-8 解码（GBK 回退），CLI 返回统一 JSON envelope；
- envelope 顶层 ok 判定成功/失败；invoke 的 ok 只代表代码执行了，
  业务结果必须检查 envelope.value（Source 方法还有内层 ok）。
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# tools/eda_session.py -> tools -> veriboard -> repo root
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DETECTOR_PS1 = REPO_ROOT / "tools" / "detect-easyeda-cli.ps1"


class EdaError(RuntimeError):
    """EDA CLI 调用失败（含超时/非 JSON/envelope ok:false）."""

    def __init__(self, code: str, message: str, detail: Any = None) -> None:
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message
        self.detail = detail


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("gbk", errors="replace")


def _parse_envelope(text: str, context: str) -> dict[str, Any]:
    text = text.strip()
    if not text:
        raise EdaError("CLI_EMPTY_OUTPUT", f"{context}: CLI 无输出（可能被沙箱/管道截断）")
    try:
        envelope = json.loads(text)
    except json.JSONDecodeError as exc:
        raise EdaError(
            "CLI_NOT_JSON", f"{context}: 输出不是合法 JSON（前 200 字符: {text[:200]!r}）"
        ) from exc
    if not isinstance(envelope, dict) or "ok" not in envelope:
        raise EdaError("CLI_BAD_ENVELOPE", f"{context}: envelope 缺少 ok 字段")
    return envelope


def envelope_value(envelope: dict[str, Any], context: str) -> Any:
    """校验顶层 ok 并返回 value；ok:false 时抛 EdaError（带 error.code/message）。"""
    if envelope.get("ok") is not True:
        err = envelope.get("error") or {}
        raise EdaError(
            str(err.get("code", "CLI_ERROR")),
            f"{context}: {err.get('message', '未知错误')}",
            detail=err,
        )
    return envelope.get("value")


@dataclass
class EdaSession:
    """一个已解析的 EDA CLI 可执行文件 + 可选会话."""

    exe: str
    session_id: str | None = None
    workdir: Path | None = None
    default_timeout_s: int = 120
    _probes: list[str] = field(default_factory=list)

    # ---- 底层执行 ----------------------------------------------------------
    def run_cli(
        self, args: list[str], timeout_s: int | None = None, settle_s: float = 45.0
    ) -> str:
        """执行 CLI 子命令，经临时文件重定向捕获 stdout（绕开管道挂起问题）。

        lceda-pro.exe 是启动器：父进程可能先于真实 CLI 子进程退出，
        因此父进程退出后还需轮询等待输出文件落定（settle_s 上限）。
        """
        timeout = timeout_s or self.default_timeout_s
        with tempfile.TemporaryDirectory(prefix="veriboard-cli-") as td:
            out_path = Path(td) / "out.txt"
            err_path = Path(td) / "err.txt"
            with open(out_path, "wb") as fo, open(err_path, "wb") as fe:
                proc = subprocess.Popen(  # noqa: S603 - 受控参数
                    [self.exe, *args],
                    stdout=fo,
                    stderr=fe,
                    # 不重定向 stdin（DEVNULL 会改变 launcher 行为导致无输出）
                    cwd=str(self.workdir) if self.workdir else None,
                )
                try:
                    proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired as exc:
                    proc.kill()
                    raise EdaError(
                        "CLI_TIMEOUT", f"{args[0] if args else ''}: 超时 {timeout}s"
                    ) from exc
            # 等待输出落定：launcher 父进程秒退，真实 CLI 子进程可能 15~30s 后
            # 才把 JSON 写入继承的 stdout 句柄 —— 轮询直到内容可解析为 JSON
            # （快速路径）、内容稳定（纯文本输出如 --search）或超时。
            deadline = time.monotonic() + settle_s
            last_data = b""
            while time.monotonic() < deadline:
                data = out_path.read_bytes()
                if data.strip():
                    try:
                        json.loads(_decode(data).strip())
                        break  # JSON 已就绪（快速路径）
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        pass
                if data.strip() and data == last_data:
                    break  # 稳定的非 JSON 输出（纯文本命令）
                last_data = data
                time.sleep(0.3)
            out = _decode(out_path.read_bytes())
            err = _decode(err_path.read_bytes())
        if err.strip() and not out.strip():
            raise EdaError("CLI_STDERR", f"{args[0]}: stderr 输出: {err.strip()[:300]}")
        return out

    def _cli_json(self, args: list[str], context: str, timeout_s: int | None = None) -> dict[str, Any]:
        return _parse_envelope(self.run_cli(args, timeout_s), context)

    # ---- 环境与桥接 --------------------------------------------------------
    def doctor(self) -> dict[str, Any]:
        value = envelope_value(self._cli_json(["doctor"], "doctor"), "doctor")
        return value or {}

    def mode_query(self) -> str:
        value = envelope_value(self._cli_json(["mode", "query"], "mode query"), "mode query") or {}
        return str(value.get("mode", ""))

    # ---- 会话 --------------------------------------------------------------
    def open_project(self, project_path: str, timeout_s: int = 120) -> str:
        value = envelope_value(self._cli_json(["open", "--path", project_path], "open", timeout_s), "open")
        self.session_id = str((value or {}).get("sessionId", ""))
        if not self.session_id:
            raise EdaError("OPEN_NO_SESSION", "open 成功但未返回 sessionId", detail=value)
        return self.session_id

    def session_list(self) -> list[dict[str, Any]]:
        value = envelope_value(self._cli_json(["session", "list"], "session list"), "session list")
        return list(value or [])

    def close_session(self, session_id: str | None = None, destroy: bool = True) -> None:
        sid = session_id or self.session_id
        if not sid:
            return
        args = ["session", "close", "--session", sid]
        if destroy:
            args.append("--destroy")
        self.run_cli(args)

    # ---- invoke ------------------------------------------------------------
    def invoke_code(self, code: str, timeout_s: int | None = None) -> Any:
        """执行 JS 片段（async 函数体），返回 envelope.value。"""
        timeout = timeout_s or self.default_timeout_s
        if not self.session_id:
            raise EdaError("NO_SESSION", "invoke 前必须先 open_project 或绑定 session_id")
        with tempfile.NamedTemporaryFile(
            "w", suffix=".js", encoding="utf-8", delete=False, prefix="vb-"
        ) as f:
            f.write(code)
            code_path = f.name
        try:
            envelope = self._cli_json(
                [
                    "invoke",
                    "--session",
                    self.session_id,
                    "--code-file",
                    Path(code_path).as_posix(),
                    "--timeout",
                    str(timeout * 1000),
                ],
                "invoke",
                timeout_s=timeout + 60,
            )
        finally:
            Path(code_path).unlink(missing_ok=True)
        # invoke 的 ok 只代表代码执行了；业务失败应由代码内部 return {ok:false,...} 表达，
        # 这里只拆包，不做内层判定（调用方按需检查）。
        return envelope.get("value")

    def invoke_file(self, code_file: str | Path, timeout_s: int | None = None) -> Any:
        timeout = timeout_s or self.default_timeout_s
        if not self.session_id:
            raise EdaError("NO_SESSION", "invoke 前必须先 open_project 或绑定 session_id")
        envelope = self._cli_json(
            [
                "invoke",
                "--session",
                self.session_id,
                "--code-file",
                Path(code_file).as_posix(),
                "--timeout",
                str(timeout * 1000),
            ],
            "invoke",
            timeout_s=timeout + 60,
        )
        return envelope.get("value")


# ---- 环境检测 --------------------------------------------------------------
KNOWN_EXE_CANDIDATES = [
    r"D:\Program Files\lceda-pro\lceda-pro.exe",
    r"C:\Program Files\lceda-pro\lceda-pro.exe",
    r"C:\Program Files (x86)\lceda-pro\lceda-pro.exe",
    r"D:\Program Files\easyeda-pro\easyeda-pro.exe",
    r"C:\Program Files\easyeda-pro\easyeda-pro.exe",
]


def resolve_exe(explicit: str | None = None) -> str:
    """解析 EDA CLI 可执行文件：显式参数 > 环境变量 > 官方检测器 > 已知路径."""
    if explicit:
        return explicit
    env = os.environ.get("VERIBOARD_EDA_EXE")
    if env:
        return env
    if DETECTOR_PS1.exists():
        try:
            proc = subprocess.run(  # noqa: S603
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(DETECTOR_PS1),
                ],
                capture_output=True,
                timeout=120,
                check=False,
            )
            envelope = _parse_envelope(_decode(proc.stdout), "detector")
            if envelope.get("ok") and envelope.get("executable"):
                return str(envelope["executable"])
        except (EdaError, subprocess.TimeoutExpired, OSError):
            pass
    for cand in KNOWN_EXE_CANDIDATES:
        if Path(cand).exists():
            return cand
    raise EdaError(
        "EDA_NOT_FOUND",
        "未找到嘉立创EDA专业版 CLI；请安装 v4.1.70+ 或设置 VERIBOARD_EDA_EXE",
    )


def make_session(exe: str | None = None, session_id: str | None = None) -> EdaSession:
    return EdaSession(exe=resolve_exe(explicit=exe), session_id=session_id)
