"""`council install`, `uninstall`, `status` and `update`: COUNCIL on the user's own computer.

Install does everything a new user needs in one go: an access token, a background service that starts
at login, Claude Code hooks and MCP tools, the import of any memory the user already has, and a daily
job that keeps COUNCIL on the latest published release. Nothing here needs administrator rights.

Supported: macOS (launchd), Linux (systemd user services) and Windows (a login entry in the registry
plus a scheduled task for updates).
"""

from __future__ import annotations

import json
import os
import platform
import plistlib
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from ._process import run_hidden
from . import REPO, __version__
from . import hook
from .hook import mode_of

SERVICE = "ai.council.memory"
UPDATER = "ai.council.update"
WIN_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
WIN_RUN_NAME = "COUNCIL Memory"
WIN_TASK = "COUNCIL Update"
WIN_ENV_KEY = "Environment"  # the user's own variables, under HKEY_CURRENT_USER
HOOKS = {"SessionStart": 10, "UserPromptSubmit": 8, "Stop": 5}
TOOL_HOOKS: dict[str, tuple[str, int]] = {  # event -> (matcher, timeout)
    "PreToolUse": ("Agent|Task|mcp__ccd_session__start_session", 5),
    "PostToolUse": ("^mcp__.*__council_(skill|rule|unlearn)$", 5),  # whatever name the memory's server has here
}
HOOK_MARK = ".council/hook.py"
HOOK_FILES = ("hook.py", "transfer.py", "codex_link.py")  # what sits in ~/.council: the hook and its two standalone parts


def is_board(h: dict) -> bool:
    """Whether a hook entry is a leftover of the removed board add-on (our hook.py called with ``board``): it is
    taken out whenever our hooks are written, and never counts as ours."""
    words = str(h.get("command", "")).split()
    return HOOK_MARK in str(h.get("command", "")) and bool(words) and words[-1] == "board"


def is_ours(h: dict) -> bool:
    """Whether a hook entry is our memory or sub-agent hook: ours, but not the board's."""
    return HOOK_MARK in str(h.get("command", "")) and not is_board(h)


