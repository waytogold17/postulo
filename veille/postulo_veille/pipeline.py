"""One watch run: fetch -> dedup -> rank -> digest. Writes only inside the workspace."""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

from . import config as C
from . import scoring
from .model import Offer
from .sources import ALL

SEEN_DAYS = 45


def _private_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def dedup(offers: list[Offer]) -> list[Offer]:
    out, keys, prints = [], set(), set()
    for o in offers:
        if o.key in keys or o.fingerprint in prints:
            continue
        keys.add(o.key)
        prints.add(o.fingerprint)
        out.append(o)
    return out


def _md_cell(text: str) -> str:
    return (text or "").replace("|", "/").replace("\n", " ").strip()


def render_markdown(day: str, top: list[Offer], stats: dict) -> str:
    lines = [
        f"# Veille Postulo du {day}",
        "",
        f"{len(top)} offres retenues sur {stats['total']} trouvées "
        f"({', '.join(f'{k} : {v}' for k, v in stats['by_source'].items()) or 'aucune source'}).",
        "",
        "Pour préparer un dossier, dis à Claude : *prépare le dossier pour l'offre n°3 de la veille*.",
        "",
        "| N° | Score | Offre | Entreprise | Lieu | Pourquoi |",
        "|---|---|---|---|---|---|",
    ]
    for i, o in enumerate(top, 1):
        title = f"[{_md_cell(o.title)}]({o.url})" if o.url else _md_cell(o.title)
        new = "" if not o.already_seen else " (déjà vue)"
        lines.append(f"| {i} | {o.score} | {title}{new} | {_md_cell(o.company)} | {_md_cell(o.location)} | {_md_cell('; '.join(o.reasons))} |")
    if stats["errors"]:
        lines += ["", "## Sources en erreur", ""] + [f"- {k} : {v}" for k, v in stats["errors"].items()]
    lines += ["", "_Classement automatique sans IA, à partir de ton profil. Vérifie toujours l'offre sur le site d'origine._", ""]
    return "\n".join(lines)


def run(cfg: dict | None = None, *, fetchers: dict | None = None, today: dt.date | None = None) -> dict:
    cfg = cfg or C.load()
    today = today or dt.date.today()
    day = today.isoformat()
    ws = Path(cfg["workspace"])
    data_dir = ws / ".data" / "veille"
    secrets = C.load_secrets()
    profile = C.load_profile(str(ws))
    fetchers = fetchers or {name: mod.fetch for name, mod in ALL.items()}

    collected: list[Offer] = []
    stats = {"total": 0, "by_source": {}, "errors": {}}
    for name, enabled in cfg["sources"].items():
        if not enabled or name not in fetchers:
            continue
        label = ALL[name].LABEL if name in ALL else name
        try:
            got = fetchers[name](cfg, secrets)
            stats["by_source"][label] = len(got)
            collected.extend(got)
        except Exception as e:  # one failing source must not block the digest
            stats["errors"][label] = str(e)[:200]

    offers = dedup(collected)
    stats["total"] = len(offers)

    seen_file = data_dir / "seen.json"
    seen = json.loads(seen_file.read_text(encoding="utf-8")) if seen_file.exists() else {}
    cutoff = (today - dt.timedelta(days=SEEN_DAYS)).isoformat()
    seen = {k: v for k, v in seen.items() if v >= cutoff}
    for o in offers:
        o.already_seen = o.key in seen and seen[o.key] < day

    ranked = scoring.rank(offers, profile, cfg, today)
    kept = [o for o in ranked if o.score >= cfg.get("score_min", 30)]
    # New offers first among equal scores, already-seen ones only fill the remaining slots.
    fresh = [o for o in kept if not o.already_seen]
    top = (fresh + [o for o in kept if o.already_seen])[: cfg["max_offres"]]

    for o in offers:
        seen.setdefault(o.key, day)
    _private_json(seen_file, seen)

    digest = {
        "date": day,
        "stats": stats,
        "profil_present": bool(profile),
        "offres": [dict(o.to_dict(), numero=i) for i, o in enumerate(top, 1)],
    }
    _private_json(data_dir / f"{day}.json", digest)
    _private_json(data_dir / "latest.json", digest)
    md_path = ws / "Veille" / f"{day}.md"
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_markdown(day, top, stats), encoding="utf-8")
    scores = [o.score for o in ranked]
    stats["debug"] = {
        "score_min": cfg.get("score_min", 30),
        "au_dessus_du_minimum": len(kept),
        "deja_vues": sum(1 for o in offers if o.already_seen),
        "meilleurs_scores": scores[:5],
        "profil_trouve": bool(profile),
        "recherche": {k: cfg["search"].get(k) for k in ("type_contrat", "mots_cles", "romes", "departements", "ville")},
    }
    return {"digest": str(md_path), "retenues": len(top), **stats}
