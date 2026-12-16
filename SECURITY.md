# Politique de sécurité

## Signaler une vulnérabilité

Ne publie pas de vulnérabilité dans une issue publique.
Utilise **Security > Report a vulnerability** sur ce dépôt (signalement privé GitHub).
Réponse visée sous 7 jours, correctif ou mesure d'atténuation sous 30 jours selon la gravité.

## Modèle de menace (résumé)

| Menace | Mesure en place | Risque résiduel |
|---|---|---|
| Fausse copie de Postulo contenant un malware | Releases uniquement depuis ce dépôt, empreintes SHA-256, attestation de provenance GitHub | Un utilisateur qui télécharge ailleurs n'est pas protégé |
| Prise de contrôle du dépôt ou de la CI | Actions épinglées par SHA, permissions minimales, Dependabot, CodeQL, audit npm | Compromission du compte mainteneur (2FA obligatoire) |
| Dépendance npm compromise | Lockfile, `npm ci --ignore-scripts`, 3 dépendances directes | Dépendance malveillante non encore détectée |
| Offre piégée (injection de consignes dans le texte) | Contenu externe balisé comme non fiable, règles du skill, outils sans envoi de mail ni écriture hors du dossier Postulo | Un modèle de langage peut toujours être trompé ; l'utilisateur relit avant d'envoyer |
| Exfiltration du profil via un lien | Liens contenant nom, email ou téléphone bloqués ; validation de l'outil par l'utilisateur dans Claude Desktop | Données encodées autrement (contrôle heuristique) |
| SSRF vers le réseau local (box, imprimante, services) | http(s) et ports standards seulement, IP privées et noms locaux refusés, vérification DNS à la connexion, redirections revérifiées | Aucun connu |
| Déni de service par page piégée | Taille, durée, nombre de redirections bornés ; analyse HTML en temps linéaire | Aucun connu |
| Lecture du profil sur l'ordinateur | Fichiers en accès propriétaire seul (macOS/Linux) | Pas de chiffrement ; dossier synchronisé dans le cloud si `Documents` l'est |

## Ce que Postulo ne fait jamais
- Envoyer un email ou une candidature à la place de l'utilisateur.
- Collecter des données : pas de serveur Postulo, pas de télémétrie.
- Demander un numéro de sécurité sociale, une pièce d'identité ou des coordonnées bancaires.
