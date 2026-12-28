"""Optional Indeed source through JobSpy. Opt-in, personal use only.

Guard-rails are hard-coded and not configurable:
  - Indeed only (no LinkedIn, no Google, no Glassdoor)
  - at most 30 results per search term, at most 3 search terms per run
  - no proxies, no recruiter emails kept
The job boards' terms of use may forbid automated collection: see README.
"""

from __future__ import annotations

import hashlib

from ..model import Offer, scrub

NAME = "jobspy_indeed"
LABEL = "Indeed (JobSpy, optionnel)"
MAX_RESULTS = 30
MAX_TERMS = 3


def _txt(v) -> str:
    if v is None:
        return ""
    s = str(v)
    return "" if s.lower() in ("nan", "none", "nat") else s


def fetch(cfg: dict, secrets: dict) -> list[Offer]:
    try:
        from jobspy import scrape_jobs  # type: ignore
    except ImportError:
        raise RuntimeError(
            "activée dans ta configuration mais JobSpy n'est pas installé : "
            "pipx inject postulo-veille python-jobspy, ou désactive Indeed avec postulo-veille init"
        ) from None
    search = cfg["search"]
    terms = (search.get("mots_cles") or [])[:MAX_TERMS]
    location = search.get("ville") or "France"
    offers: list[Offer] = []
    for term in terms:
        df = scrape_jobs(
            site_name=["indeed"],
            search_term=term,
            location=location,
            results_wanted=MAX_RESULTS,
            hours_old=72,
            country_indeed="France",
        )
        for row in df.to_dict(orient="records"):
            url = _txt(row.get("job_url"))
            title = _txt(row.get("title"))
            if not url or not title:
                continue
            offers.append(Offer(
                source=NAME,
                source_id=_txt(row.get("id")) or hashlib.sha256(url.encode()).hexdigest()[:16],
                title=title,
                company=_txt(row.get("company")),
                location=_txt(row.get("location")),
                contract=_txt(row.get("job_type")),
                url=url,
                description=scrub(_txt(row.get("description"))),
                published=_txt(row.get("date_posted"))[:10],
            ))
    return offers
