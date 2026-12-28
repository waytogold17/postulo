# Postulo

[![ci](https://github.com/waytogold17/postulo/actions/workflows/ci.yml/badge.svg)](https://github.com/waytogold17/postulo/actions/workflows/ci.yml)

**Un CV adapté, une lettre de motivation qui te ressemble et une fiche pour préparer l'entretien, pour chaque offre.**

Postulo transforme Claude en assistant de candidature. Tu lui racontes ton parcours une seule fois, puis pour chaque offre (CDI, CDD, alternance, stage) il te prépare :

- un **CV** réorganisé pour cette offre, sans rien inventer ;
- une **lettre de motivation** écrite à partir de tes propres anecdotes et de ta façon d'écrire ;
- une **fiche de préparation** : ce qu'il faut savoir, les questions probables, comment parler de tes points faibles, quoi demander au recruteur ;
- un **suivi** de tes candidatures avec rappel de relance.

Tes données restent sur ton ordinateur.

---

## Ce qu'il te faut

Postulo marche partout où il y a Claude, mais pas avec les mêmes fonctions :

| Où tu utilises Claude | Compte | CV, lettre, prépa entretien | Profil gardé d'une fois sur l'autre | Suivi + veille quotidienne |
|---|---|---|---|---|
| **claude.ai** (navigateur) ou appli mobile | Gratuit ou payant | ✅ avec le skill seul | À la main : Claude te donne un fichier de profil à lui renvoyer | ❌ |
| **Claude Desktop** (Windows, Mac) | Gratuit ou payant | ✅ | ✅ automatique | ✅ |
| **Claude Code** (Linux, ou Mac en terminal) | Payant (Pro, Max) ou clé API | ✅ | ✅ automatique | ✅ |

Sur claude.ai, l'extension `.mcpb` ne s'installe pas : n'ajoute que `postulo-skill.zip`. C'est normal que Claude ne trouve pas les « outils Postulo », il travaille alors en mode web.

Avec un **compte gratuit**, compte une à deux candidatures complètes par jour avant d'atteindre la limite de messages.

## Installation (5 minutes)

1. **Télécharge** les deux fichiers de la dernière version dans [Releases](../../releases) :
   `postulo.mcpb` et `postulo-skill.zip`.
2. **Installe l'extension** : double-clique sur `postulo.mcpb`. Claude Desktop s'ouvre, clique sur **Installer**. Choisis le dossier où ranger tes candidatures (par défaut `Documents/Postulo`).
3. **Ajoute le skill** : dans Claude, va dans les réglages, rubrique des skills (Capacités), et importe `postulo-skill.zip`.
4. **Lance-toi** : ouvre une nouvelle conversation et écris *"Je cherche une alternance, aide-moi"* ou *"Voici une offre : ..."*.

## Installation sous Linux

Claude Desktop n'existe pas sous Linux : Postulo s'installe dans **Claude Code**, l'assistant de Claude en terminal. Il faut un abonnement Claude payant (Pro, Max...) ou une clé API.

1. Installe Claude Code et connecte-toi une fois en lançant `claude` (voir [code.claude.com](https://code.claude.com)). Il faut aussi Node.js 18 ou plus et `unzip`.
2. Télécharge **`install.sh`**, **`postulo.mcpb`**, **`postulo-skill.zip`** et **`SHA256SUMS.txt`** depuis la dernière [Release](../../releases), dans un même dossier.
3. Dans ce dossier :
   ```bash
   sha256sum -c SHA256SUMS.txt     # tout doit afficher OK
   bash install.sh                 # ajoute --lba-token pour la recherche d'offres
   ```
4. Lance `claude` et écris *"Je cherche une alternance, aide-moi"*. Accepte les outils Postulo la première fois.

Le script n'utilise jamais `sudo`, vérifie les empreintes avant d'installer, et range tout dans ton dossier personnel. Pour désinstaller : `bash install.sh --uninstall` (tes candidatures sont conservées). Ça marche aussi sur Mac, si tu préfères le terminal à Claude Desktop.

### Optionnel : recherche automatique d'offres d'alternance

Postulo peut chercher des offres via le service public **La bonne alternance**. Il faut un jeton gratuit :
1. Crée un compte sur **[api.apprentissage.beta.gouv.fr](https://api.apprentissage.beta.gouv.fr)** (« Se connecter / S'inscrire »). Attention : ce n'est **pas** le site labonnealternance.apprentissage.beta.gouv.fr, qui est réservé aux recruteurs et aux CFA.
2. Dans ton compte, génère une clé d'API et copie-la.
3. Dans Claude Desktop, ouvre les réglages de l'extension Postulo et colle-le dans *Jeton La bonne alternance*. Sous Linux : `bash install.sh --lba-token`.

Sans jeton, tout le reste fonctionne : tu colles simplement les liens ou les textes des offres que tu trouves.

## Comment ça se passe

1. **Première fois** : Claude te pose quelques questions (ton parcours, ce que tu cherches, un moment dont tu es fier, 3 phrases écrites à ta façon). Si tu as un ancien CV, donne-le, ça va plus vite.
2. **Pour chaque offre** : colle le lien ou le texte. Claude te dit franchement si ça colle, te pose une ou deux questions, te montre la lettre pour que tu valides qu'elle sonne comme toi, puis crée les fichiers Word dans `Documents/Postulo/Candidatures/`.
3. **Relis toujours** avant d'envoyer. Si Claude a écrit quelque chose qui n'est pas dans ton profil (un chiffre, un logiciel), il te le signale et te demande si c'est vrai.
4. Dis-lui quand tu as envoyé une candidature : il te rappellera de relancer.

## Veille quotidienne (optionnelle)

Chaque matin, Postulo peut chercher des offres pour toi, les classer par rapport à ton profil et te préparer une liste de 10 à 20 offres avec, pour chacune, **pourquoi** elle te correspond. Tu demandes ensuite à Claude : *« prépare le dossier pour l'offre n°3 de la veille »*.

- **Sources officielles** : La bonne alternance (jeton gratuit) et France Travail (identifiants gratuits sur [francetravail.io](https://francetravail.io)).
- **Classement sans IA** : métier, compétences, contrat, lieu, fraîcheur. Chaque point est expliqué. Les offres déjà vues passent après les nouvelles.
- **Tout reste chez toi** : dans `Postulo/Veille/` (liste lisible) et `Postulo/.data/veille/`. Les emails et téléphones des recruteurs sont retirés.

Il faut Python 3.10 ou plus, et `pipx` ou `uv`.

- **Linux / Mac en terminal** : `bash install.sh --veille`, puis suis les questions.
- **Windows / Mac avec Claude Desktop** : `pipx install postulo_veille-<version>-py3-none-any.whl` (fichier de la release), puis `postulo-veille init`.

Ensuite : `postulo-veille secrets lba` (et/ou `secrets france-travail`), `postulo-veille run` pour tester, `postulo-veille schedule install` pour l'avoir chaque jour à 8 h 30. `postulo-veille run --debug` détaille ce que chaque source a renvoyé.

#### Identifiants France Travail, pas à pas
1. Sur [francetravail.io](https://francetravail.io), crée un compte, puis *Mon espace > Créer une application*. Pour l'URL demandée, l'adresse de ce dépôt GitHub convient.
2. **Abonne l'application à l'API « Offres d'emploi v2 »**, puis attends qu'elle soit active.
3. Récupère l'**identifiant client** (il commence par `PAR_`) et la **clé secrète**, et saisis-les directement avec `postulo-veille secrets france-travail`, sans les enregistrer dans un fichier.

En cas d'erreur `invalid_client` : France Travail refuse les identifiants (inversés, incomplets, clé régénérée ou application pas encore active). Régénère la clé secrète et ressaisis-la. Une erreur `invalid_scope` signifie que l'abonnement à l'API manque.

### À propos d'Indeed (JobSpy)
Une source Indeed existe en option, désactivée par défaut. Elle passe par la bibliothèque JobSpy et collecte automatiquement des offres, ce que les conditions d'utilisation d'Indeed peuvent interdire. Postulo la bride en dur (Indeed seul, 30 offres par recherche, 3 recherches maximum, 1 passage par jour, aucun proxy, aucune donnée de recruteur conservée). Pour l'activer, il faut l'installer (`pipx inject postulo-veille python-jobspy`) et confirmer dans `postulo-veille init`. Usage strictement personnel : tu en restes responsable. Postulo n'intègre ni LinkedIn, ni Google, ni Glassdoor, et retirera toute source à la demande du site concerné.

## Sécurité : 4 réflexes

1. **Télécharge Postulo uniquement depuis la page [Releases](../../releases) de ce dépôt.** Toute autre source peut être une copie piégée. Les empreintes `SHA256SUMS.txt` permettent de vérifier les fichiers.
2. **Laisse Claude te demander l'autorisation** avant d'ouvrir un lien (ne coche pas "toujours autoriser" pour *Lire une offre depuis un lien*) et vérifie que le lien est bien celui que tu as donné.
3. **Une offre qui demande de l'argent, une pièce d'identité ou un RIB avant l'entretien est une arnaque.** Postulo te le signalera, mais garde l'œil ouvert.
4. Si ton dossier `Documents` est synchronisé (OneDrive, iCloud), ton profil l'est aussi. Choisis un autre dossier à l'installation si tu préfères.

Détails techniques et signalement de failles : [SECURITY.md](SECURITY.md).

## Questions fréquentes

**C'est payant ?** Postulo est gratuit et open source. Il utilise ton compte Claude.

**Mes données partent où ?** Ton profil et tes documents sont stockés dans ton dossier Postulo. Le texte de tes échanges passe par Claude comme n'importe quelle conversation.

**Le site d'offres bloque la lecture du lien.** C'est normal pour certains sites (LinkedIn, Indeed). Copie-colle le texte de l'offre.

**Je veux un PDF.** Ouvre le fichier Word et fais *Fichier > Enregistrer sous > PDF*.

---

## Pour les contributeurs

```
skill/postulo/          Skill (instructions + références)
extension/              Serveur MCP Node.js, empaqueté en .mcpb
scripts/install.sh      Installation pour Claude Code (Linux, Mac)
veille/                 Veille quotidienne (Python, bibliothèque standard uniquement)
  server/index.js       Outils exposés à Claude
  server/lib/           Stockage local, offres, génération Word, contrôle de fidélité
  test/                 Test de bout en bout avec un profil fictif
```

```bash
cd extension
npm install
npm test                      # smoke test stdio
npx @anthropic-ai/mcpb pack . ../dist/postulo.mcpb
```

Les versions sont construites par GitHub Actions à chaque tag `v*`.

Principes non négociables pour toute contribution : ne jamais inventer d'information sur le candidat, garder les données en local, rester compréhensible par quelqu'un qui n'est pas du métier.

## Licence

MIT. Les données de La bonne alternance sont réservées à un usage non commercial.
