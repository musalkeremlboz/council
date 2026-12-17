import subprocess
from unittest.mock import patch

import pytest

from council import local
from council.panel import reader
from council.store import Store


@pytest.mark.parametrize("flag", [0, 0x08000000])
def test_background_commands(tmp_path, monkeypatch, flag):
    store = Store(tmp_path)
    if flag:
        monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", flag, raising=False)
    else:
        monkeypatch.delattr(subprocess, "CREATE_NO_WINDOW", raising=False)
    with patch("subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, "backup\n", "")
        store._git("status")
        store.backup()
        reader.history(store)
        reader.first_change(store)
        reader.vault_head(store)
        local.Setup(tmp_path).run(["pip", "--version"])
        calls = run.call_args_list
        assert len(calls) >= 7
        assert all(call.kwargs["creationflags"] == flag for call in calls)
        assert any("push" in call.args[0] for call in calls)
        assert any("rev-parse" in call.args[0] for call in calls)


@pytest.mark.skipif(not hasattr(subprocess, "CREATE_NO_WINDOW"), reason="requires Windows console APIs")
def test_windows_child_has_no_visible_console():
    import sys
    from council._process import run_hidden

    probe = """
import ctypes
from ctypes import wintypes
kernel = ctypes.WinDLL("kernel32")
kernel.GetConsoleWindow.restype = wintypes.HWND
visible = ctypes.WinDLL("user32").IsWindowVisible
visible.argtypes = (wintypes.HWND,)
print(int(bool(visible(kernel.GetConsoleWindow()))))
"""
    child = run_hidden([sys.executable, "-c", probe], capture_output=True, text=True, timeout=20, check=True)
    assert child.stdout.strip() == "0"
