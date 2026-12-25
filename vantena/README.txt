Vantena (వంతెన, Telugu for "bridge") - Duolingo for Indian languages, one Indian language to another.
Speaking and listening first, script later. See problem statement in repo notes.

Run:
  pip install -r requirements.txt
  cp .env.example .env   # put SARVAM_API_KEY in .env, never commit it
  uvicorn app:app --reload
  open http://localhost:8000
