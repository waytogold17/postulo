"""Deterministic offer ranking against the candidate profile.

No LLM, no network: the same profile and the same offers always give the same
ranking, and every point of the score comes with a human-readable reason.
"""

from __future__ import annotations

import datetime as dt
import re

from .model import Offer, norm

STOP = set("""
a au aux avec ce ces dans de des du en et la le les leur ou par pour sur un une vos votre nous vous il elle
h f hf h/f f/h ans an mois sein poste emploi offre equipe entreprise travail profil mission missions
""".split())

CONTRACT_WORDS = {
    "alternance": ("alternance", "apprentissage", "apprenti", "professionnalisation", "contrat pro"),
    "stage": ("stage", "stagiaire", "internship"),
    "cdi": ("cdi",),
    "cdd": ("cdd",),
    "interim": ("interim", "mission interim"),
}


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9+#.]{2,}", norm(text)) if t not in STOP}


def phrase_in(phrase: str, text_norm: str) -> bool:
    p = norm(phrase)
    return bool(p) and re.search(rf"(?<![a-z0-9]){re.escape(p)}(?![a-z0-9])", text_norm) is not None


def profile_terms(profile: dict, cfg: dict) -> dict:
    rech = (profile or {}).get("recherche", {}) or {}
    metiers = list(dict.fromkeys((cfg["search"].get("mots_cles") or []) + (rech.get("metiers") or [])))
    skills = list((profile or {}).get("competences", []) or [])
    for exp in (profile or {}).get("experiences", []) or []:
        poste = exp.get("poste")
        if poste:
            skills.append(poste)
    return {
        "metiers": [m for m in metiers if m],
        "skills": list(dict.fromkeys(s for s in skills if s and len(norm(s)) >= 2))[:60],
        "contract": (cfg["search"].get("type_contrat") or rech.get("type_contrat") or "").lower(),
        "departements": cfg["search"].get("departements") or [],
        "ville": cfg["search"].get("ville") or "",
        "exclure": cfg["search"].get("exclure") or [],
    }


def score_offer(offer: Offer, terms: dict, today: dt.date | None = None) -> Offer:
    today = today or dt.date.today()
    title_n = norm(offer.title)
    full_n = norm(" ".join([offer.title, offer.description, offer.contract, " ".join(offer.skills)]))
    score, reasons = 0, []

    for word in terms["exclure"]:
        if phrase_in(word, title_n):
            offer.score, offer.reasons = 0, [f"exclu : « {word} » dans l'intitulé"]
            return offer

    # Job title (max 35): exact phrase in the title beats word overlap.
    best = 0
    best_label = ""
    for m in terms["metiers"]:
        if phrase_in(m, title_n):
            pts = 35
        else:
            mt = tokens(m)
            overlap = len(mt & tokens(offer.title))
            pts = int(25 * overlap / len(mt)) if mt else 0
        if pts > best:
            best, best_label = pts, m
    if best:
        score += best
        reasons.append(f"intitulé proche de « {best_label} »")

    # Skills (max 30, 6 points each).
    matched = [s for s in terms["skills"] if phrase_in(s, full_n)]
    if matched:
        score += min(30, 6 * len(matched))
        reasons.append("compétences : " + ", ".join(matched[:4]))

    # Contract type (15).
    wanted = terms["contract"]
    if wanted and any(w in full_n for w in CONTRACT_WORDS.get(wanted, (wanted,))):
        score += 15
        reasons.append(f"contrat : {wanted}")

    # Location (15).
    loc_n = norm(offer.location)
    # Department as "94" / "94 - Creteil", or inside a postal code "94000".
    dep_hit = next((d for d in terms["departements"]
                    if re.search(rf"(?<!\d){re.escape(d)}(?:\d{{{5 - len(d)}}})?(?!\d)", loc_n)), None)
    if dep_hit:
        score += 15
        reasons.append(f"lieu : {offer.location}")
    elif terms["ville"] and phrase_in(terms["ville"], loc_n):
        score += 15
        reasons.append(f"lieu : {offer.location}")

    # Freshness (max 5).
    try:
        age = (today - dt.date.fromisoformat(offer.published[:10])).days
        if 0 <= age <= 2:
            score += 5
            reasons.append("publiée il y a moins de 3 jours")
        elif age <= 7:
            score += 3
    except ValueError:
        pass

    offer.score = min(100, score)
    offer.reasons = reasons or ["peu de points communs avec ton profil"]
    return offer


def rank(offers: list[Offer], profile: dict, cfg: dict, today: dt.date | None = None) -> list[Offer]:
    terms = profile_terms(profile, cfg)
    scored = [score_offer(o, terms, today) for o in offers]
    scored.sort(key=lambda o: o.title)
    scored.sort(key=lambda o: o.published or "", reverse=True)
    scored.sort(key=lambda o: o.score, reverse=True)
    return scored
