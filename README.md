# ads-scraper — Meta Ads Library → JSON + transcripts + Markdown

Scrape la Meta Ads Library (Facebook/Instagram), télécharge les créas, transcris les vidéos avec Whisper, et range tout au propre sous `data/reports/<slug>/`.

Ciblé pour analyser les ads des copywriters FR (Corentin Cailleau, Théo Rossi/L'Académie, Copycamp, etc.) mais marche pour n'importe quel annonceur.

---

## Pourquoi pas l'API officielle ?

L'API Meta Ad Library officielle ne donne accès qu'aux **ads politiques/sociales en UE**, pas aux ads commerciales. Pour les ads de copywriters, il faut passer par l'interface web publique.

## Comment ça marche

1. **Playwright** ouvre une vraie page Chromium sur `facebook.com/ads/library/?...`
2. Un listener `response` attrape **toutes** les réponses `/api/graphql/`, JSON-parse, et walk récursivement à la recherche de noeuds avec un `ad_archive_id` + un `snapshot` (forme stable de Meta depuis 2020).
3. Auto-scroll jusqu'à 4 scrolls consécutifs sans nouvel ad → fin du feed.
4. Dump : `data/raw/<slug>/ads.jsonl`.
5. Pour chaque ad : download des `*.fbcdn.net` videos/images (CDN signé qui expire vite, donc immédiat).
6. **faster-whisper** transcrit chaque vidéo (FR par défaut).
7. **Reporter** génère un Markdown lisible par ad + un index par cible.

> Pourquoi cette archi est robuste : on **n'utilise aucun selector CSS**, qui changent tous les mois sur FB. On n'utilise pas non plus de `doc_id` GraphQL fixe (Meta les renomme). On filtre la **forme** des données, pas leur emballage.

---

## Mode autonome — GitHub Actions (recommandé)

Le scraper est livré avec un workflow GH Actions (`.github/workflows/scrape.yml`) qui tourne sur l'infra GitHub (réseau ouvert, FB joignable). Une fois activé, il :

1. Tourne **manuellement** depuis l'onglet *Actions* (`Run workflow`) ou **automatiquement** chaque lundi 6h UTC.
2. Exécute `scrape → download → transcribe → report` sur les cibles de `targets.example.yaml`.
3. **Commit les résultats** dans une branche orpheline `data` du repo (rapports + transcripts + JSONL — pas les médias bruts, trop lourds).
4. Garde aussi le `data/` complet en **artifact** pendant 30 jours (téléchargeable depuis l'onglet Run).

Pour activer :

```bash
# 1. Le workflow est déjà dans le repo. Il suffit que les Actions soient activées
#    sur le repo (Settings → Actions → "Allow all actions").
# 2. Lance la première fois manuellement :
#    Onglet Actions → "Scrape Ads Library" → Run workflow → choisir `whisper_model`.
# 3. Récupère ensuite les rapports :
git fetch origin data
git checkout data
ls reports/
```

Le workflow accepte deux inputs :
- `whisper_model` : `tiny` / `base` / `small` (défaut) / `medium`
- `skip_transcribe` : bool, sauter la transcription pour un run rapide texte-seulement

---

## Setup local (alternatif)

```bash
git clone https://github.com/eglnex/clean-nexbox.git
cd clean-nexbox
git checkout claude/activation-nexus-82ihW

python3 -m venv .venv && source .venv/bin/activate
pip install -e .
playwright install chromium
```

Si tu veux la transcription :

```bash
# faster-whisper a besoin de ctranslate2 — sur Linux x86_64 c'est ok par défaut.
# Sur macOS Apple Silicon, vise un compute_type compatible ARM (ex: int8).
pip install faster-whisper
```

Pour télécharger les vidéos sans souci sur certains environnements, installer `ffmpeg` n'est pas nécessaire (la vidéo arrive déjà en MP4 depuis le CDN). Whisper-CTranslate2 le gère seul.

---

## Configurer les cibles

```bash
cp targets.example.yaml targets.yaml
# édite targets.yaml — ajoute des annonceurs, change le pays, etc.
```

Format :

```yaml
defaults:
  country: FR
  active_status: all
  max_scrolls: 50

targets:
  - slug: corentin-cailleau
    label: "Corentin Cailleau"
    page_id: "61573893356006"   # plus fiable que la query si tu l'as
    query: "Corentin Cailleau"  # fallback si page_id vide
```

**Trouver un page_id** : ouvre la fiche FB de l'annonceur, "Voir le code source", cherche `"pageID":"..."`. Ou bien laisse `page_id: ""` et le scraper utilisera le `query` (moins précis : peut ramener des homonymes).

---

## Utilisation

Pipeline complet :

```bash
ads-scraper run                       # scrape + download + transcribe + report
```

Étapes une par une (utile pour debug ou re-run partiel) :

```bash
ads-scraper scrape                    # data/raw/<slug>/ads.jsonl
ads-scraper download                  # data/media/<slug>/<id>/{video_*,image_*}
ads-scraper transcribe --model small  # data/transcripts/<slug>/<id>.json
ads-scraper report                    # data/reports/<slug>/<id>.md + _index.md
```

Voir la fenêtre du browser (utile pour valider une cible) :

```bash
ads-scraper scrape --headed
```

Modèles Whisper conseillés :
- `tiny` (39 MB) — brouillon ultra-rapide, ok pour des hooks courts
- `small` (244 MB) — défaut, bon compromis FR
- `medium` (769 MB) — meilleure qualité FR sans GPU démesuré
- `large-v3` (1.5 GB) — qualité max, GPU recommandé

---

## Sortie

```
data/
├── raw/
│   └── corentin-cailleau/ads.jsonl              # 1 ad par ligne (donnée brute)
├── media/
│   └── corentin-cailleau/<library_id>/
│       ├── video_0.mp4
│       └── image_0.jpg
├── transcripts/
│   └── corentin-cailleau/<library_id>.json      # text + segments timestampés
└── reports/
    └── corentin-cailleau/
        ├── _index.md                            # tableau de bord par cible
        └── <library_id>.md                      # 1 fiche par ad, prête à lire
```

Chaque `<library_id>.md` contient : metadata (dates, plateformes, pays, CTA), primary text, headline/description, URLs des médias, et la transcription Whisper en bloc + segments timestampés.

---

## Limites & honnêteté

- **ToS Meta** : le scraping va contre les ToS Meta. Légal selon les juridictions (la Cour suprême US a tranché en faveur du scraping de données publiques avec hiQ vs. LinkedIn), mais Meta peut blacklister ton IP. Pour scraper en volume : passer par un proxy résidentiel.
- **Rate limit** : pas de bloquage agressif sur le Ad Library, mais évite > 1 cible / 5 sec en parallèle.
- **Drift** : si Meta change la forme du noeud d'ad lui-même (rare), il faudra patcher `ads_scraper/extractor.py`. Les tests dans `tests/test_extractor.py` cassent en premier — ça t'avertit.
- **Login** : pas requis pour le Ad Library. Si Meta réintroduit un mur, ajoute `storage_state` au `crawl()` pour réutiliser une session loggée.

---

## Tests

```bash
pip install pytest
pytest tests/ -q
```

5 tests couvrent les variations de forme (snake_case, camelCase, payloads imbriqués, carousels, noise).

---

## research/ — intel indirect collecté par Claude

Comme l'environnement Claude où le projet a été développé bloque `facebook.com` au niveau réseau, j'ai utilisé Google Search pour rassembler tout ce qui est **publié par les copywriters cibles en dehors de FB Ads** (LinkedIn, sites perso, témoignages publics, podcasts). C'est dans `research/`. Chaque datapoint cite sa source — pas d'invention. Ça sert de point de départ avant que le workflow scraper donne les vrais transcripts d'ads.
