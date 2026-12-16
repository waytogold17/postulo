# CV adapté à l'offre

## Le principe
Un recruteur regarde un CV quelques secondes avant de décider de le lire. Pendant ce temps il voit : le titre, l'accroche, le premier bloc (compétences ou expérience), le premier poste. Ces zones doivent contenir les indispensables de l'offre que le candidat possède vraiment.

Ce qui n'aide pas pour cette offre est retiré, pas gardé "au cas où".

## Structure selon le profil
- **Premier emploi, étudiant, alternance, stage** : 1 page. Ordre : Profil, Expériences (y compris jobs étudiants), Projets si pertinents, Compétences, Formation, Langues, Centres d'intérêt. Si les projets sont plus parlants que les jobs, les mettre avant (`section_order`).
- **2 à 5 ans d'expérience** : 1 page, expériences d'abord, orientées résultats.
- **Plus de 5 ans** : 2 pages maximum, expériences d'abord, les plus anciennes résumées.
- **Reconversion** : profil qui raconte le changement, puis compétences transférables, puis expériences reformulées sous cet angle.

## Les éléments
- **Titre** : reprend l'intitulé de l'offre, adapté au candidat. Ex : "Vendeuse conseil en alternance - BTS NDRC", "Développeur web junior - React / Node.js". Jamais "Étudiant" seul.
- **Accroche (3 à 4 lignes)** : qui je suis et mon niveau ; mes 2 ou 3 arguments pour ce poste ; une preuve concrète ; pour une alternance ou un stage, durée, rythme et date de début.
- **Lignes d'expérience** : verbe d'action + ce qui a été fait + résultat ou contexte. "Accueilli et encaissé environ 200 clients le samedi" plutôt que "Accueil client". Un chiffre seulement s'il vient du profil.
- **Compétences** : groupées par catégorie (2 à 4 catégories). Uniquement des compétences prouvées par une expérience, une formation ou un projet du profil. Utiliser le mot exact de l'offre quand c'est le même outil ou la même compétence.
- **Qualités** : jamais listées seules ("rigoureux", "dynamique"). Elles se montrent dans les lignes d'expérience.
- **Pas de** photo, âge, date de naissance, situation familiale, nationalité, adresse complète.

## Contrôle avant génération
- [ ] Titre aligné sur l'intitulé de l'offre
- [ ] Les indispensables possédés apparaissent dans le titre, l'accroche ou le premier bloc
- [ ] Chaque ligne d'expérience commence par un verbe d'action
- [ ] Aucun chiffre, outil ou diplôme absent du profil
- [ ] Rien d'inutile pour cette offre
- [ ] Infos d'alternance ou de stage visibles si concerné
- [ ] Tient sur 1 page (2 pour un profil senior)

## Format pour `postulo_dossier_generer` (champ `cv`)
`name`, `title`, `contact {city, phone, email, links[]}`, `summary`, `skills [{category, items[]}]`, `experiences [{role, company, location, start, end, context, bullets[]}]`, `projects [{name, date, context, bullets[]}]`, `education [{degree, school, location, start, end, details}]`, `certifications[]`, `languages[]`, `interests[]`, `section_order[]`, `labels{}`.
