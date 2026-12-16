"""Configuration and secrets. Everything lives in the user's home, owner-only."""

from __future__ import annotations

import json
import os
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "postulo"
CONFIG_FILE = CONFIG_DIR / "veille.json"
LBA_TOKEN_FILE = CONFIG_DIR / "lba_token"
FT_FILE = CONFIG_DIR / "france_travail.json"

DEFAULT = {
    "workspace": "",
    "sources": {"lba": True, "france_travail": False, "jobspy_indeed": False},
    "search": {
        "type_contrat": "",
        "mots_cles": [],
        "romes": [],
        "departements": [],
        "ville": "",
        "exclure": [],
    },
    "max_offres": 20,
    "score_min": 30,
}


def default_workspace() -> Path:
    docs = Path.home() / "Documents"
    return (docs if docs.is_dir() else Path.home()) / "Postulo"


def _write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    tmp = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def load() -> dict:
    cfg = json.loads(json.dumps(DEFAULT))
    if CONFIG_FILE.exists():
        user = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    if not cfg["workspace"]:
        cfg["workspace"] = str(default_workspace())
    cfg["max_offres"] = max(1, min(50, int(cfg.get("max_offres", 20))))
    return cfg


def save(cfg: dict) -> None:
    _write_private(CONFIG_FILE, json.dumps(cfg, ensure_ascii=False, indent=2))


def load_secrets() -> dict:
    secrets: dict = {}
    if LBA_TOKEN_FILE.exists():
        secrets["lba_token"] = LBA_TOKEN_FILE.read_text(encoding="utf-8").strip()
    if FT_FILE.exists():
        secrets["france_travail"] = json.loads(FT_FILE.read_text(encoding="utf-8"))
    return secrets


def save_france_travail(client_id: str, client_secret: str) -> None:
    _write_private(FT_FILE, json.dumps({"client_id": client_id, "client_secret": client_secret}))


def save_lba_token(token: str) -> None:
    _write_private(LBA_TOKEN_FILE, token.strip() + "\n")


def load_profile(workspace: str) -> dict:
    p = Path(workspace) / ".data" / "profil.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))
