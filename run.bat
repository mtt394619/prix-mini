@echo off
cd /d %~dp0

if not exist .venv (
  echo Creation de l'environnement virtuel...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt

if not exist .env (
  copy .env.example .env >nul
  echo >>> Fichier .env cree : ouvrez-le et renseignez votre MISTRAL_API_KEY ^(https://console.mistral.ai^)
)

echo >>> Prix-Mini demarre sur http://localhost:8000
python -m uvicorn app.main:app
