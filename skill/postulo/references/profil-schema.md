# Format du profil

Objet enregistré par `postulo_profil_enregistrer`. Chaque champ est facultatif ; ne remplir que ce que l'utilisateur a dit. L'enregistrement fusionne clé par clé : pour modifier une liste (expériences par exemple), renvoyer la liste complète.

```json
{
  "identite": {
    "nom": "Prénom Nom",
    "ville": "Ville (département)",
    "email": "...",
    "telephone": "...",
    "liens": ["linkedin.com/in/...", "portfolio..."]
  },
  "recherche": {
    "type_contrat": "alternance | stage | cdi | cdd | job",
    "metiers": ["..."],
    "zone": "...",
    "debut": "...",
    "duree": "...",
    "rythme": "...",
    "ecole": "..."
  },
  "formation": [
    { "diplome": "...", "ecole": "...", "debut": "...", "fin": "...", "details": "..." }
  ],
  "experiences": [
    {
      "poste": "...",
      "entreprise": "...",
      "lieu": "...",
      "debut": "...",
      "fin": "...",
      "faits": ["fait concret dit par l'utilisateur, avec ses chiffres s'il en a donné"]
    }
  ],
  "projets": [
    { "nom": "...", "contexte": "...", "faits": ["..."] }
  ],
  "competences": ["..."],
  "certifications": ["..."],
  "langues": ["Anglais B2"],
  "centres_interet": ["..."],
  "anecdotes": ["récit court, dans les mots de l'utilisateur"],
  "motivations": "...",
  "points_faibles_connus": ["..."],
  "style_ecriture": {
    "echantillon": "texte brut écrit par l'utilisateur, non corrigé",
    "registre": "description courte du style"
  }
}
```

La vérification de fidélité compare le CV et la lettre à ce profil : plus les faits sont précis ici, moins il y aura d'alertes.
