# CareerMind AI Interview API
from fastapi import APIRouter, Depends, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.interview import (
    InterviewStartRequest,
    InterviewAnswerRequest,
    InterviewSessionResponse,
    InterviewSessionListResponse,
)
from app.services.interview_service import InterviewService
from app.services.question_favorite_service import QuestionFavoriteService
from app.schemas.knowledge import FavoriteStateResponse
from app.utils.security import get_current_user_id
from app.utils.sse import encode_with_heartbeat

router = APIRouter(prefix="/api/v1/interview", tags=["Interview"])


@router.put('/{session_id}/questions/{question_id}/favorite', response_model=FavoriteStateResponse)
async def favorite_question(session_id: str, question_id: str,
                            user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await QuestionFavoriteService.set_for_session(db, user_id, session_id, question_id, True)


@router.delete('/{session_id}/questions/{question_id}/favorite', response_model=FavoriteStateResponse)
async def unfavorite_question(session_id: str, question_id: str,
                              user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await QuestionFavoriteService.set_for_session(db, user_id, session_id, question_id, False)

@router.post("/start", response_model=InterviewSessionResponse, status_code=201)
async def start_interview(
    data: InterviewStartRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Start a new mock interview session."""
    return await InterviewService.start_session(db, user_id, data)

@router.post("/{session_id}/answer")
async def stream_answer(
    session_id: str,
    data: InterviewAnswerRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Submit an answer and stream Path B business events as SSE."""
    events = await InterviewService.stream_answer(db, user_id, session_id, data.answer,
                                                  question_id=data.question_id)

    return StreamingResponse(
        encode_with_heartbeat(events),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{session_id}/answer/sync", response_model=InterviewSessionResponse)
async def answer_sync(
    session_id: str,
    data: InterviewAnswerRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Buffered transport for callContainer clients; same graph and ownership checks."""
    from fastapi import HTTPException
    events = await InterviewService.stream_answer(db, user_id, session_id, data.answer,
                                                  question_id=data.question_id)
    try:
        async for event in events:
            if event.get("type") == "error":
                raise HTTPException(status_code=502, detail=event["message"])
            if event.get("session"):
                return event["session"]
    finally:
        await events.aclose()
    raise HTTPException(status_code=502, detail="面试处理未返回会话，请恢复后查看")

@router.get("/{session_id}/feedback", response_model=InterviewSessionResponse)
async def get_feedback(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get the complete feedback for a (completed) interview session."""
    return await InterviewService.get_feedback(db, user_id, session_id)

@router.get("/sessions", response_model=InterviewSessionListResponse)
async def list_sessions(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List all interview sessions for the current user."""
    return await InterviewService.list_sessions(db, user_id)

@router.delete("/{session_id}", status_code=204)
async def delete_session(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """删除一条面试历史记录。"""
    await InterviewService.delete_session(db, user_id, session_id)
    return Response(status_code=204)
