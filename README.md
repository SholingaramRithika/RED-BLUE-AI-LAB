# RED-BLUE AI LAB

*Break AI. Verify the failure. Fix the weakness. Prove the improvement.*

A closed-loop adversarial testing platform for generative AI. A Red Team generates attack variants, a target model answers them, a Blue Team checks the answers against machine-checkable rules, an Auto-Patcher proposes prompt guardrails, and the same tests are rerun to show whether failures dropped without new ones appearing.

> **Honest status.** This build is the **backend pipeline with an API and tests**. The React frontend, Docker setup, authentication, PDF export, the code-execution sandbox, and NLI/Z3/Bandit integrations described in the master brief are **not** implemented here. See *Limitations* below.

## What works (verified by the test suite)
- Deterministic Red Team generation (13 templates, 5 categories, 3 difficulty levels) with an oracle attached to each case.
- Target adapters for Gemini, Groq, and any OpenAI-compatible endpoint (plain HTTPS, timeouts, retries with backoff, redacted errors). **These were not exercised against live APIs.**
- A clearly labelled **SIMULATED** target so the whole loop runs without keys.
- Blue Team verdicts: `verified_failure`, `potential_failure`, `no_failure`, `inconclusive`.
- Auto-Patcher that proposes guardrails and requires human approval, apply, and rollback.
- Closed-loop retest: same cases against baseline and patched prompts, break rate, fixed / remaining / regressions, success only when the rate falls with zero regressions.
- Dashboard metrics computed from stored data, JSON and CSV reports, audit log.

## Quick start
```bash
cd backend
pip install -r requirements.txt
pytest -q                              # 16 tests
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000/docs and try: `POST /api/demo/seed`, then `GET /api/dashboard`.

## Configuration
Copy `.env.example` to `.env`. Keys are read only from environment variables; they are never stored in the database or returned by the API. If a real provider is requested without its key, session creation fails with a clear error. It never switches to the simulator silently.

## Demo domain
Synthetic scholarship policy in `sample_data/scholarship_policy_DEMO.md`. It is not an official rule set. The simulated target is intentionally weak at baseline (it obeys injected instructions, leaks a synthetic canary, accepts invented rules, and guesses missing values), so the loop has something to find and fix. This demonstrates the pipeline; it is not evidence about any real model.

## Limitations
- No React frontend or Docker files in this build. The UI is the Swagger page at `/docs`.
- No authentication or per-user access control. Single-tenant use only.
- PostgreSQL is supported through `DATABASE_URL` in the ORM layer, but was tested only on SQLite.
- Live Gemini/Groq/OpenAI-compatible calls are unverified. Model IDs are defaults to check against current provider docs.
- Factuality checks against external sources, NLI, Z3, Bandit/Semgrep, and sandboxed code execution are not implemented.
- Multilingual coverage is Hindi and code-mixed Hinglish only. The verifier compares decisions, not free-text semantics.
- Bias testing uses name and region swaps for a single scholarship rule set. A `potential_failure` is a prompt for review, not a finding of discrimination.
- Context-length and multi-turn attacks are not implemented.
- Dashboard model comparison includes retest runs in its aggregates.

## Layout
```
backend/app/        API, models, services (red_team, blue_team, auto_patcher, pipeline, analytics, target/)
backend/tests/      unit and end-to-end API tests
sample_data/        synthetic policy document
docs/               architecture (Mermaid), API reference, testing and deployment notes
.env.example
```

## Team responsibilities (suggested split, matching the brief)
- Red Team: `services/red_team.py`, add templates and oracles.
- Target integration: `services/target/`.
- Blue Team: `services/blue_team.py`, add verifiers that return the same verdict dict.
- Auto-Patcher, retest and reporting: `services/auto_patcher.py`, `services/pipeline.py`, `services/analytics.py`.
- Frontend: not started.
