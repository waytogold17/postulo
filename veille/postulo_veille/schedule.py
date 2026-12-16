"""Daily scheduling with the OS's own user-level scheduler. No root, no daemon of ours."""

from __future__ import annotations

import os
import platform
import plistlib
import re
import shlex
import subprocess
import sys
from pathlib import Path

LABEL = "fr.postulo.veille"


def _cmd() -> list[str]:
    return [sys.executable, "-m", "postulo_veille", "run", "--quiet"]


def _check_time(hhmm: str) -> tuple[int, int]:
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", hhmm)
    if not m:
        raise ValueError("heure invalide, format HH:MM")
    return int(m.group(1)), int(m.group(2))


def systemd_units(hhmm: str) -> dict[str, str]:
    h, m = _check_time(hhmm)
    exec_line = " ".join(shlex.quote(c) for c in _cmd())
    return {
        "postulo-veille.service": (
            "[Unit]\nDescription=Postulo daily job watch\n\n"
            f"[Service]\nType=oneshot\nExecStart={exec_line}\nNice=10\n"
            "NoNewPrivileges=true\nPrivateTmp=true\n"
        ),
        "postulo-veille.timer": (
            "[Unit]\nDescription=Postulo daily job watch\n\n"
            f"[Timer]\nOnCalendar=*-*-* {h:02d}:{m:02d}:00\nPersistent=true\nRandomizedDelaySec=600\n\n"
            "[Install]\nWantedBy=timers.target\n"
        ),
    }


def launchd_plist(hhmm: str) -> bytes:
    h, m = _check_time(hhmm)
    log = str(Path.home() / "Library" / "Logs" / "postulo-veille.log")
    return plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": _cmd(),
        "StartCalendarInterval": {"Hour": h, "Minute": m},
        "StandardOutPath": log,
        "StandardErrorPath": log,
        "ProcessType": "Background",
    })


def windows_args(hhmm: str) -> list[str]:
    _check_time(hhmm)
    tr = subprocess.list2cmdline(_cmd())
    return ["schtasks", "/Create", "/SC", "DAILY", "/ST", hhmm, "/TN", "Postulo-veille", "/TR", tr, "/F"]


def install(hhmm: str = "08:30", dry_run: bool = False) -> str:
    system = platform.system()
    if system == "Linux":
        unit_dir = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user"
        units = systemd_units(hhmm)
        if dry_run:
            return "\n".join(f"# {unit_dir / n}\n{t}" for n, t in units.items())
        unit_dir.mkdir(parents=True, exist_ok=True)
        for name, text in units.items():
            (unit_dir / name).write_text(text, encoding="utf-8")
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        subprocess.run(["systemctl", "--user", "enable", "--now", "postulo-veille.timer"], check=True)
        return f"Veille programmée tous les jours vers {hhmm} (systemd, utilisateur). Rattrapée au démarrage si l'ordinateur était éteint."
    if system == "Darwin":
        path = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
        data = launchd_plist(hhmm)
        if dry_run:
            return f"# {path}\n{data.decode()}"
        path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["launchctl", "unload", str(path)], capture_output=True)
        path.write_bytes(data)
        subprocess.run(["launchctl", "load", str(path)], check=True)
        return f"Veille programmée tous les jours à {hhmm} (launchd)."
    if system == "Windows":
        args = windows_args(hhmm)
        if dry_run:
            return subprocess.list2cmdline(args)
        subprocess.run(args, check=True, capture_output=True)
        return f"Veille programmée tous les jours à {hhmm} (Planificateur de tâches)."
    raise RuntimeError(f"système non pris en charge : {system}")


def remove() -> str:
    system = platform.system()
    if system == "Linux":
        subprocess.run(["systemctl", "--user", "disable", "--now", "postulo-veille.timer"], capture_output=True)
        unit_dir = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user"
        for n in ("postulo-veille.timer", "postulo-veille.service"):
            (unit_dir / n).unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True)
    elif system == "Darwin":
        path = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
        subprocess.run(["launchctl", "unload", str(path)], capture_output=True)
        path.unlink(missing_ok=True)
    elif system == "Windows":
        subprocess.run(["schtasks", "/Delete", "/TN", "Postulo-veille", "/F"], capture_output=True)
    return "Planification supprimée."
