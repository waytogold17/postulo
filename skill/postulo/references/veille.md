# Veille quotidienne

Le module `postulo-veille` (installé à part) cherche chaque jour des offres, les classe par rapport au profil sans IA, et écrit un digest. `postulo_veille_lire` le lit.

## Quand l'utiliser
- L'utilisateur demande « mes offres du jour », « la veille », « qu'est-ce qu'il y a de nouveau ».
- Il parle d'une offre par son numéro : « prépare l'offre n°3 ».

## Comment présenter la liste
Un tableau court : numéro, score, intitulé, entreprise, lieu, et la raison principale. Signale les offres « déjà vues ». Propose ensuite d'analyser les 2 ou 3 meilleures.

Le score est un classement par mots-clés, pas un avis : il peut se tromper. Ton analyse du match (references/analyse-offre.md) reste la référence avant d'écrire.

## Préparer un dossier depuis la veille
1. `postulo_veille_lire` avec `numero` pour avoir l'offre complète.
2. Si la description est tronquée ou vide, propose d'ouvrir le lien (`postulo_offre_lire_lien`) : c'est un lien venant d'une source de la veille, donc demande d'abord à l'utilisateur s'il veut que tu l'ouvres.
3. Puis le déroulé normal : analyse, questions, documents, `postulo_dossier_generer` avec `lien_offre`.

## Si aucune veille n'existe
Explique en deux phrases ce qu'elle fait et renvoie vers la section « Veille quotidienne » du README. Ne propose jamais de lancer toi-même une collecte automatique de sites d'offres.

## Réglages
Ils se font en terminal : `postulo-veille init` (métiers, départements, contrat, sources), `postulo-veille secrets lba`, `postulo-veille schedule install`. Ne demande jamais de jeton ou d'identifiant dans la conversation.
