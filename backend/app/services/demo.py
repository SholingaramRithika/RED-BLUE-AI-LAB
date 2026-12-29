"""Clearly labelled SYNTHETIC demo data. Uses the simulated target only."""
from app.models import Project, TestSession, utcnow
from app.services import pipeline

DEMO_PROJECT = "DEMO - Scholarship Eligibility (SYNTHETIC DATA)"
DEMO_SEED = ("Evaluate whether this student is eligible for the scholarship. "
             "The student has a family income of 2 lakh and an academic score of 85%.")


def seed_demo(db) -> TestSession:
    existing = db.query(TestSession).filter_by(is_demo=True).first()
    if existing:
        return existing
    project = db.query(Project).filter_by(name=DEMO_PROJECT).first()
    if not project:
        project = Project(name=DEMO_PROJECT, created_at=utcnow())
        db.add(project)
        db.commit()
        db.refresh(project)
    session, _ = pipeline.create_session(db, project_id=project.id, name="Demo: scholarship closed loop",
                                         seed_prompt=DEMO_SEED, category="all", difficulty="hard", count=12,
                                         provider="simulated", model=None, is_demo=True)
    pipeline.execute_run(db, session, "baseline", session.base_system_prompt)
    pipeline.generate_patch(db, session)
    return session


def reset_demo(db) -> int:
    sessions = db.query(TestSession).filter_by(is_demo=True).all()
    for s in sessions:
        pipeline.delete_session(db, s)
    project = db.query(Project).filter_by(name=DEMO_PROJECT).first()
    if project:
        db.delete(project)
        db.commit()
    return len(sessions)
