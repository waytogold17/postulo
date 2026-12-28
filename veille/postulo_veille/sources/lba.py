"""La bonne alternance (public service API, apprenticeships). Needs a free token."""

from __future__ import annotations

import urllib.parse

from ..http import request
from ..model import Offer, scrub

NAME = "lba"
LABEL = "La bonne alternance"
URL = "https://api.apprentissage.beta.gouv.fr/api/job/v1/search"


def _get(d, path, default=None):
    for k in path.split("."):
        if not isinstance(d, dict):
            return default
        d = d.get(k)
    return default if d is None else d


def parse(payload: dict) -> list[Offer]:
    offers = []
    for j in payload.get("jobs", []) or []:
        oid = _get(j, "identifier.id") or _get(j, "identifier.partner_job_id")
        title = _get(j, "offer.title", "")
        if not oid or not title:
            continue
        skills = _get(j, "offer.desired_skills", []) or []
        offers.append(Offer(
            source=NAME,
            source_id=str(oid),
            title=title,
            company=_get(j, "workplace.brand") or _get(j, "workplace.name") or _get(j, "workplace.legal_name") or "",
            location=_get(j, "workplace.location.address", ""),
            contract=", ".join(_get(j, "contract.type", []) or []) or "alternance",
            url=_get(j, "apply.url", ""),
            description=scrub(_get(j, "offer.description", "")),
            published=str(_get(j, "offer.publication.creation", "") or "")[:10],
            skills=[str(s) for s in skills][:20],
        ))
    return offers


def fetch(cfg: dict, secrets: dict) -> list[Offer]:
    token = secrets.get("lba_token")
    if not token:
        raise RuntimeError("jeton La bonne alternance absent (postulo-veille secrets lba)")
    search = cfg["search"]
    if not search.get("romes"):
        raise RuntimeError("codes ROME manquants dans la configuration (postulo-veille init)")
    qs = [("romes", ",".join(search["romes"]))]
    for d in search.get("departements", []):
        qs.append(("departements", d))
    _, payload = request("GET", f"{URL}?{urllib.parse.urlencode(qs)}", headers={"Authorization": f"Bearer {token}"})
    offers = parse(payload)
    warnings = payload.get("warnings") if isinstance(payload, dict) else None
    if not offers and warnings:
        # Surface API-side reasons (unknown ROME code, bad department...) instead of a silent zero.
        raise RuntimeError("aucune offre, l'API signale : " + "; ".join(str(w)[:150] for w in warnings[:3]))
    return offers
