"""Real subprocess regressions for asynchronous shell execution."""

import asyncio
import json
import os
from pathlib import Path
import shlex
import signal
import sys

import pytest

from dulus_tools.shell_mode import ShellMode


def _running(pid: int) -> bool:
    try:
        status = Path(f"/proc/{pid}/stat").read_text()
        return status.rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def _stop_remaining(pids: list[int]) -> None:
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


@pytest.mark.asyncio
async def test_shell_execution_does_not_block_other_async_tasks():
    command = f'{shlex.quote(sys.executable)} -c "import time; time.sleep(0.3)"'
    task = asyncio.create_task(ShellMode().execute(command))
    try:
        await asyncio.sleep(0.03)
        assert not task.done(), "execute() blocked the event loop until the command exited"
    finally:
        await task


@pytest.mark.skipif(sys.platform != "linux", reason="checks real Linux process state")
@pytest.mark.asyncio
async def test_timeout_stops_shell_descendants(tmp_path):
    pids_file = tmp_path / "pids.json"
    script = tmp_path / "spawn.py"
    script.write_text(
        "import json, os, subprocess, sys, time\n"
        "from pathlib import Path\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'])\n"
        f"Path({str(pids_file)!r}).write_text(json.dumps([os.getpid(), child.pid]))\n"
        "print('ready', flush=True)\n"
        "time.sleep(20)\n"
    )
    command = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))}; :"
    pids = []
    try:
        result = await asyncio.wait_for(ShellMode().execute(command, timeout=0.3), 3)
        pids = json.loads(pids_file.read_text())
        assert result["exit_code"] == -1
        assert "timed out" in result["message"]
        await asyncio.sleep(0.03)
        assert not any(_running(pid) for pid in pids)
        assert "ready" in result["output"]
    finally:
        if pids_file.exists():
            _stop_remaining(json.loads(pids_file.read_text()))


@pytest.mark.skipif(sys.platform != "linux", reason="checks real Linux process state")
@pytest.mark.asyncio
async def test_cancellation_stops_command(tmp_path):
    pid_file = tmp_path / "pid"
    code = (
        "import os,time; from pathlib import Path; "
        f"Path({str(pid_file)!r}).write_text(str(os.getpid())); time.sleep(0.5)"
    )
    task = asyncio.create_task(
        ShellMode().execute(f"{shlex.quote(sys.executable)} -c {shlex.quote(code)}; :")
    )
    try:
        for _ in range(100):
            if pid_file.exists():
                break
            await asyncio.sleep(0.01)
        assert pid_file.exists()
        assert not task.done(), "command must remain cancellable while it runs"
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, 1)
        await asyncio.sleep(0.03)
        assert not _running(int(pid_file.read_text()))
    finally:
        if not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        if pid_file.exists():
            _stop_remaining([int(pid_file.read_text())])
