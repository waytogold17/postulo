"""Command line: postulo-veille init | run | show | secrets | schedule | config."""

from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

from . import __version__
from . import config as C
from . import pipeline, schedule

JOBSPY_WARNING = """\
JobSpy récupère automatiquement des offres sur Indeed. Les conditions
d'utilisation d'Indeed peuvent interdire cette collecte automatique.
Postulo la limite strictement (Indeed seul, 1 passage par jour, 30 offres
par recherche, aucun proxy, aucune donnée de recruteur conservée), pour un
usage strictement personnel. Tu restes responsable de son utilisation.
Pour activer, tape exactement : j'ai compris
> """


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    try:
        val = input(f"{prompt}{suffix} : ").strip()
    except EOFError:
        val = ""
    return val or default


def split_list(text: str) -> list[str]:
    return [x.strip() for x in text.replace(";", ",").split(",") if x.strip()]


def cmd_init(args) -> int:
    cfg = C.load()
    if args.workspace:
        cfg["workspace"] = str(Path(args.workspace).expanduser().resolve())
    profile = C.load_profile(cfg["workspace"])
    rech = profile.get("recherche", {}) if profile else {}
    print("Configuration de la veille Postulo (Entrée = valeur proposée)\n")
    if not profile:
        print("Aucun profil Postulo trouvé dans", cfg["workspace"], ": fais d'abord l'onboarding avec Claude pour un meilleur classement.\n")
    s = cfg["search"]
    cfg["workspace"] = ask("Dossier Postulo", cfg["workspace"])
    s["type_contrat"] = ask("Type de contrat (alternance, stage, cdi, cdd, interim)", s.get("type_contrat") or rech.get("type_contrat", "")).lower()
    s["mots_cles"] = split_list(ask("Métiers ou mots-clés, séparés par des virgules", ", ".join(s.get("mots_cles") or rech.get("metiers", []))))
    s["departements"] = split_list(ask("Départements (ex : 75, 93, 94)", ", ".join(s.get("departements", []))))
    s["ville"] = ask("Ville principale", s.get("ville", ""))
    print("\nLa bonne alternance cherche par codes ROME (ex : M1805 pour le développement informatique).")
    print("Pour trouver les tiens : demande à Claude « quels codes ROME pour le métier de ... ? »,")
    print("ou cherche ta fiche métier sur francetravail.fr. Laisse vide si tu n'utilises pas La bonne alternance.")
    s["romes"] = split_list(ask("Codes ROME", ", ".join(s.get("romes", []))))
    s["exclure"] = split_list(ask("Mots à exclure des intitulés (ex : senior, commercial terrain)", ", ".join(s.get("exclure", []))))
    cfg["max_offres"] = int(ask("Nombre d'offres par jour (1 à 50)", str(cfg["max_offres"])) or 20)
    src = cfg["sources"]
    src["lba"] = ask("Utiliser La bonne alternance ? (o/n)", "o" if src["lba"] else "n").lower().startswith("o")
    src["france_travail"] = ask("Utiliser France Travail ? (o/n)", "o" if src["france_travail"] else "n").lower().startswith("o")
    want_js = ask("Activer Indeed via JobSpy (optionnel) ? (o/n)", "o" if src["jobspy_indeed"] else "n").lower().startswith("o")
    if want_js and not src["jobspy_indeed"]:
        src["jobspy_indeed"] = input(JOBSPY_WARNING).strip().lower() == "j'ai compris"
        if not src["jobspy_indeed"]:
            print("JobSpy reste désactivé.")
    elif not want_js:
        src["jobspy_indeed"] = False
    C.save(cfg)
    print(f"\nConfiguration enregistrée dans {C.CONFIG_FILE}")
    missing = []
    if src["lba"] and not C.LBA_TOKEN_FILE.exists():
        missing.append("postulo-veille secrets lba")
    if src["france_travail"] and not C.FT_FILE.exists():
        missing.append("postulo-veille secrets france-travail")
    if missing:
        print("À faire ensuite : " + " puis ".join(missing))
    print("Puis teste : postulo-veille run, et programme : postulo-veille schedule install")
    return 0


def cmd_secrets(args) -> int:
    if not sys.stdin.isatty():
        print("Cette commande demande une saisie au clavier.", file=sys.stderr)
        return 2
    if args.which == "lba":
        tok = getpass.getpass("Jeton La bonne alternance (masqué) : ")
        if tok.strip():
            C.save_lba_token(tok)
            print(f"Jeton enregistré dans {C.LBA_TOKEN_FILE} (lisible par toi seul).")
    else:
        cid = getpass.getpass("France Travail client_id (masqué) : ")
        sec = getpass.getpass("France Travail client_secret (masqué) : ")
        if cid.strip() and sec.strip():
            C.save_france_travail(cid.strip(), sec.strip())
            print(f"Identifiants enregistrés dans {C.FT_FILE} (lisibles par toi seul).")
    return 0


def cmd_run(args) -> int:
    res = pipeline.run()
    if not args.quiet:
        print(f"{res['retenues']} offres retenues sur {res['total']}. Digest : {res['digest']}")
        for src, n in res["by_source"].items():
            print(f"  {src} : {n} offres reçues")
        for src, err in res["errors"].items():
            print(f"  source en erreur, {src} : {err}")
        d = res["debug"]
        if res["total"] and not res["retenues"]:
            print(f"  aucune offre n'atteint le score minimum ({d['score_min']}). Meilleurs scores : {d['meilleurs_scores']}")
        if not d["profil_trouve"]:
            print("  profil Postulo introuvable : le classement n'utilise que tes mots-clés (fais l'onboarding avec Claude).")
    if args.debug:
        print(json.dumps(res["debug"], ensure_ascii=False, indent=2))
    return 0 if res["by_source"] or not res["errors"] else 1


def cmd_show(args) -> int:
    latest = Path(C.load()["workspace"]) / ".data" / "veille" / "latest.json"
    if not latest.exists():
        print("Aucune veille pour l'instant : lance postulo-veille run")
        return 1
    d = json.loads(latest.read_text(encoding="utf-8"))
    print(f"Veille du {d['date']}")
    for o in d["offres"]:
        print(f"{o['numero']:>2}. [{o['score']:>3}] {o['title']} - {o['company']} ({o['location']})")
        print(f"      {'; '.join(o['reasons'])}")
    return 0


def cmd_schedule(args) -> int:
    if args.action == "install":
        print(schedule.install(args.time, dry_run=args.dry_run))
    else:
        print(schedule.remove())
    return 0


def cmd_config(args) -> int:
    print(json.dumps(C.load(), ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="postulo-veille", description="Veille quotidienne d'offres pour Postulo")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init", help="configurer la veille")
    s.add_argument("--workspace")
    s.set_defaults(func=cmd_init)
    s = sub.add_parser("run", help="lancer une veille maintenant")
    s.add_argument("--quiet", action="store_true")
    s.add_argument("--debug", action="store_true", help="afficher le détail (sources, scores, recherche)")
    s.set_defaults(func=cmd_run)
    sub.add_parser("show", help="afficher la dernière veille").set_defaults(func=cmd_show)
    s = sub.add_parser("secrets", help="enregistrer un jeton ou des identifiants (saisie masquée)")
    s.add_argument("which", choices=["lba", "france-travail"])
    s.set_defaults(func=cmd_secrets)
    s = sub.add_parser("schedule", help="programmer la veille chaque jour")
    s.add_argument("action", choices=["install", "remove"])
    s.add_argument("--time", default="08:30")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_schedule)
    sub.add_parser("config", help="afficher la configuration").set_defaults(func=cmd_config)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, RuntimeError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2
