"""Offline tests: no network, isolated HOME."""

import datetime as dt
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ["HOME"] = TMP
os.environ["XDG_CONFIG_HOME"] = str(Path(TMP) / ".config")

from postulo_veille import config as C  # noqa: E402
from postulo_veille import http, pipeline, schedule, scoring  # noqa: E402
from postulo_veille.model import Offer, scrub  # noqa: E402
from postulo_veille.sources import francetravail, lba  # noqa: E402

TODAY = dt.date(2026, 12, 17)

PROFILE = {
    "recherche": {"type_contrat": "alternance", "metiers": ["vendeur conseil"]},
    "competences": ["Encaissement", "Conseil client", "Merchandising", "Excel"],
    "experiences": [{"poste": "Vendeuse", "entreprise": "Boulangerie"}],
}

LBA_PAYLOAD = {
    "jobs": [
        {
            "identifier": {"id": "lba1", "partner_label": "La bonne alternance"},
            "offer": {"title": "Vendeur conseil en alternance H/F", "description": "Conseil client, encaissement. Contact: rh@shop.fr ou 06 12 34 56 78",
                      "desired_skills": ["Merchandising"], "publication": {"creation": "2026-12-16T09:00:00Z"}},
            "workplace": {"brand": "Intersport", "location": {"address": "12 rue X 94000 Créteil"}},
            "contract": {"type": ["Apprentissage"]},
            "apply": {"url": "https://example.org/offre/lba1"},
        },
        {"identifier": {"id": "bad"}, "offer": {}},
    ],
    "recruiters": [], "warnings": [],
}

FT_PAYLOAD = {
    "resultats": [
        {"id": "201XYZ", "intitule": "Développeur senior Java", "description": "Java, Spring",
         "dateCreation": "2026-12-01T10:00:00.000Z", "lieuTravail": {"libelle": "75 - Paris 15e"},
         "entreprise": {"nom": "ACME"}, "typeContrat": "CDI", "typeContratLibelle": "Contrat à durée indéterminée",
         "alternance": False, "competences": [{"libelle": "Java"}]},
        {"id": "201ABC", "intitule": "Vendeur conseil (H/F)", "description": "Vente, conseil client, encaissement",
         "dateCreation": "2026-12-15T10:00:00.000Z", "lieuTravail": {"libelle": "94 - CRETEIL"},
         "entreprise": {"nom": "Decathlon"}, "typeContratLibelle": "Contrat d'apprentissage", "alternance": True,
         "origineOffre": {"urlOrigine": "https://candidat.francetravail.fr/offres/recherche/detail/201ABC"}},
    ]
}


def cfg_for(ws: Path) -> dict:
    cfg = C.load()
    cfg["workspace"] = str(ws)
    cfg["search"].update({"type_contrat": "alternance", "mots_cles": ["vendeur conseil"], "departements": ["94"], "exclure": ["senior"]})
    cfg["sources"] = {"lba": True, "france_travail": True, "jobspy_indeed": False}
    return cfg


class TestParsing(unittest.TestCase):
    def test_lba_parse_and_scrub(self):
        offers = lba.parse(LBA_PAYLOAD)
        self.assertEqual(len(offers), 1)
        o = offers[0]
        self.assertEqual((o.company, o.published, o.contract), ("Intersport", "2026-12-16", "Apprentissage"))
        self.assertNotIn("rh@shop.fr", o.description)
        self.assertNotIn("06 12 34 56 78", o.description)

    def test_ft_parse(self):
        offers = francetravail.parse(FT_PAYLOAD)
        self.assertEqual([o.source_id for o in offers], ["201XYZ", "201ABC"])
        self.assertTrue(offers[1].contract.startswith("alternance"))
        self.assertIn("201XYZ", offers[0].url)

    def test_scrub(self):
        self.assertNotIn("@", scrub("écrire à jean.dupont@exemple.com"))


class TestLbaWarnings(unittest.TestCase):
    def test_zero_jobs_with_warnings_is_reported(self):
        from unittest import mock
        with mock.patch.object(lba, "request", return_value=(200, {"jobs": [], "warnings": [{"code": "ROME_INVALID"}]})):
            with self.assertRaises(RuntimeError) as ctx:
                lba.fetch({"search": {"romes": ["Z9999"]}}, {"lba_token": "t"})
        self.assertIn("ROME_INVALID", str(ctx.exception))


