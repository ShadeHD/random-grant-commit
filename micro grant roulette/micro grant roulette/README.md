# Micro-Grant Roulette (Flask)

A fairness-constrained randomized micro-grant allocator with reproducible audit trails. Proposals are submitted with categories, regions, and scores. Draws allocate a fixed number of awards using a deterministic seed and constraints like category quotas, regional caps, and applicant caps. The audit endpoint produces a transparent JSON with the seed, constraints, and reasons.

## Why this is resume-worthy
- Deterministic randomness with auditable seeds
- Fairness constraints (quotas and caps) applied in a transparent, reproducible process
- Clean Flask architecture: app factory, SQLAlchemy models, services, blueprints, Jinja UI
- Easy to deploy (SQLite by default, supports DATABASE_URL)

## Setup
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:FLASK_APP = "run.py"  # Windows PowerShell
python run.py
```
Open http://localhost:5000

## Usage
1. Add proposals with title, applicant, category, region, and score
2. Go to New Draw, set awards and optional quotas/caps
3. Run draw → view winners and audit JSON

## Environment variables
- SECRET_KEY
- DATABASE_URL (optional, defaults to SQLite)
- SEED_SALT (optional, strengthens seed determinism)

## Project layout
```
app/
  __init__.py
  models.py
  allocation.py
  routes.py
  templates/
    base.html
    index.html
    proposals.html
    draw.html
    results.html
config.py
run.py
requirements.txt
README.md
```
