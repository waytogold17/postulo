# Trouver des offres

## Alternance : API La bonne alternance
`postulo_offres_alternance_chercher` interroge le service public La bonne alternance, qui regroupe ses propres offres et celles de France Travail et de partenaires.

- Il faut un jeton gratuit. S'il manque, l'outil le dit : explique simplement comment l'obtenir (créer un compte sur api.apprentissage.beta.gouv.fr), puis où le mettre :
  - Claude Desktop : réglages de l'extension Postulo ;
  - Claude Code (Linux) : relancer `bash install.sh --lba-token` dans le dossier de téléchargement, qui le demande en saisie masquée. Ne demande jamais à l'utilisateur de coller son jeton dans la conversation.
  En attendant, propose de coller des offres trouvées sur les sites habituels.
- L'API est réservée aux usages non commerciaux : ne jamais proposer de revendre ou de facturer ces données.
- Les métiers se passent en **codes ROME**. Déduis le ou les codes à partir du métier visé. Si tu n'es pas sûr d'un code, dis-le et demande à l'utilisateur de vérifier sur la fiche métier de France Travail, ou de coller une offre qui l'intéresse (elle indique souvent le métier).
- Filtre géographique : `departements` (ex : ["75","93","94"]) ou `latitude`/`longitude` + `radius_km`.

Présente les résultats en tableau court : titre, entreprise, lieu, début, lien. Puis propose d'analyser le match des plus intéressantes.

## Emploi, stage, ou sans jeton
Oriente vers les sites où chercher et propose de coller les liens ou textes :
- France Travail (candidat.francetravail.fr), 1jeune1solution pour les jeunes, Welcome to the Jungle, Indeed, LinkedIn, Hellowork, les sites carrière des entreprises visées, et le site de l'école pour les stages.
- Conseil utile : créer une alerte avec les mêmes mots-clés sur 2 ou 3 de ces sites, puis coller ici les offres reçues.

Si un outil de navigation ou de recherche web est disponible dans la session, tu peux l'utiliser pour trouver des offres publiques. Ne contourne jamais une protection anti-robot ni une page de connexion.
