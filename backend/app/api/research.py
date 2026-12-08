"""AI Research Agent, investigation persistence, and report download routes."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, selectinload

from app.agents.graph import run_research_agent
from app.config import get_settings
from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.entities import (
    ResearchMessage,
    ResearchSession,
    ResearchToolExecution,
    SavedResearch,
    User,
)
from app.schemas.research import (
    ResearchHistoryItem,
    ResearchRunRequest,
    ResearchSessionOut,
    SavedResearchOut,
    SaveResearchRequest,
)
from app.services.report_service import build_markdown_report, build_pdf_report
from app.utils.rate_limit import research_rate_limiter

router = APIRouter(prefix="/api/research", tags=["AI Research"])


def _get_owned_session(db: Session, research_id: str, user_id: str) -> ResearchSession:
    session = (
        db.query(ResearchSession)
        .options(
            selectinload(ResearchSession.messages),
            selectinload(ResearchSession.tool_executions),
        )
        .filter(ResearchSession.id == research_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research session not found.")
    if session.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this research.")
    return session


@router.post("/run", response_model=ResearchSessionOut, status_code=status.HTTP_201_CREATED)
async def run_research(
    payload: ResearchRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResearchSessionOut:
    settings = get_settings()
    research_rate_limiter.check(current_user.id, settings.research_rate_limit_per_minute)

    if payload.session_id:
        session = _get_owned_session(db, payload.session_id, current_user.id)
    else:
        session = ResearchSession(
            user_id=current_user.id,
            title=payload.question[:90],
            question=payload.question,
        )
        db.add(session)
        db.flush()

    db.add(ResearchMessage(session_id=session.id, role="user", content=payload.question, metadata_json={}))

    state = await run_research_agent(payload.question)

    session.title = state["title"][:250]
    session.question = payload.question
    session.task_type = state["task_type"]
    session.status = "completed"
    session.ai_mode = state["ai_mode"]
    session.model_name = state["model_name"]
    session.plan_json = state["plan"]
    session.summary = state["summary"]
    session.methodology = state["methodology"]
    session.findings_json = {"key_points": state["key_points"]}
    session.limitations = state["limitations"]
    session.sources_json = state["sources"]

    step_offset = len(session.tool_executions)
    for t in state["tool_results"]:
        db.add(
            ResearchToolExecution(
                session_id=session.id,
                step_index=step_offset + t["step_index"],
                tool_name=t["tool_name"],
                input_json=t["input_json"],
                output_json=t["output_json"],
                sources_json=t["sources_json"],
                status=t["status"],
                duration_ms=t["duration_ms"],
            )
        )

    db.add(
        ResearchMessage(
            session_id=session.id,
            role="assistant",
            content=state["answer_markdown"],
            metadata_json={"ai_mode": state["ai_mode"], "model_name": state["model_name"]},
        )
    )

    db.commit()
    db.refresh(session)
    return ResearchSessionOut.model_validate(session)


@router.get("/history", response_model=List[ResearchHistoryItem])
def get_research_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ResearchHistoryItem]:
    sessions = (
        db.query(ResearchSession)
        .options(selectinload(ResearchSession.tool_executions))
        .filter(ResearchSession.user_id == current_user.id)
        .order_by(ResearchSession.updated_at.desc())
        .limit(50)
        .all()
    )
    return [
        ResearchHistoryItem(
            id=s.id,
            title=s.title,
            question=s.question,
            task_type=s.task_type,
            status=s.status,
            ai_mode=s.ai_mode,
            tool_count=len(s.tool_executions),
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in sessions
    ]


@router.get("/saved", response_model=List[SavedResearchOut])
def list_saved_research(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SavedResearchOut]:
    items = (
        db.query(SavedResearch)
        .filter(SavedResearch.user_id == current_user.id)
        .order_by(SavedResearch.created_at.desc())
        .all()
    )
    return [SavedResearchOut.model_validate(i) for i in items]


@router.post("/saved", response_model=SavedResearchOut, status_code=status.HTTP_201_CREATED)
def save_research_investigation(
    payload: SaveResearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedResearchOut:
    session = _get_owned_session(db, payload.session_id, current_user.id)
    existing = (
        db.query(SavedResearch)
        .filter(SavedResearch.user_id == current_user.id, SavedResearch.session_id == session.id)
        .first()
    )

    tool_dicts = [
        {
            "step_index": t.step_index,
            "tool_name": t.tool_name,
            "input_json": t.input_json,
            "output_json": t.output_json,
            "status": t.status,
            "duration_ms": t.duration_ms,
        }
        for t in session.tool_executions
    ]
    report_md = build_markdown_report(
        title=payload.title or session.title,
        question=session.question,
        ai_mode=session.ai_mode,
        model_name=session.model_name,
        summary=session.summary,
        methodology=session.methodology,
        tool_executions=tool_dicts,
        findings=session.findings_json,
        limitations=session.limitations,
        sources=session.sources_json,
    )

    if existing is not None:
        existing.title = payload.title or session.title
        existing.notes = payload.notes
        existing.tags_json = payload.tags
        existing.report_markdown = report_md
        db.commit()
        db.refresh(existing)
        return SavedResearchOut.model_validate(existing)

    saved = SavedResearch(
        user_id=current_user.id,
        session_id=session.id,
        title=payload.title or session.title,
        notes=payload.notes,
        tags_json=payload.tags,
        report_markdown=report_md,
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return SavedResearchOut.model_validate(saved)


@router.delete("/saved/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_research(
    saved_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    item = db.query(SavedResearch).filter(SavedResearch.id == saved_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved research entry not found.")
    if item.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this item.")
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{research_id}", response_model=ResearchSessionOut)
def get_research_detail(
    research_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResearchSessionOut:
    session = _get_owned_session(db, research_id, current_user.id)
    return ResearchSessionOut.model_validate(session)


@router.delete("/{research_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_research_session(
    research_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    session = _get_owned_session(db, research_id, current_user.id)
    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{research_id}/report")
def export_research_report(
    research_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|pdf)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    session = _get_owned_session(db, research_id, current_user.id)
    tool_dicts = [
        {
            "step_index": t.step_index,
            "tool_name": t.tool_name,
            "input_json": t.input_json,
            "output_json": t.output_json,
            "status": t.status,
            "duration_ms": t.duration_ms,
        }
        for t in session.tool_executions
    ]

    if format == "pdf":
        pdf_bytes = build_pdf_report(
            title=session.title,
            question=session.question,
            ai_mode=session.ai_mode,
            model_name=session.model_name,
            summary=session.summary,
            methodology=session.methodology,
            tool_executions=tool_dicts,
            findings=session.findings_json,
            limitations=session.limitations,
            sources=session.sources_json,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="cosmoscope-report-{session.id[:8]}.pdf"'},
        )

    md = build_markdown_report(
        title=session.title,
        question=session.question,
        ai_mode=session.ai_mode,
        model_name=session.model_name,
        summary=session.summary,
        methodology=session.methodology,
        tool_executions=tool_dicts,
        findings=session.findings_json,
        limitations=session.limitations,
        sources=session.sources_json,
    )
    return Response(
        content=md.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="cosmoscope-report-{session.id[:8]}.md"'},
    )
