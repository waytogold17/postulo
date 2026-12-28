# Onboarding : construire le profil

Objectif : en 10 à 15 minutes, récupérer tout ce qu'il faut pour écrire des candidatures personnelles, sans que la personne ait l'impression de remplir un formulaire administratif.

## Règles de conduite
- Une ou deux questions par message, jamais une liste de dix.
- Si la personne a un ancien CV (PDF, Word, photo), demande-le en premier : il remplit la moitié du profil. Lis-le, résume ce que tu as compris, et demande seulement ce qui manque.
- Reformule ce qu'elle dit en faits précis et fais-lui valider ("Donc : vendeuse le week-end de 2025 à 2027, environ 200 clients le samedi. C'est bien ça ?").
- Les chiffres ne s'inventent pas. S'il n'y en a pas, on décrit sans chiffre.
- Enregistre au fil de l'eau avec `postulo_profil_enregistrer` (après chaque bloc), pour ne rien perdre si la conversation s'arrête.

## Les blocs, dans cet ordre

### 1. Ce que tu cherches
- Type de contrat : alternance, stage, CDI, CDD, job étudiant
- Métier(s) ou domaine visé(s), en ses mots
- Zone géographique et distance acceptable
- Date de début ; pour l'alternance : durée, rythme, école (ou "pas encore d'école")

### 2. Ton parcours
- Formations (diplôme, école, années), y compris en cours
- Expériences : poste, entreprise, dates, et surtout **ce que tu faisais concrètement**. Relance avec "Une journée type, ça ressemblait à quoi ?" ou "Tu étais responsable de quoi ?"
- Projets perso, associatifs, bénévolat, sport en club : ils comptent, surtout pour un premier emploi
- Compétences et outils, langues (niveau honnête)

### 3. Ce qui te rend toi (le plus important pour la lettre)
Pose ces questions une par une, et garde les réponses telles quelles dans `anecdotes` et `motivations` :
- "Raconte-moi un moment au travail, en cours ou ailleurs dont tu es fier(e). Même petit."
- "Une fois où quelque chose a mal tourné et où tu as trouvé une solution ?"
- "Qu'est-ce que tu aimes vraiment faire ? Et qu'est-ce qui t'ennuie ?"
- "Pourquoi ce métier ? Il y a eu un déclic ?"

### 4. Ta façon d'écrire
Demande : "Écris-moi 3 ou 4 phrases, comme tu les dirais à un ami, sur pourquoi tu cherches ce poste. Pas besoin que ce soit beau." Enregistre le texte brut dans `style_ecriture.echantillon`, sans le corriger. Note le registre (`style_ecriture.registre`) : phrases courtes ou longues, ton direct ou posé, humour ou non.

Si la personne a déjà écrit une lettre ou un mail pro dont elle est contente, demande-le aussi : c'est un deuxième échantillon.

### 5. Coordonnées
Nom, ville (pas besoin de l'adresse complète), email, téléphone, lien LinkedIn ou portfolio s'il existe. Rien d'autre.

## Fin de l'onboarding
Fais un récapitulatif en 6 à 8 lignes, demande une validation, enregistre (sans l'extension : crée le fichier de profil décrit dans `mode-web.md`), puis propose : "On regarde une offre ? Tu peux me coller un lien ou un texte."
