# CopyHouse / CopyCamp

> Source: WebSearch via Google. Pas FB Ads. Voir `research/README.md`.

## Identité

| Champ | Valeur |
|---|---|
| Marque | CopyHouse (parent) · CopyCamp (filiale "reconversion") |
| Site CopyHouse | [copy-house.fr](https://www.copy-house.fr/) |
| Site CopyHouse — Mastermind | [copy-house.fr/mastermind](https://www.copy-house.fr/mastermind) |
| Fondateur | **Charles Baras** (ex-Agora Financial, copy chief en 2 ans 1 mois) |
| Page FB candidate (à valider) | inconnu — query keyword `Copy House` ou `CopyCamp` côté FR |
| YouTube indép. avis | [J'ai testé Copy House (Charles Baras) — avis sans filtre](https://www.youtube.com/watch?v=Tn-V8_EZLTI) |

⚠️ Attention : il existe aussi `thecopyhouse.co` (UK) et une page FB `TheCopyHouse` qui n'est **pas** la maison française. Pour le scraper, viser le `page_id` lié à `copy-house.fr` une fois identifié.

## Positionnement (verbatim publics)

- **CopyHouse** : *"Mastermind de copywriting · Rédaction Persuasive & Branding · adressé aux copywriters qui ont déjà des fondations solides et veulent atteindre le top 5% du marché francophone"*
- **CopyCamp** : filiale d'**entrée**, pour reconversion pro. Approche revendiquée :
  - *"Tu apprends à écrire en écrivant, pas en regardant des vidéos pendant des heures."*
  - Programme : emails de vente · pages de capture · ads Facebook/Google · séquences automatisées
- **Domaines couverts (CopyHouse)** :
  - Newsletters
  - Email marketing e-commerce
  - Funnels complets : 5-day challenges · VSL calls · deadline funnels · low-ticket · webinars
  - Ads Meta + YouTube
  - Pages de vente, scripts VSL, ghostwriting

## Crédibilité (verbatim publics)

- Fondateur ex-**Agora Financial** ("largest direct marketing firm in the world")
- Charles Baras devenu copy chief en 2 ans et 1 mois là-bas

## Mécaniques de copy à observer dans leurs Meta Ads

À confirmer/infirmer après scrape :
- Probables hooks autour de **"Agora Financial"** comme proof point
- Différenciation **mastermind élite** vs **bootcamp pratique** selon que c'est CopyHouse ou CopyCamp qui ad-set
- Probable cible duale : copywriters confirmés (CopyHouse) vs reconvertibles (CopyCamp)
- Format d'ads attendu : VSL longues + webinars + 5-day challenges (cf. leurs propres formations sur ces formats)

## Notes / hypothèses pour le scraper

- `targets.example.yaml` a deux entrées : `copycamp` (active par défaut) et `copy-house` (désactivée — active si tu veux capter aussi la maison-mère).
- Si zéro hits sur la query `CopyCamp`, essayer dans cet ordre : `Copy House`, `copyhouse mastermind`, `Charles Baras`.
- Charles Baras lui-même peut faire des ads en son nom propre (à ajouter en cible si pertinent).
