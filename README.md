# 🏷️ Prix-Mini

App web qui affiche, pour chaque objet recherché, **les offres les moins chères en neuf et en occasion** trouvées sur le web (eBay, Leboncoin, Amazon…), et qui suit les prix dans le temps pour prévenir en cas de baisse.

## Fonctionnalités

- **Recherche** : tapez un objet, l'app interroge l'API Mistral avec l'outil de recherche web intégré et extrait les meilleures offres en JSON (titre, prix, site, lien vers l'annonce).
- **Deux listes triées par prix** : ✨ Neuf et ♻️ Occasion.
- **Objets suivis** : suivez un objet en un clic depuis les résultats.
- **Historique des prix** : chaque vérification enregistre le meilleur prix neuf et le meilleur prix d'occasion.
- **Alertes** : un planificateur intégré vérifie périodiquement les objets suivis et crée une alerte sur le tableau de bord quand le meilleur prix baisse d'au moins 0,5 %.

## Installation

Python 3.10+ requis.

### Lancement en une commande

- **Linux / macOS** : `bash run.sh`
- **Windows** : double-cliquez sur `run.bat` (ou `run.bat` dans un terminal)

Le script crée l'environnement virtuel, installe les dépendances, crée `.env` s'il manque, puis démarre le serveur.

### Manuellement

```bash
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # puis renseignez votre MISTRAL_API_KEY
python -m uvicorn app.main:app
```

Puis ouvrez [http://localhost:8000](http://localhost:8000).

La clé API est disponible sur [console.mistral.ai](https://console.mistral.ai). Elle n'est jamais commitée : `.env` est ignoré par git.

## Configuration (`.env`)

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `MISTRAL_API_KEY` | — | Clé API Mistral (obligatoire pour chercher) |
| `MISTRAL_MODEL` | `mistral-medium-latest` | Modèle utilisé pour la recherche |
| `CHECK_INTERVAL_HOURS` | `24` | Fréquence des vérifications d'alertes |
| `DB_PATH` | `prix_mini.db` | Fichier de la base SQLite |

## Structure

```
app/
├── main.py        # Routes FastAPI
├── config.py      # Configuration (.env)
├── db.py          # SQLite : recherches, offres, objets, historique, alertes
├── search.py      # API Conversations Mistral + outil web_search → offres en JSON
├── scheduler.py   # Vérification périodique des objets suivis (APScheduler)
├── templates/     # Interface (Jinja2)
└── static/        # Styles
```

## Limites connues

- Les résultats dépendent de la recherche web : ils sont « au mieux » et non garantis en temps réel. Vérifiez toujours l'annonce avant d'acheter.
- Certains sites (Leboncoin notamment) restreignent fortement l'accès automatisé : les annonces correspondantes peuvent manquer.
- Le coût API dépend du nombre de recherches et de vérifications planifiées ; `CHECK_INTERVAL_HOURS` permet de l'ajuster.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```