class TestScoring(unittest.TestCase):
    def test_relevant_offer_beats_irrelevant(self):
        cfg = cfg_for(Path(TMP) / "ws")
        offers = lba.parse(LBA_PAYLOAD) + francetravail.parse(FT_PAYLOAD)
        ranked = scoring.rank(offers, PROFILE, cfg, TODAY)
        self.assertEqual(ranked[0].company, "Intersport")
        self.assertGreaterEqual(ranked[0].score, 70)
        joined = " ".join(ranked[0].reasons)
        for part in ("intitulé", "compétences", "contrat", "lieu"):
            self.assertIn(part, joined)

    def test_exclusion(self):
        cfg = cfg_for(Path(TMP) / "ws")
        o = scoring.rank(francetravail.parse(FT_PAYLOAD)[:1], PROFILE, cfg, TODAY)[0]
        self.assertEqual(o.score, 0)
        self.assertIn("exclu", o.reasons[0])

    def test_deterministic(self):
        cfg = cfg_for(Path(TMP) / "ws")
        a = [o.to_dict() for o in scoring.rank(francetravail.parse(FT_PAYLOAD), PROFILE, cfg, TODAY)]
        b = [o.to_dict() for o in scoring.rank(francetravail.parse(FT_PAYLOAD), PROFILE, cfg, TODAY)]
        self.assertEqual(a, b)

    def test_department_not_matched_inside_other_numbers(self):
        terms = scoring.profile_terms(PROFILE, cfg_for(Path(TMP) / "ws"))
        o = scoring.score_offer(Offer("x", "1", "Vendeur conseil", location="1940 Ville"), terms, TODAY)
        self.assertFalse(any(r.startswith("lieu") for r in o.reasons))


class TestPipeline(unittest.TestCase):
    def test_run_writes_digest_and_dedups(self):
        ws = Path(TMP) / "ws1"
        (ws / ".data").mkdir(parents=True)
        (ws / ".data" / "profil.json").write_text(json.dumps(PROFILE))
        cfg = cfg_for(ws)
        dup = Offer("france_travail", "dup", "Vendeur conseil en alternance H/F", company="Intersport", location="12 rue X 94000 Créteil")

        def boom(cfg, secrets):
            raise RuntimeError("panne simulée")

        fetchers = {
            "lba": lambda c, s: lba.parse(LBA_PAYLOAD),
            "france_travail": lambda c, s: francetravail.parse(FT_PAYLOAD) + [dup],
        }
        res = pipeline.run(cfg, fetchers=fetchers, today=TODAY)
        self.assertEqual(res["total"], 3)  # duplicate across sources removed
        md = Path(res["digest"]).read_text()
        self.assertIn("Intersport", md)
        self.assertNotIn("Développeur senior", md)  # excluded, under score_min
        latest = ws / ".data" / "veille" / "latest.json"
        self.assertEqual(stat.S_IMODE(latest.stat().st_mode), 0o600)
        d = json.loads(latest.read_text())
        self.assertEqual(d["offres"][0]["numero"], 1)

        # Next day: same offers are flagged as already seen, a failing source is reported, not fatal.
        fetchers["france_travail"] = boom
        res2 = pipeline.run(cfg, fetchers=fetchers, today=TODAY + dt.timedelta(days=1))
        d2 = json.loads(latest.read_text())
        self.assertTrue(d2["offres"][0]["already_seen"])
        self.assertIn("France Travail", res2["errors"])
        self.assertIn("meilleurs_scores", res2["debug"])


class TestSafety(unittest.TestCase):
    def test_http_allowlist(self):
        for url in ("https://evil.example.com/x", "http://api.francetravail.io/x", "https://127.0.0.1/"):
            with self.assertRaises(ValueError):
                http.request("GET", url)

    def test_secrets_are_private(self):
        C.save_lba_token("abc")
        self.assertEqual(stat.S_IMODE(C.LBA_TOKEN_FILE.stat().st_mode), 0o600)
        self.assertEqual(C.load_secrets()["lba_token"], "abc")

    def test_schedule_outputs(self):
        units = schedule.systemd_units("07:05")
        self.assertIn("OnCalendar=*-*-* 07:05:00", units["postulo-veille.timer"])
        self.assertIn("NoNewPrivileges=true", units["postulo-veille.service"])
        self.assertIn(b"fr.postulo.veille", schedule.launchd_plist("07:05"))
        self.assertIn("Postulo-veille", schedule.windows_args("07:05"))
        with self.assertRaises(ValueError):
            schedule.systemd_units("25:00; rm -rf ~")

    def test_jobspy_guardrails(self):
        from postulo_veille.sources import jobspy_indeed
        self.assertEqual(jobspy_indeed.MAX_RESULTS, 30)
        src = Path(jobspy_indeed.__file__).read_text()
        self.assertIn('site_name=["indeed"]', src)
        self.assertNotIn("proxies=", src)


if __name__ == "__main__":
    sys.exit(unittest.main())
