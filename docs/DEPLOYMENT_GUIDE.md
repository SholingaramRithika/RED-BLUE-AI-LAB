# Deployment (current state)

Run locally:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                                   # optional; demo works without keys
uvicorn app.main:app --reload --port 8000
```
Then open http://localhost:8000/docs.

Not provided in this build: Dockerfiles, docker-compose, authentication, and a hardened sandbox for executing generated code. Do not expose this service publicly as-is. Before any shared deployment, add authentication, HTTPS, and rate limiting.
