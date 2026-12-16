"""France Travail "Offres d'emploi v2" API. Needs free client credentials from francetravail.io."""

from __future__ import annotations

import urllib.parse

from ..http import request
from ..model import Offer, scrub

NAME = "france_travail"
LABEL = "France Travail"
TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"

CONTRACT_PARAMS = {
    "cdi": {"typeContrat": "CDI"},
    "cdd": {"typeContrat": "CDD"},
    "interim": {"typeContrat": "MIS"},
    "alternance": {"alternance": "true"},
}


def token(client_id: str, client_secret: str) -> str:
    _, data = request("POST", TOKEN_URL, data={
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": "api_offresdemploiv2 o2dsoffre",
    })
    tok = data.get("access_token") if isinstance(data, dict) else None
    if not tok:
        raise RuntimeError("authentification France Travail refusée")
    return tok


def parse(payload: dict) -> list[Offer]:
    offers = []
    for r in payload.get("resultats", []) or []:
        if not r.get("id") or not r.get("intitule"):
            continue
        url = (r.get("origineOffre") or {}).get("urlOrigine") or f"https://candidat.francetravail.fr/offres/recherche/detail/{r['id']}"
        offers.append(Offer(
            source=NAME,
            source_id=str(r["id"]),
            title=r["intitule"],
            company=(r.get("entreprise") or {}).get("nom", "") or "",
            location=(r.get("lieuTravail") or {}).get("libelle", "") or "",
            contract=("alternance, " if r.get("alternance") else "") + (r.get("typeContratLibelle") or r.get("typeContrat") or ""),
            url=url,
            description=scrub(r.get("description", "")),
            published=str(r.get("dateCreation", ""))[:10],
            skills=[c.get("libelle", "") for c in (r.get("competences") or []) if c.get("libelle")][:20],
        ))
    return offers


def fetch(cfg: dict, secrets: dict) -> list[Offer]:
    creds = secrets.get("france_travail") or {}
    if not creds.get("client_id") or not creds.get("client_secret"):
        raise RuntimeError("identifiants France Travail absents (postulo-veille secrets france-travail)")
    search = cfg["search"]
    tok = token(creds["client_id"], creds["client_secret"])
    params = {"range": "0-149", "publieeDepuis": "7", "sort": "1"}
    if search.get("mots_cles"):
        params["motsCles"] = ",".join(search["mots_cles"][:5])
    if search.get("departements"):
        params["departement"] = ",".join(search["departements"][:5])
    params.update(CONTRACT_PARAMS.get(search.get("type_contrat", ""), {}))
    _, payload = request("GET", f"{SEARCH_URL}?{urllib.parse.urlencode(params)}", headers={"Authorization": f"Bearer {tok}"})
    return parse(payload if isinstance(payload, dict) else {})
