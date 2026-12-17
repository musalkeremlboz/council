"""Run background commands without opening a console on Windows."""
import subprocess


def run_hidden(command, **kwargs):
    # CREATE_NO_WINDOW is only defined on Windows. Keep POSIX defaults.
    return subprocess.run(command, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **kwargs)