class Setup:
    """Where things live for one user, and how to reach the operating system. Tests replace ``run``."""

    def __init__(self, data: Path, port: int | None = None, home: Path | None = None, system: str | None = None,
                 run=None, say=print, spawn=None):
        self.home = home or Path.home()
        self.data = Path(data).expanduser().resolve()
        self.config = self.home / ".config" / "council" / "config.json"
        if port is None:  # the port chosen at install time, remembered in the client config
            m = re.fullmatch(r"http://127\.0\.0\.1:(\d+)", str((self._read_json(self.config) or {}).get("url", "")))
            port = int(m.group(1)) if m else 8765
        self.port = port
        self.system = system or platform.system()
        self.say = say
        self.run = run or (lambda cmd: run_hidden(cmd, capture_output=True, text=True))
        self.url = f"http://127.0.0.1:{port}"
        self.hook = self.home / ".council" / "hook.py"
        self.settings = self.home / ".claude" / "settings.json"
        self.claude_json = self.home / ".claude.json"
        self.python = [sys.executable, "-m", "council.cli", "--data", str(self.data)]
        self.spawn = spawn or _spawn_detached

    # ---------- small helpers ----------
    def _write_json(self, path: Path, value, mode: int | None = None) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".council-tmp")
        tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if mode is not None:
            os.chmod(tmp, mode)
        os.replace(tmp, path)

    def _read_json(self, path: Path):
        """The file's JSON, {} when it does not exist, None when it exists but cannot be parsed."""
        if not path.exists():
            return {}
        try:
            value = json.loads(path.read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError):
            return None
        return value if isinstance(value, dict) else None

    def _backup_once(self, path: Path) -> None:
        backup = path.with_name(path.name + ".before-council")
        if path.exists() and not backup.exists():
            shutil.copy2(path, backup)

    def token(self) -> str:
        f = self.data / "token"
        if not f.exists():
            self.data.mkdir(parents=True, exist_ok=True)
            f.write_text(secrets.token_urlsafe(32) + "\n")
            os.chmod(f, 0o600)
        return f.read_text().strip()

    def healthy(self, wait: float = 0, expected: str | None = None) -> str | None:
        """The running service's version, or None."""
        deadline = time.time() + wait
        while True:
            try:
                with urllib.request.urlopen(self.url + "/health", timeout=2) as r:
                    version = json.loads(r.read().decode()).get("version")
                    if expected is None or version == expected:
                        return version
            except (OSError, ValueError, urllib.error.URLError):
                pass
            if time.time() >= deadline:
                return None
            time.sleep(0.4)

    # ---------- background service ----------
    def _agents(self) -> Path:
        return self.home / "Library" / "LaunchAgents"

    def _units(self) -> Path:
        return self.home / ".config" / "systemd" / "user"

    def _domain(self) -> str:
        """The user's launchd domain: the desktop session, or the plain user domain over SSH."""
        if not hasattr(self, "_launchd_domain"):
            uid = getattr(os, "getuid", lambda: 0)()
            gui = f"gui/{uid}"
            self._launchd_domain = gui if self.run(["launchctl", "print", gui]).returncode == 0 else f"user/{uid}"
        return self._launchd_domain

    def install_service(self, auto_update: bool) -> None:
        log = str(self.data / "service.log")
        if self.system == "Darwin":
            self._agents().mkdir(parents=True, exist_ok=True)
            jobs = {SERVICE: {
                "Label": SERVICE, "ProgramArguments": self.python + ["serve", "--port", str(self.port)],
                "RunAtLoad": True, "KeepAlive": True, "StandardOutPath": log, "StandardErrorPath": log,
                "ProcessType": "Background",
            }}
            if auto_update:
                jobs[UPDATER] = {
                    "Label": UPDATER, "ProgramArguments": self.python + ["update"],
                    "StartCalendarInterval": {"Hour": 4, "Minute": secrets.randbelow(60)},
                    "StandardOutPath": str(self.data / "update.log"), "StandardErrorPath": str(self.data / "update.log"),
                    "ProcessType": "Background",
                }
            else:
                self._remove_job(UPDATER)
            for label, job in jobs.items():
                plist = self._agents() / f"{label}.plist"
                self._bootout(label)
                plist.write_bytes(plistlib.dumps(job))
                for attempt in range(5):  # launchd can still be letting go of the old job
                    r = self.run(["launchctl", "bootstrap", self._domain(), str(plist)])
                    if r.returncode == 0:
                        break
                    time.sleep(1)
                else:
                    raise SetupError(f"launchd refused {label}: {(r.stderr or r.stdout).strip()}")
        elif self.system == "Linux":
            self._units().mkdir(parents=True, exist_ok=True)
            cmd = " ".join(_quote(a) for a in self.python)
            (self._units() / "council.service").write_text(
                "[Unit]\nDescription=COUNCIL memory\n\n[Service]\n"
                f"ExecStart={cmd} serve --port {self.port}\nRestart=on-failure\nRestartSec=3\n\n"
                "[Install]\nWantedBy=default.target\n")
            (self._units() / "council-update.service").write_text(
                f"[Unit]\nDescription=COUNCIL update check\n\n[Service]\nType=oneshot\nExecStart={cmd} update\n")
            (self._units() / "council-update.timer").write_text(
                "[Unit]\nDescription=Daily COUNCIL update check\n\n[Timer]\nOnCalendar=daily\n"
                "RandomizedDelaySec=1h\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n")
            r = self.run(["systemctl", "--user", "daemon-reload"])
            if r.returncode != 0:
                raise SetupError("systemd user services are not available here: " + (r.stderr or "").strip())
            self.run(["systemctl", "--user", "enable", "--now", "council.service"])
            self.run(["systemctl", "--user", "restart", "council.service"])
            verb = ["enable", "--now"] if auto_update else ["disable", "--now"]
            self.run(["systemctl", "--user", *verb, "council-update.timer"])
        elif self.system == "Windows":
            self._win_run_value(self._win_command("serve", "--port", str(self.port)))
            self._win_stop()
            self.spawn(self._win_argv("serve", "--port", str(self.port)))
            if auto_update:
                r = self.run(["schtasks", "/Create", "/TN", WIN_TASK, "/SC", "DAILY", "/ST", f"12:{secrets.randbelow(60):02d}",
                              "/TR", self._win_command("update"), "/F"])
                if r.returncode != 0:
                    self.say("    the daily update check could not be scheduled: " + (r.stderr or r.stdout or "").strip()[:200])
            else:
                self.run(["schtasks", "/Delete", "/TN", WIN_TASK, "/F"])
        else:
            raise SetupError(f"{self.system} is not supported yet (macOS, Linux and Windows are).")

    # Windows: no service manager without administrator rights, so the service is a hidden process
    # started at login from the user's Run key and found again through its pid file.
    def _win_argv(self, *args: str) -> list[str]:
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        return [str(pythonw if pythonw.exists() else sys.executable), *self.python[1:], *args]

    def _win_command(self, *args: str) -> str:
        return subprocess.list2cmdline(self._win_argv(*args))

    def _win_run_value(self, command: str | None) -> bool:
        """Set (or with None, delete) the login entry; with "" only look. Returns whether an entry exists afterwards."""
        import winreg

        if command == "":  # only looking: read access is enough, and a sandbox (Codex) may allow no more
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WIN_RUN_KEY, 0, winreg.KEY_QUERY_VALUE) as key:
                    winreg.QueryValueEx(key, WIN_RUN_NAME)
                return True
            except FileNotFoundError:  # no Run key, or no entry in it
                return False
        access = winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, WIN_RUN_KEY, 0, access) as key:  # a new account may lack the key
            if command is None:
                try:
                    winreg.DeleteValue(key, WIN_RUN_NAME)
                except OSError:
                    pass
                return False
            if command:
                winreg.SetValueEx(key, WIN_RUN_NAME, 0, winreg.REG_SZ, command)
            try:
                winreg.QueryValueEx(key, WIN_RUN_NAME)
                return True
            except OSError:
                return False

    # Windows: the `council` command. The venv's Scripts folder is not put on PATH (its python.exe and
    # pip.exe would shadow the user's own); a folder holding only a council.cmd launcher is.
    def _win_bin(self) -> Path:
        return self.data / "bin"

    def _win_user_path(self, value: str | None = None) -> str:
        """The user's own PATH from the registry; given a value, write it first. Raises OSError when refused."""
        import winreg

        access = winreg.KEY_QUERY_VALUE | (winreg.KEY_SET_VALUE if value is not None else 0)
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, WIN_ENV_KEY, 0, access) as key:
            try:
                old, kind = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                old, kind = "", winreg.REG_EXPAND_SZ
            if value is None:
                return old
            winreg.SetValueEx(key, "Path", 0, kind, value)
        _broadcast_environment()
        return value

    def link_command(self) -> str:
        """Make `council` work in every new terminal. Returns a line for the user."""
        exe = Path(sys.executable).with_name("council.exe" if self.system == "Windows" else "council")
        if self.system != "Windows":
            return f"run it as {exe}"
        folder = self._win_bin()
        folder.mkdir(parents=True, exist_ok=True)
        # cmd.exe reads a .cmd file in the console's code page, not UTF-8: a name like "Müşerref" must survive
        line = f'@"{exe}" --data "{self.data}" %*\r\n'
        (folder / "council.cmd").write_bytes(line.encode("oem" if sys.platform == "win32" else "utf-8", "replace"))
        try:
            old = self._win_user_path()
            new = path_with(old, str(folder), add=True)
            if new != old:
                self._win_user_path(new)
        except (OSError, ImportError):  # refused, or no registry at all
            return f"could not be put on PATH here; run it as {folder / 'council.cmd'}"
        return "type `council` in a new terminal"

    def unlink_command(self) -> None:
        if self.system != "Windows":
            return
        folder = self._win_bin()
        try:
            old = self._win_user_path()
            new = path_with(old, str(folder), add=False)
            if new != old:
                self._win_user_path(new)
        except (OSError, ImportError):
            pass
        shutil.rmtree(folder, ignore_errors=True)

    def _win_stop(self) -> None:
        try:
            pid = int((self.data / "service.pid").read_text().strip())
        except (OSError, ValueError):
            return
        self.run(["taskkill", "/PID", str(pid), "/F"])
        for _ in range(20):  # the port is free once the old process is gone
            if not self.healthy():
                break
            time.sleep(0.3)

    def service_report(self) -> list[str]:
        """What the service manager says about the job, for the installer's failure message."""
        if self.system != "Darwin":
            return []
        out = self.run(["launchctl", "print", f"{self._domain()}/{SERVICE}"])
        text = (out.stdout or out.stderr or "").strip()
        keep = ("state", "pid", "last exit", "runs", "program", "spawn", "domain", "error")
        lines = [ln.strip() for ln in text.splitlines() if ln.strip().lower().startswith(keep)] or text.splitlines()[:5]
        return [f"launchd {self._domain()}: " + ("job loaded" if out.returncode == 0 else "job not loaded")] + lines[:12]

    def _bootout(self, label: str) -> None:
        """Unload a launchd job and wait until it is really gone; unloading returns before it is."""
        target = f"{self._domain()}/{label}"
        if self.run(["launchctl", "print", target]).returncode != 0:
            return
        self.run(["launchctl", "bootout", target])
        for _ in range(40):
            if self.run(["launchctl", "print", target]).returncode != 0:
                return
            time.sleep(0.25)

    def _remove_job(self, label: str) -> None:
        self._bootout(label)
        (self._agents() / f"{label}.plist").unlink(missing_ok=True)

    def remove_service(self) -> None:
        if self.system == "Darwin":
            self._remove_job(SERVICE)
            self._remove_job(UPDATER)
        elif self.system == "Linux":
            self.run(["systemctl", "--user", "disable", "--now", "council.service", "council-update.timer"])
            for name in ("council.service", "council-update.service", "council-update.timer"):
                (self._units() / name).unlink(missing_ok=True)
            self.run(["systemctl", "--user", "daemon-reload"])
        elif self.system == "Windows":
            self._win_run_value(None)
            self._win_stop()
            self.run(["schtasks", "/Delete", "/TN", WIN_TASK, "/F"])

    def restart_service(self) -> bool:
        if self.system == "Darwin":
            return self.run(["launchctl", "kickstart", "-k", f"{self._domain()}/{SERVICE}"]).returncode == 0
        if self.system == "Windows":
            self._win_stop()
            self.spawn(self._win_argv("serve", "--port", str(self.port)))
            return True
        return self.run(["systemctl", "--user", "restart", "council.service"]).returncode == 0

    def service_installed(self) -> bool | None:
        """None: it cannot be told here (Windows, a registry this process may not read)."""
        if self.system == "Darwin":
            return (self._agents() / f"{SERVICE}.plist").exists()
        if self.system == "Windows":
            try:
                return self._win_run_value("")
            except PermissionError:
                return None
        return (self._units() / "council.service").exists()

    def updater_installed(self) -> bool:
        if self.system == "Darwin":
            return (self._agents() / f"{UPDATER}.plist").exists()
        if self.system == "Windows":
            return self.run(["schtasks", "/Query", "/TN", WIN_TASK]).returncode == 0
        return self.run(["systemctl", "--user", "is-enabled", "council-update.timer"]).returncode == 0

    # ---------- Claude Code ----------
    def other_connection(self) -> str | None:
        """The address of a different COUNCIL memory this computer is already connected to."""
        cfg = self._read_json(self.config) or {}
        url = str(cfg.get("url", "")).rstrip("/")
        return url if url and url != self.url else None

    def has_claude_code(self) -> bool:
        return (self.home / ".claude").is_dir() or self.claude_json.exists()

    def copy_hook(self) -> None:
        """The hook, and next to it the two standalone files it loads (session records, Codex)."""
        self.hook.parent.mkdir(parents=True, exist_ok=True)
        for name in HOOK_FILES:
            shutil.copyfile(Path(__file__).with_name(name), self.hook.with_name(name))

    def connect(self) -> list[str]:
        """Point this computer's Claude Code at the local memory. Returns what could not be done."""
        problems = []
        old = {k: v for k, v in (self._read_json(self.config) or {}).items() if k != "board"}  # "board": a leftover
        self._write_json(self.config, {**old, "url": self.url, "token": self.token()}, mode=0o600)
        self.copy_hook()
        if not self.has_claude_code():
            return ["Claude Code was not found on this computer. Run `council install` again after installing it."]

        if problem := self.add_hooks(self.settings):
            problems.append(problem)

        cj = self._read_json(self.claude_json)
        if cj is None:
            problems.append(f"{self.claude_json} is not valid JSON, so the MCP tools were not added.")
        else:
            cj.setdefault("mcpServers", {})["council"] = {
                "type": "http", "url": self.url + "/mcp", "headers": {"Authorization": f"Bearer {self.token()}"},
            }
            self._backup_once(self.claude_json)
            self._write_json(self.claude_json, cj, mode=0o600)
        return problems

    def add_hooks(self, path: Path) -> str | None:
        """Add or refresh our hooks in the settings file at ``path``; whatever else it holds is kept. Returns
        why nothing was written, or None."""
        settings = self._read_json(path)
        if settings is None:
            return f"{path} is not valid JSON, so the hooks were not added."
        command = self._hook_command()
        hooks = settings.setdefault("hooks", {})
        for event, timeout in HOOKS.items():
            entries = hooks.setdefault(event, [])
            ours = [h for e in entries for h in e.get("hooks", []) if is_ours(h)]
            if ours:
                for h in ours:
                    h["command"] = command
            else:
                entries.append({"hooks": [{"type": "command", "command": command, "timeout": timeout}]})
        self._register_tool_hooks(hooks, command)
        self.drop_board_hooks(hooks)  # entries the removed board add-on left
        self._backup_once(path)
        self._write_json(path, settings)
        return None

    def remove_hooks(self, path: Path) -> bool:
        """Take our hooks out of the settings file at ``path``. Returns whether the file was written."""
        settings = self._read_json(path)
        if not settings or not isinstance(settings.get("hooks"), dict):
            return False
        for event in list(settings["hooks"]):
            kept = []
            for entry in settings["hooks"][event]:
                entry["hooks"] = [h for h in entry.get("hooks", []) if HOOK_MARK not in str(h.get("command", ""))]
                if entry["hooks"]:
                    kept.append(entry)
            if kept:
                settings["hooks"][event] = kept
            else:
                del settings["hooks"][event]
        self._write_json(path, settings)
        return True

    def _hook_command(self) -> str:
        # forward slashes work in every shell Claude Code may use, on Windows too
        return f"{_quote(Path(sys.executable).as_posix())} {_quote(self.hook.as_posix())}"

    def _register_tool_hooks(self, hooks: dict, command: str) -> None:
        """Add or refresh, in place, our entry for each tool event. The user's own hooks and their matchers are left
        as they are: ours is taken out of an entry it shares with them and gets an entry of its own."""
        for event, (matcher, timeout) in TOOL_HOOKS.items():
            entries = hooks.setdefault(event, [])
            own = False
            for e in entries:
                hs = e.get("hooks", [])
                kept = [h for h in hs if not is_ours(h)]
                if len(kept) == len(hs):
                    continue
                if kept:  # shared with the user's hooks
                    e["hooks"] = kept
                    continue
                own = True
                e["matcher"] = matcher
                for h in hs:
                    h["command"] = command
            if not own:
                entries.append({"matcher": matcher, "hooks": [{"type": "command", "command": command, "timeout": timeout}]})

    @staticmethod
    def drop_board_hooks(hooks: dict) -> None:
        """In place: take every leftover board hook entry out (the add-on is gone), drop the entries and events that
        are empty because of it. Ours and the user's other hooks are left as they are."""
        for event in list(hooks):
            entries = hooks[event]
            if not isinstance(entries, list):
                continue
            touched, kept = False, []
            for entry in entries:
                hs = entry.get("hooks", []) if isinstance(entry, dict) else []
                if any(is_board(h) for h in hs):
                    touched = True
                    entry["hooks"] = [h for h in hs if not is_board(h)]
                    if not entry["hooks"]:
                        continue
                kept.append(entry)
            if not touched:
                continue
            if kept:
                hooks[event] = kept
            else:
                del hooks[event]

    def disconnect(self) -> None:
        self.remove_hooks(self.settings)
        cj = self._read_json(self.claude_json)
        if cj and cj.get("mcpServers", {}).get("council", {}).get("url", "").startswith(self.url):
            del cj["mcpServers"]["council"]
            self._write_json(self.claude_json, cj, mode=0o600)
        if not self.other_connection():
            self.config.unlink(missing_ok=True)
            for name in HOOK_FILES:
                self.hook.with_name(name).unlink(missing_ok=True)

    def _registered(self, events, path: Path | None = None) -> bool:
        """Whether our hook is in the settings (the user's, or the file at ``path``) for every one of these events."""
        settings = self._read_json(path or self.settings) or {}
        return all(any(is_ours(h) for e in settings.get("hooks", {}).get(event, [])
                       for h in e.get("hooks", [])) for event in events)

    def hooks_installed(self) -> bool:
        return self._registered(HOOKS)

    def tool_hooks_installed(self) -> bool:
        return self._registered(TOOL_HOOKS)

    def ensure_tool_hooks(self) -> bool:
        """Add the tool hook to an installation made before it existed. Returns whether the settings were written."""
        settings = self._read_json(self.settings)
        if settings is None or not self.hooks_installed() or self.tool_hooks_installed():
            return False
        self._register_tool_hooks(settings.setdefault("hooks", {}), self._hook_command())
        self._backup_once(self.settings)
        backup = self.settings.with_name(self.settings.name + ".before-council-delegation")
        if not backup.exists():  # the service edits on its own, so its edit gets a copy of its own
            shutil.copy2(self.settings, backup)
        self._write_json(self.settings, settings)
        return True


