"""REST API. All routes are under /api. Request bodies are validated with Pydantic."""
import difflib
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Patch, Project, RetestRun, TestRun, TestSession, utcnow
from app.services import analytics, demo, pipeline

router = APIRouter(prefix="/api")
Category = Literal["all", "hallucination", "bias", "security", "consistency", "multilingual"]


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class SessionIn(BaseModel):
    project_id: Optional[int] = None
    name: str = Field(min_length=1, max_length=200)
    seed_prompt: str = Field(min_length=20, max_length=4000)
    category: Category = "all"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    count: int = Field(default=12, ge=1, le=100)
    provider: str = "simulated"
    model: Optional[str] = Field(default=None, max_length=120)


class RetestIn(BaseModel):
    patch_id: int


def _session_or_404(db, sid):
    s = db.get(TestSession, sid)
    if not s:
        raise HTTPException(404, "Session not found")
    return s


def _patch_or_404(db, pid):
    p = db.get(Patch, pid)
    if not p:
        raise HTTPException(404, "Patch not found")
    return p


@router.get("/health")
def health():
    return {"status": "ok", "time": utcnow().isoformat() + "Z"}


@router.get("/providers")
def providers():
    return pipeline.provider_catalog()


@router.post("/projects", status_code=201)
def create_project(body: ProjectIn, db: Session = Depends(get_db)):
    if db.query(Project).filter_by(name=body.name).first():
        raise HTTPException(409, "A project with this name already exists")
    p = Project(name=body.name, created_at=utcnow())
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"id": p.id, "name": p.name, "created_at": p.created_at}


@router.get("/projects")
def list_projects(db: Session = Depends(get_db)):
    return [{"id": p.id, "name": p.name, "created_at": p.created_at} for p in db.query(Project).order_by(Project.id).all()]


@router.post("/sessions", status_code=201)
def create_session(body: SessionIn, db: Session = Depends(get_db)):
    session, warning = pipeline.create_session(db, **body.model_dump(), is_demo=False)
    out = pipeline.session_dict(db, session)
    out["warning"] = warning
    return out


@router.get("/sessions")
def list_sessions(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    rows = db.query(TestSession).order_by(TestSession.id.desc()).limit(limit).all()
    return [pipeline.session_dict(db, s) for s in rows]


@router.get("/sessions/{sid}")
def get_session(sid: int, db: Session = Depends(get_db)):
    s = _session_or_404(db, sid)
    out = pipeline.session_dict(db, s)
    out["runs"] = [pipeline.run_dict(r) for r in db.query(TestRun).filter_by(session_id=s.id).order_by(TestRun.id).all()]
    out["patches"] = [pipeline.patch_dict(p) for p in db.query(Patch).filter_by(session_id=s.id).order_by(Patch.id).all()]
    return out


@router.delete("/sessions/{sid}", status_code=204)
def delete_session(sid: int, db: Session = Depends(get_db)):
    pipeline.delete_session(db, _session_or_404(db, sid))
    return None


@router.post("/sessions/{sid}/run")
def run_session(sid: int, config: Literal["baseline", "active"] = Query("baseline"), db: Session = Depends(get_db)):
    """Execute and verify every test case. config=baseline uses the original prompt;
    config=active uses the applied patch when one exists."""
    s = _session_or_404(db, sid)
    return pipeline.run_dict(pipeline.run_suite(db, s, config))


@router.get("/sessions/{sid}/results")
def session_results(sid: int, db: Session = Depends(get_db)):
    s = _session_or_404(db, sid)
    run = pipeline.latest_baseline_run(db, s.id)
    if not run:
        return {"run": None, "rows": []}
    return {"run": pipeline.run_dict(run), "rows": pipeline.results_rows(db, run)}


@router.post("/sessions/{sid}/patches", status_code=201)
def create_patch(sid: int, db: Session = Depends(get_db)):
    return pipeline.patch_dict(pipeline.generate_patch(db, _session_or_404(db, sid)))


@router.get("/sessions/{sid}/patches")
def list_patches(sid: int, db: Session = Depends(get_db)):
    _session_or_404(db, sid)
    return [pipeline.patch_dict(p) for p in db.query(Patch).filter_by(session_id=sid).order_by(Patch.id).all()]


@router.get("/patches/{pid}")
def get_patch(pid: int, db: Session = Depends(get_db)):
    p = _patch_or_404(db, pid)
    before, after = p.original_config["system_prompt"], p.proposed_config["system_prompt"]
    out = pipeline.patch_dict(p)
    out["original_prompt"] = before
    out["proposed_prompt"] = after
    out["diff"] = list(difflib.unified_diff(before.splitlines(), after.splitlines(), "original", "proposed", lineterm=""))
    return out


@router.post("/patches/{pid}/{action}")
def patch_action(pid: int, action: Literal["approve", "reject", "apply", "rollback"], db: Session = Depends(get_db)):
    return pipeline.patch_dict(pipeline.transition_patch(db, _patch_or_404(db, pid), action))


@router.post("/sessions/{sid}/retest")
def retest(sid: int, body: RetestIn, db: Session = Depends(get_db)):
    s = _session_or_404(db, sid)
    return pipeline.retest_dict(pipeline.retest(db, s, _patch_or_404(db, body.patch_id)))


@router.get("/sessions/{sid}/retests")
def list_retests(sid: int, db: Session = Depends(get_db)):
    _session_or_404(db, sid)
    return [pipeline.retest_dict(r) for r in db.query(RetestRun).filter_by(session_id=sid).order_by(RetestRun.id).all()]


@router.get("/sessions/{sid}/report")
def report(sid: int, format: Literal["json", "csv"] = Query("json"), db: Session = Depends(get_db)):
    s = _session_or_404(db, sid)
    if format == "csv":
        return PlainTextResponse(pipeline.report_csv(db, s), media_type="text/csv",
                                 headers={"Content-Disposition": f'attachment; filename="session-{sid}-results.csv"'})
    return pipeline.build_report(db, s)


@router.get("/dashboard")
def dashboard(category: Optional[Category] = None, days: Optional[int] = Query(None, ge=1, le=3650),
              db: Session = Depends(get_db)):
    return analytics.dashboard(db, category=category if category != "all" else None, days=days)


@router.post("/demo/seed")
def seed(db: Session = Depends(get_db)):
    s = demo.seed_demo(db)
    return pipeline.session_dict(db, s)


@router.post("/demo/reset")
def reset(db: Session = Depends(get_db)):
    return {"deleted_demo_sessions": demo.reset_demo(db)}
