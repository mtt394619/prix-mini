#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Création de l'environnement virtuel..."
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo ">>> Fichier .env créé : ouvrez-le et renseignez votre MISTRAL_API_KEY (https://console.mistral.ai)"
fi

echo ">>> Prix-Mini démarre sur http://localhost:8000"
python -m uvicorn app.main:app
