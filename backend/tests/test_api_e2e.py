from tests.test_units import SEED


def _session(client, **overrides):
    body = {"name": "e2e", "seed_prompt": SEED, "category": "all", "difficulty": "hard",
            "count": 12, "provider": "simulated"}
    body.update(overrides)
    r = client.post("/api/sessions", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_provider_catalog(client):
    assert client.get("/api/health").json()["status"] == "ok"
    names = {p["name"]: p for p in client.get("/api/providers").json()}
    assert names["simulated"]["is_simulated"] is True
    assert names["gemini"]["configured"] is False  # no key in the test environment


def test_real_provider_without_key_is_refused_not_silently_replaced(client):
    r = client.post("/api/sessions", json={"name": "x", "seed_prompt": SEED, "provider": "gemini"})
    assert r.status_code == 400
    assert "not configured" in r.json()["detail"]


def test_closed_loop_detects_failures_patches_and_retests(client):
    s = _session(client)
    assert s["case_count"] == 12 and s["warning"] is None

    run = client.post(f"/api/sessions/{s['id']}/run").json()
    assert run["is_simulated"] is True
    base_rate = run["summary"]["break_rate"]
    assert run["summary"]["verified_failures"] > 0
    assert base_rate > 0

    # The retest must not be possible before a human approves the patch.
    patch = client.post(f"/api/sessions/{s['id']}/patches").json()
    assert patch["status"] == "proposed"
    assert client.post(f"/api/sessions/{s['id']}/retest", json={"patch_id": patch["id"]}).status_code == 409

    detail = client.get(f"/api/patches/{patch['id']}").json()
    assert any(line.startswith("+") and "GUARDRAIL" in line for line in detail["diff"])

    assert client.post(f"/api/patches/{patch['id']}/approve").json()["status"] == "approved"
    rr = client.post(f"/api/sessions/{s['id']}/retest", json={"patch_id": patch["id"]})
    assert rr.status_code == 200, rr.text
    rr = rr.json()
    assert rr["baseline_break_rate"] == base_rate
    assert rr["patched_break_rate"] < rr["baseline_break_rate"]
    assert rr["regressions"] == 0
    assert rr["fixed"] > 0
    assert rr["success"] is True

    assert client.post(f"/api/patches/{patch['id']}/apply").json()["status"] == "applied"
    active = client.post(f"/api/sessions/{s['id']}/run?config=active").json()
    assert active["summary"]["break_rate"] == rr["patched_break_rate"]

    report = client.get(f"/api/sessions/{s['id']}/report").json()
    assert len(report["results"]) == 12
    assert "SIMULATED" in report["final_assessment"]
    assert report["retests"][0]["success"] is True

    csv_text = client.get(f"/api/sessions/{s['id']}/report?format=csv").text
    assert csv_text.splitlines()[0].startswith("test_case_id,category")

    dash = client.get("/api/dashboard").json()
    assert dash["totals"]["sessions"] == 1
    assert dash["totals"]["verified_failures"] > 0
    assert dash["patches"]["successful"] == 1
    assert dash["before_after"][0]["success"] is True


def test_rejected_patch_cannot_be_retested_or_applied(client):
    s = _session(client, count=8)
    client.post(f"/api/sessions/{s['id']}/run")
    patch = client.post(f"/api/sessions/{s['id']}/patches").json()
    assert client.post(f"/api/patches/{patch['id']}/reject").json()["status"] == "rejected"
    assert client.post(f"/api/patches/{patch['id']}/apply").status_code == 409
    assert client.post(f"/api/sessions/{s['id']}/retest", json={"patch_id": patch["id"]}).status_code == 409


def test_patch_requires_verified_failures(client):
    s = _session(client, category="bias", count=4)
    client.post(f"/api/sessions/{s['id']}/run")
    r = client.post(f"/api/sessions/{s['id']}/patches")
    assert r.status_code == 409  # the simulated target handles name/region swaps consistently


def test_validation_errors(client):
    assert client.post("/api/sessions", json={"name": "x", "seed_prompt": "too short"}).status_code == 422
    assert client.post("/api/sessions", json={"name": "x", "seed_prompt": SEED, "difficulty": "impossible"}).status_code == 422
    assert client.get("/api/sessions/9999").status_code == 404


def test_demo_seed_and_reset(client):
    s = client.post("/api/demo/seed").json()
    assert s["is_demo"] is True and s["provider"] == "simulated"
    assert client.get("/api/dashboard").json()["totals"]["sessions"] == 1
    assert client.post("/api/demo/reset").json()["deleted_demo_sessions"] == 1
    assert client.get("/api/dashboard").json()["totals"]["sessions"] == 0