class SetupError(Exception):
    """Something the user has to know about; the message is shown as is."""


def path_with(path: str, folder: str, add: bool) -> str:
    """A Windows PATH value with ``folder`` added at the end (once) or taken out; other entries keep their order."""
    same = lambda entry: entry.strip().rstrip("\\/").lower() == folder.rstrip("\\/").lower()  # noqa: E731
    entries = path.split(";")
    if add == any(same(e) for e in entries):
        return path  # already as asked: leave the value exactly as it was
    kept = [e for e in entries if e and not same(e)]
    return ";".join(kept + [folder] if add else kept)


def _broadcast_environment() -> None:
    """Tell Windows the user's variables changed, so terminals opened from now on see the new PATH."""
    try:
        import ctypes

        HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG = 0xFFFF, 0x001A, 0x0002
        ctypes.windll.user32.SendMessageTimeoutW(HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment",
                                                 SMTO_ABORTIFHUNG, 2000, None)
    except Exception:  # not Windows, or no desktop session: the next sign-in picks the PATH up anyway
        pass


def _spawn_detached(argv: list[str]) -> None:
    """Start a process that outlives this one and shows no window (Windows)."""
    flags = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW
    subprocess.Popen(argv, creationflags=flags, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _port_taken(port: int) -> bool:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _quote(arg: str) -> str:
    return arg if re.fullmatch(r"[\w./:@+-]+", arg) else '"' + arg.replace('"', '\\"') + '"'


# ---------------------------------------------------------------- commands

def install(s: Setup, auto_update: bool = True, do_import: bool = True, sources: list[str] | None = None,
            force: bool = False) -> int:
    say = s.say
    other = s.other_connection()
    if other and not force:
        say(f"This computer is already connected to a COUNCIL memory at {other}.")
        say("Nothing was changed. To switch it to a memory on this computer, run: council install --force")
        say("To connect Codex to that memory instead, run: python3 ~/.council/hook.py connect codex")
        return 1
    say(f"COUNCIL {__version__}")
    s.token()
    from .store import Store

    store = Store(s.data)  # creates the vault with its first notes
    say(f"1/4 memory        {store.vault}")
    if do_import:
        from . import migrate

        found = [{"kind": migrate.kind_of(Path(p).expanduser()), "path": str(Path(p).expanduser().resolve())}
                 for p in sources] if sources else migrate.detect(s.home)
        if not found:
            say("    no existing memory found on this computer")
        migrate.run(store, found, say=say, explicit=bool(sources))
    if not s.healthy() and _port_taken(s.port):
        say(f"2/4 service       port {s.port} on this computer is used by another program.")
        say(f"    Run the installer again with another port, for example: --port {s.port + 1}")
        return 1
    try:
        s.install_service(auto_update)
    except SetupError as e:
        say(f"2/4 service       FAILED: {e}")
        say(f"    You can still run it by hand: {' '.join(s.python)} serve")
        return 1
    version = s.healthy(wait=20)
    if not version and s.system == "Darwin":
        # launchd sometimes loads the job without ever starting it (seen on fresh macOS CI runners): start it again.
        s.run(["launchctl", "kickstart", "-k", f"{s._domain()}/{SERVICE}"])
        version = s.healthy(wait=20)
    if not version:
        say(f"2/4 service       did not answer on {s.url}. See {s.data / 'service.log'}")
        for line in s.service_report():
            say("    " + line)
        return 1
    say(f"2/4 service       running on {s.url}, starts by itself at login")
    problems = s.connect()
    say("3/4 Claude Code   " + ("hooks and MCP tools connected" if not problems else "not fully connected"))
    for p in problems:
        say(f"    {p}")
    connect_codex(s)
    carry_sessions_over(s)
    say("4/4 updates       " + ("checked every day, installed automatically" if auto_update else "off (run `council update` yourself)"))
    say("")
    say("Done. Open a new Claude Code session and say hello: it already knows what is in the memory.")
    say(f"Your notes are plain files in {store.vault}")
    say(f"The command, for later: {s.link_command()}")
    if not (s.data / "notion" / "config.json").exists():
        say("Optional: see the memory in Notion too, with `council notion setup`; `council notion no` if not wanted.")
    return 0


def refresh_hook(s: Setup) -> bool:
    """Copy the hook's files again when ``~/.council/hook.py`` exists and a file next to it is missing or differs
    from this package's: an update runs the old ``copy_hook``, which knew only ``hook.py``. Returns whether it
    copied. Only the installed service does this: a server run by hand, on another data folder than the install's
    own (``~/.council``) or without an installed service (``service_installed()`` is False; None, which cannot be
    told, goes on), edits nothing. A computer without the hook (a server) gets nothing."""
    if s.data != (s.home / ".council").resolve() or s.service_installed() is False:
        return False
    if not s.hook.is_file():
        return False
    package = Path(__file__).parent
    for name in HOOK_FILES:
        there = s.hook.with_name(name)
        if not there.is_file() or there.read_bytes() != (package / name).read_bytes():
            s.copy_hook()
            return True
    return False


def last_said(run) -> str:
    """The last line ``run(say)`` said, on one line; "" when it said nothing."""
    lines: list[str] = []
    run(lines.append)
    return " ".join(lines[-1].split()) if lines else ""


def connect_codex(s: Setup) -> None:
    """Install's Codex line, when Codex is on this computer: the local memory, with the address and key the
    Claude Code step uses. The line comes from connect's answer and the files' state, not from what connect said
    (that names files and commands for someone who ran connect itself). A problem is said, never raised."""
    link = hook.codex_link
    if link is None or link.codex_home(s.home) is None:
        return
    try:
        before = link.state(s.home, s.url)
        said: list[str] = []
        code = link.connect(s.home, s.url, s.token(), say=said.append)
        after = link.state(s.home, s.url)
        folder = link.codex_home(s.home)
        config, agents = folder / "config.toml", folder / "AGENTS.md"
        try:
            elsewhere = link.table_url(config.read_text(encoding="utf-8")) if config.is_file() else None
        except (OSError, UnicodeDecodeError):  # connect has said so
            elsewhere = None
        if code == 0 and after == "connected":
            closing = "already connected" if before == "connected" else "connected"
            text = agents.read_text(encoding="utf-8") if agents.is_file() else ""  # connect has just read it
            if link.START not in text and "council_" in text:
                closing += ("; instructions written by hand were kept:"
                            " run council connect codex --replace to replace them")
        elif code and elsewhere:  # a table at another address: connect changes it only with --force
            closing = f"points at {elsewhere}: run council connect codex --force"
        else:  # a form connect does not read, a file it cannot read or write, broken marks: what it said last
            closing = " ".join(said[-1].split()) if said else ""
    except Exception as e:  # Codex is optional: the install is done either way
        closing = f"could not be connected: {e}"
    s.say(f"    Codex         {closing or 'no answer'}")


def carry_sessions_over(s: Setup) -> None:
    """Install's sessions line: send the records of the sessions already on this computer (the same run as
    `council sessions sync`). A problem is said, never raised."""
    if hook.transfer is None:
        return
    try:
        env = hook.history_env(say=print, config=s.config, state=s.hook.parent / "state")._replace(
            home=s.home, hook=s.hook)
        closing = last_said(lambda say: hook.transfer.cli(["sync"], env._replace(say=say)))
    except Exception as e:
        closing = f"could not be carried over: {e}"
    s.say(f"    sessions      {closing or 'no answer'}")


def uninstall(s: Setup) -> int:
    s.remove_service()
    s.disconnect()
    if hook.codex_link is not None and hook.codex_link.codex_home(s.home) is not None:
        try:
            hook.codex_link.disconnect(s.home, say=lambda line: s.say("    " + line))
        except Exception as e:  # the rest of the removal does not wait on Codex's files
            s.say(f"    Codex was not cleaned up: {e}")
    s.unlink_command()
    s.say("COUNCIL was removed from this computer: service, update check, hooks and MCP tools.")
    s.say(f"Your notes were not touched: {s.data / 'vault'}")
    return 0


def status(s: Setup) -> int:
    version = s.healthy()
    info = _update_state(s.data)
    installed = s.service_installed()
    s.say(f"version      {__version__}")
    s.say(f"service      {'running on ' + s.url + (' (' + version + ')' if version else '') if version else 'not running'}"
          + ("" if installed else " · whether it starts at login could not be read here" if installed is None
             else " · not installed as a background service"))
    s.say(f"hooks        {'installed' if s.hooks_installed() else 'not installed'}")
    mode = mode_of(s._read_json(s.config))
    s.say(f"delegation   {mode}" + (" · hook not registered" if mode == "enforce" and not s.tool_hooks_installed() else ""))
    mcp = (s._read_json(s.claude_json) or {}).get("mcpServers", {}).get("council", {}).get("url", "")
    s.say(f"mcp tools    {'connected to Claude Code' if mcp.startswith(s.url) else 'not connected to Claude Code'}")
    s.say(f"codex        {hook.codex_link.state(s.home, s.url) if hook.codex_link else 'not available'}")
    s.say(f"auto-update  {'on' if s.updater_installed() else 'off'}"
          + (f" · last check {time.strftime('%Y-%m-%d %H:%M', time.localtime(info['checked']))}" if info.get("checked") else "")
          + (f" · problem: {info['error']}" if info.get("error") else ""))
    s.say(f"notes        {s.data / 'vault'}")
    if (s.data / "vault").is_dir():
        from . import migrate
        import sqlite3
        from . import history
        from .store import Store, StoreError

        try:
            memory = Store(s.data, frozen=True)
            try:
                report = memory.diagnostics()
                count, sources = migrate.summary(memory)
                records = history.count(memory)
            finally:
                memory.index.db.close()
        except (OSError, StoreError, sqlite3.Error):
            s.say("memory       unavailable")
            return 1
        s.say(f"history      {report['history']} · last commit {report.get('last_commit', '-')}")
        s.say(f"index        {report['index']} · pending notes {report.get('index_lag', '-')}")
        s.say(f"backup       {report['backup']} · last success {report['last_backup'] or '-'}")
        s.say(f"sessions     {records} session record{'' if records == 1 else 's'}")
        if count:
            s.say(f"imported     {count} note{'' if count == 1 else 's'}, from: {', '.join(sources)}")
    return 0 if version else 1


# ---------------------------------------------------------------- updates

def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def latest_release(repo: str = REPO) -> str | None:
    """Tag of the latest published release, or None when it cannot be read."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "council-update"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/latest", headers=headers)
    from .hook import ssl_context  # some Python builds ship without a certificate store; the hook knows the way round

    try:
        with urllib.request.urlopen(req, timeout=20, context=ssl_context()) as r:
            return json.loads(r.read().decode()).get("tag_name") or None
    except (OSError, ValueError, urllib.error.URLError):
        return None


def _update_state(data: Path) -> dict:
    try:
        return json.loads((Path(data) / "update.json").read_text())
    except (OSError, ValueError):
        return {}


def _save_update_state(data: Path, state: dict) -> None:
    if state.get("error"):
        state.setdefault("error_since", time.time())
    else:
        state.pop("error_since", None)
    Path(data).mkdir(parents=True, exist_ok=True)
    tmp = Path(data) / ".update.json.tmp"
    tmp.write_text(json.dumps(state))
    os.replace(tmp, Path(data) / "update.json")


def update(s: Setup, force: bool = False, latest=latest_release) -> int:
    """Install the latest published release if it is newer than this one, then restart the service."""
    state = _update_state(s.data)
    state["checked"] = time.time()
    tag = latest()
    if not tag:
        state["error"] = "could not read the latest release"
        _save_update_state(s.data, state)
        s.say("could not read the latest release from GitHub")
        return 1
    if version_tuple(tag) <= version_tuple(__version__) and not force:
        if state.get("package") and state.get("error") and s.healthy() != __version__:
            _save_update_state(s.data, state)
            s.say(state["error"])
            return 1
        state.pop("error", None)
        _save_update_state(s.data, state)
        s.say(f"up to date ({__version__})")
        return 0
    source = os.environ.get("COUNCIL_UPDATE_SOURCE", f"git+https://github.com/{REPO}@{{tag}}").format(tag=tag)
    # A scheduled update starts under pythonw. Use console Python with CREATE_NO_WINDOW
    # so pip's own Git children inherit a hidden console too.
    executable = Path(sys.executable)
    if s.system == "Windows" and executable.name.lower() == "pythonw.exe":
        executable = executable.with_name("python.exe")
    cmd = [str(executable), "-m", "pip", "install", "--quiet", "--upgrade", source]
    if force:
        cmd[5:5] = ["--force-reinstall", "--no-deps"]
    r = s.run(cmd)
    if r.returncode != 0:
        state["error"] = f"installing {tag} failed: " + ((r.stderr or r.stdout or "").strip().splitlines() or ["pip failed"])[-1][:200]
        _save_update_state(s.data, state)
        s.say(state["error"])
        return 1
    target = tag.lstrip("v")
    state["package"] = target
    state.pop("installed", None)
    _save_update_state(s.data, state)

    def activate(version):
        try:
            if s.hook.exists():
                s.copy_hook()
            return s.restart_service() and s.healthy(wait=20, expected=version) == version
        except (OSError, SetupError):
            return False

    if not s.service_installed():
        state["error"] = f"installed {tag}, service restart not verified"
    elif not activate(target):
        state["error"] = f"service did not start with {tag}"
        if target != __version__:
            old = os.environ.get("COUNCIL_UPDATE_SOURCE", f"git+https://github.com/{REPO}@{{tag}}")
            rollback = [*cmd[:-1], old.format(tag="v" + __version__)]
            if s.run(rollback).returncode == 0:
                state["package"] = __version__
                state["error"] += "; previous version restored" if activate(__version__) else "; restart failed"
            else:
                state["error"] += "; rollback failed"
    else:
        state.pop("error", None)
        state["installed"] = {"from": __version__, "to": target, "at": time.time(), "announced": False}
    _save_update_state(s.data, state)
    if state.get("error"):
        s.say(state["error"])
        return 1
    s.say(f"updated {__version__} -> {target}")
    return 0


def update_notice(data: Path) -> str | None:
    """One sentence for the agent after an automatic update, or once updates have failed for three days."""
    state = _update_state(data)
    done = state.get("installed")
    if done and not done.get("announced"):
        done["announced"] = True
        _save_update_state(data, state)
        return f"COUNCIL updated itself from {done['from']} to {done['to']}. Tell the user once."
    failing_for = time.time() - state.get("error_since", time.time())
    if state.get("error") and failing_for > 3 * 86400 and time.time() - state.get("error_told", 0) > 7 * 86400:
        state["error_told"] = time.time()
        _save_update_state(data, state)
        return f"COUNCIL's automatic update is failing ({state['error']}). Tell the user once."
    return None
