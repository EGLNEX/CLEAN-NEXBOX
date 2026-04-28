# research/ — Intel indirect sur les cibles

**Ce que c'est** : du contenu verbatim publié *par* les copywriters cibles **en dehors** de la FB Ads Library (LinkedIn, sites perso, podcasts, témoignages publics, etc.), récolté via Google Search depuis l'environnement Claude où facebook.com est bloqué au niveau réseau.

**Ce que ce n'est PAS** : la transcription de leurs ads FB. Ça, c'est le job du scraper (`ads_scraper/`) qui tourne via GitHub Actions ou en local.

**Pourquoi c'est utile quand même** : la voix marketing d'un copywriter est cohérente entre ses ads, ses posts LinkedIn et son YouTube. Les hooks, formules de promesse et mécaniques de copywriting publiés sur LinkedIn sont souvent les mêmes que ceux testés dans leurs Meta Ads. Ces fiches servent de point de départ ; les vrais transcripts d'ads tomberont dans `data/reports/<slug>/` après exécution du workflow.

Chaque datapoint cite sa source (URL) — pas d'invention.

## Contenu

- `corentin-cailleau.md` — Founder Play For Free / CAILLEAU EDUCATION
- `theo-rossi.md` — CEO L'Académie™ / Le Copywriter™
- `copyhouse-copycamp.md` — Charles Baras / CopyHouse / CopyCamp

## Suivant

Quand le workflow GH Actions a tourné au moins une fois, regarde `data/reports/<slug>/_index.md` pour le contenu réel des ads FB.
