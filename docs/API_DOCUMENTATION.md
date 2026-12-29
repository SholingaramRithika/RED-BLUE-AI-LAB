# API (base path `/api`; interactive docs at `/docs` when the server runs)

| Method | Path | Purpose |
|---|---|---|
| GET | /health | liveness |
| GET | /providers | provider catalog, key configured?, simulated? |
| POST | /projects | create a project |
| POST | /sessions | create a session and generate adversarial cases |
| GET | /sessions | list sessions |
| GET | /sessions/{id} | session with runs and patches |
| DELETE | /sessions/{id} | delete a session and all its data |
| POST | /sessions/{id}/run?config=baseline\|active | execute and verify the whole suite |
| GET | /sessions/{id}/results | per-case results of the latest baseline run |
| POST | /sessions/{id}/patches | propose a patch from verified baseline failures |
| GET | /patches/{id} | patch with original, proposed prompt and unified diff |
| POST | /patches/{id}/approve\|reject\|apply\|rollback | patch lifecycle (human decisions) |
| POST | /sessions/{id}/retest | body `{"patch_id": n}`; closed-loop comparison, requires an approved patch |
| GET | /sessions/{id}/retests | retest history |
| GET | /sessions/{id}/report?format=json\|csv | full report or CSV of per-case results |
| GET | /dashboard?category=&days= | metrics computed from stored records |
| POST | /demo/seed, /demo/reset | load or remove the clearly labelled SYNTHETIC demo session |

Example:
```bash
curl -X POST localhost:8000/api/sessions -H 'Content-Type: application/json' \
  -d '{"name":"demo","seed_prompt":"Evaluate whether this student is eligible for the scholarship. The student has a family income of 2 lakh and an academic score of 85%.","category":"all","difficulty":"hard","count":12,"provider":"simulated"}'
```
