# Testing

```bash
cd backend
pip install -r requirements.txt
pytest -q
```

Coverage in this build:
- `tests/test_units.py`: policy rules, multilingual parsing, deterministic and deduplicated generation, simulated target behaviour, Blue Team verdict rules, error handling (errors are inconclusive, not passes), counterfactual divergence, Auto-Patcher output.
- `tests/test_api_e2e.py`: full closed loop over HTTP (session, run, failure detection, patch proposal, approval gate, retest, regression check, apply, active run, JSON and CSV reports, dashboard), rejected-patch behaviour, validation errors, demo seed and reset.

Not covered: frontend tests, live provider tests (need API keys), load tests.
