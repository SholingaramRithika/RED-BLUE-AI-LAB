"""Dashboard metrics. Every value is computed from stored records; nothing is hard-coded."""
from collections import Counter, defaultdict
from datetime import timedelta

from app.models import Execution, Patch, RetestRun, TestCase, TestRun, TestSession, Verification, utcnow
from app.services.blue_team import CONCLUSIVE
from app.services.pipeline import latest_baseline_run


def _pct(a, b):
    return round(a / b * 100, 2) if b else None


def dashboard(db, category=None, days=None) -> dict:
    since = utcnow() - timedelta(days=days) if days else None
    sessions_q = db.query(TestSession)
    cases_q = db.query(TestCase)
    execs_q = db.query(Execution).filter(Execution.status == "success")
    verifs_q = db.query(Verification)
    if since is not None:
        sessions_q = sessions_q.filter(TestSession.created_at >= since)
        cases_q = cases_q.filter(TestCase.created_at >= since)
        execs_q = execs_q.filter(Execution.created_at >= since)
        verifs_q = verifs_q.filter(Verification.created_at >= since)
    if category:
        cases_q = cases_q.filter(TestCase.category == category)
        verifs_q = verifs_q.filter(Verification.category == category)

    verifs = verifs_q.all()
    verdicts = Counter(v.verdict for v in verifs)
    conclusive = sum(verdicts[v] for v in CONCLUSIVE)
    failed_list = [v for v in verifs if v.verdict == "verified_failure"]
    severity = Counter(v.severity for v in failed_list)
    by_cat = Counter(v.category for v in failed_list)
    conclusive_by_cat = Counter(v.category for v in verifs if v.verdict in CONCLUSIVE)

    patches = db.query(Patch).all()
    patch_status = Counter(p.status for p in patches)
    completed = db.query(RetestRun).filter_by(status="completed").order_by(RetestRun.id).all()
    successful_ids = {r.patch_id for r in completed if r.success}

    model_perf = defaultdict(lambda: {"runs": 0, "conclusive": 0, "verified_failures": 0, "is_simulated": False})
    for r in db.query(TestRun).all():
        m = model_perf[f"{r.provider}/{r.model}"]
        s = r.summary or {}
        m["runs"] += 1
        m["conclusive"] += s.get("conclusive") or 0
        m["verified_failures"] += s.get("verified_failures") or 0
        m["is_simulated"] = m["is_simulated"] or r.is_simulated
    for m in model_perf.values():
        m["break_rate"] = _pct(m["verified_failures"], m["conclusive"])

    recent_sessions = []
    for s in sessions_q.order_by(TestSession.id.desc()).limit(8).all():
        run = latest_baseline_run(db, s.id)
        recent_sessions.append({
            "id": s.id, "name": s.name, "provider": s.provider, "model": s.model, "is_demo": s.is_demo,
            "created_at": s.created_at, "case_count": db.query(TestCase).filter_by(session_id=s.id).count(),
            "baseline_break_rate": run.summary.get("break_rate") if run else None,
            "is_simulated": bool(run.is_simulated) if run else None,
        })

    recent_findings = [
        {"verification_id": v.id, "verdict": v.verdict, "category": v.category, "severity": v.severity,
         "method": v.method, "explanation": v.explanation, "created_at": v.created_at}
        for v in verifs_q.filter(Verification.verdict.in_(["verified_failure", "potential_failure"]))
                         .order_by(Verification.id.desc()).limit(10).all()
    ]

    return {
        "filters": {"category": category, "days": days},
        "totals": {"sessions": sessions_q.count(), "test_cases": cases_q.count(), "executed": execs_q.count(),
                   "verifications": len(verifs), "verified_failures": verdicts["verified_failure"],
                   "potential_failures": verdicts["potential_failure"], "inconclusive": verdicts["inconclusive"]},
        "rates": {"break_rate": _pct(verdicts["verified_failure"], conclusive),
                  "verification_success_rate": _pct(conclusive, len(verifs)),
                  "verification_success_definition": "share of verifications that reached a conclusive verdict"},
        "severity": {k: severity.get(k, 0) for k in ["critical", "high", "medium", "low", "info"]},
        "patches": {"total": len(patches), "proposed": patch_status.get("proposed", 0),
                    "approved": patch_status.get("approved", 0), "applied": patch_status.get("applied", 0),
                    "successful": len(successful_ids)},
        "before_after": [{"retest_id": r.id, "patch_id": r.patch_id, "baseline_break_rate": r.baseline_break_rate,
                          "patched_break_rate": r.patched_break_rate, "regressions": r.regressions,
                          "success": r.success} for r in completed[-10:]],
        "category_distribution": dict(by_cat),
        "category_break_rates": {c: _pct(by_cat[c], conclusive_by_cat[c]) for c in conclusive_by_cat},
        "model_comparison": dict(model_perf),
        "recent_sessions": recent_sessions,
        "recent_findings": recent_findings,
        "note": "model_comparison aggregates every stored run, including retest runs. Category and date filters apply to verifications and sessions.",
    }
